// Issue #290: the firmware's homed-state report (M756) sets the UIs' homed flags.
//
// The firmware prints "echo:RMR_HOMEBITS: homed=XYZABC trusted=XYZABC idle=XY----" (one character
// per axis X Y Z A B C, '-' = bit clear; idle = the axes the build releases when idle;
// src/gcode/control/M756.cpp). Each page:
//   - parses only that exact shape (homeReportParse);
//   - sets the full-home flag from X Y Z B homed (#394; A, C and U are not part of it), and trusted unless the axis is in idle (M18/M84
//     lock, the idle release during a long UV cure does not; with KEEPOUT_GATE idle is empty and the
//     rule is the gate's own), and the C state from the homed bit alone ('homed' or 'no', the bit
//     G0_G1.cpp's C refusal reads);
//   - asks on a bridge connect (at the greeting, once the port is open), on the firmware's 'start',
//     and on the 'ok' of any G28, M18 or M84; never on a Web Serial connect, where the board is
//     resetting, nor on M999's 'Resend:', whose two stray 'ok's would take the query's;
//   - with the report, M999 no longer clears the full-home flag (the firmware keeps its homing);
//   - ignores a report written before a homing command still owed its 'ok' (stale);
//   - falls back to the inferred rules for good on 'echo:Unknown command: "M756"' (older
//     firmware), until the next connect or 'start';
//   - and runs a sequencer Homing block and a Program Runner program against a fake firmware that
//     answers every M756, so the query's own 'ok' advances nothing.
//
//   node ui/tests/home-report.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI, HOLD, RELEASE } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));

const REPORT = (h, t, i = 'XY----') => `echo:RMR_HOMEBITS: homed=${h} trusted=${t} idle=${i}`;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const bitsOf = set => ['X', 'Y', 'Z', 'A', 'B', 'C'].map(a => set.has(a) ? a : '-').join('');
const ALL = REPORT('XYZABC', 'XYZABC');
const UNKNOWN_M756 = 'echo:Unknown command: "M756"';   // Marlin's STR_UNKNOWN_COMMAND, then the command, then '"'

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  if (ev('typeof homeReportParse') !== 'function') { ok('the page reads the homed-state report (homeReportParse)', false, 'missing'); continue; }

  const wire = ev('globalThis.__wire = []');   // must live in the sandbox realm
  const webSerial = () => {
    ev('useWS = false'); ev('ws = null');
    ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  };
  const viaBridge = () => { ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); };
  ev('globalThis.WebSocket = { OPEN: 1 }');
  ev(`showToast = () => {}`);
  const rx = line => ev('processLine')(line);
  const bridge = m => ev('handleWSMessage')(JSON.stringify(m));
  const homed = () => ev('seqHomed');
  const cState = () => ev('seqCHome');
  const ledger = () => ev('okLedger.map(e => e.cmd)');
  const chip = () => String(el('seqHomedChip').textContent);
  const queries = () => wire.filter(w => w === 'M756').length;
  // A Web Serial page with the firmware's support known ('yes' by default) and the given flags.
  function fresh({ full = false, c = 'unknown', support = 'yes' } = {}) {
    webSerial(); ev('isConnected = true');
    ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev('seqSetHomed')(full, 'test'); ev('seqSetCHome')(c, 'test');
    ev(`homeReport = '${support}'`); ev('homeReportGreet = false');
    wire.length = 0;
  }
  // Answer the oldest owed command with a report line (if it is an M756) and its 'ok'.
  async function answer(reportLine) { if (reportLine) rx(reportLine); rx('ok'); await flush(); }

  // == 1: parsing ==
  console.log('\n1  only the exact report shape parses');
  const P = l => ev('homeReportParse')(l);
  const r = P(REPORT('XYZAB-', '--ZAB-'));
  ok('homed and trusted bits per axis', r && r.homed.X && r.homed.B && !r.homed.C && !r.trusted.X && !r.trusted.Y && r.trusted.Z && r.trusted.B && !r.trusted.C, r);
  ok('the idle axes', r && r.idle.X && r.idle.Y && !r.idle.Z && !r.idle.C, r);
  ok('nothing homed parses as all false', (x => x && Object.values(x.homed).every(v => !v) && Object.values(x.trusted).every(v => !v))(P(REPORT('------', '------'))));
  for (const bad of ['RMR_HOMEBITS: homed=XYZABC trusted=XYZABC idle=XY----',   // no echo: prefix
                     'echo:RMR_HOMEBITS: homed=XYZABC trusted=XYZABC',          // no idle field
                     REPORT('XYZAB', 'XYZAB-'), REPORT('YXZABC', 'XYZABC'),   // a field short, or out of order
                     REPORT('XYZABCD', 'XYZABC'), REPORT('xyzabc', 'XYZABC'),
                     'echo:RMR:HOMED_ALL', 'RMR:HOMED_ALL', 'X:0.00 Y:0.00 Z:0.00 A:0.00 B:0.00 C:0.00 Count X:0',
                     'echo:Unknown command: "M118 RMR_HOMEBITS: homed=XYZABC trusted=XYZABC"'])
    ok('not a report: ' + bad, P(bad) === null, P(bad));
  ok('the report token holds no existing token (gotcha 17)', !ALL.includes(ev('HOME_MARKER')) && !/HOMED_ALL|HOME_SET|MOTOR POWER LOST|Move refused/.test(ALL));

  // == 2: a reload on the Pi bridge restores the flags without a G28 ==
  console.log('\n2  bridge connect: one M756 at the greeting, and the report restores the flags');
  fresh({ full: true, c: 'homed' });
  viaBridge(); wire.length = 0;
  ev('setConnected')(true);
  ok('the connect alone: not homed, C unknown, nothing sent yet', homed() === false && cState() === 'unknown' && wire.length === 0, [homed(), cState(), [...wire]]);
  bridge({ _rmr: 'status', serial: 'open', port: '/dev/rmr-mega', caps: ['state'] });
  const gcode = () => wire.filter(w => w[0] !== '{');   // the page's {_rmr:'state'} to the bridge is no G-code
  ok('the greeting (port open) sends M756, the limits M211 (#542) and the beam report M757 (#394)', JSON.stringify(gcode()) === '["M756","M211","M757"]', [...wire]);
  bridge({ _rmr: 'tx', cmd: 'M756', source: 'ws' });   // the bridge's echo of this page's write
  bridge({ _rmr: 'tx', cmd: 'M211', source: 'ws' });
  bridge({ _rmr: 'tx', cmd: 'M757', source: 'ws' });
  ok('their echoes put them in the ok ledger', JSON.stringify(ledger()) === '["M756","M211","M757"]', ledger());
  await answer(ALL);
  await answer();   // the M211
  await answer('echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0');
  ok('the report restores the full-home flag and C', homed() === true && cState() === 'homed', [homed(), cState()]);
  ok('the chip says so', /homed/.test(chip()) && /C \u2713/.test(chip()), chip());
  ok('and the M756, M211 and M757 were answered by their own oks', ledger().length === 0, ledger());
  bridge({ _rmr: 'status', serial: 'open', port: '/dev/rmr-mega' });
  ok('a later port open sends nothing (the board resets; its start asks)', queries() === 1 && gcode().length === 3, [...wire]);

  fresh({ full: false, c: 'unknown' });
  viaBridge(); ev('setConnected')(true); wire.length = 0;
  bridge({ _rmr: 'status', serial: 'closed', port: '/dev/rmr-mega' });
  ok('a greeting with the port closed sends nothing', !wire.some(w => w[0] !== '{'), [...wire]);
  webSerial();

  // == 3: what the bits mean ==
  console.log('\n3  full home = X Y Z B homed, and trusted unless idle-released; C = the homed bit');
  const cases = [
    ['everything homed and trusted', ALL, true, 'homed'],
    ['a bare G28: C never homed', REPORT('XYZAB-', 'XYZAB-'), true, 'no'],
    ['X and Y released by the idle timeout (idle=XY): still a full home', REPORT('XYZABC', '--ZABC'), true, 'homed'],
    ['X and Y released, a build with no idle release (KEEPOUT_GATE, idle=------)', REPORT('XYZABC', '--ZABC', '------'), false, 'homed'],
    ['Z released (no idle axis): not a full home', REPORT('XYZABC', 'XY-ABC'), false, 'homed'],
    ['after M18: all released, C stays homed', REPORT('XYZABC', '------'), false, 'homed'],
    ['A never homed (a tower, not part of a full home since #394)', REPORT('XYZ-BC', 'XYZ-BC'), true, 'homed'],
    ['B never homed', REPORT('XYZA-C', 'XYZA-C'), false, 'homed'],
    ['7 characters: everything homed', REPORT('XYZABCU', 'XYZABCU', 'XY-----'), true, 'homed'],
    ['7 characters: a bare G28 of #393 (X Y Z B)', REPORT('XYZ-B--', 'XYZ-B--', 'XY-----'), true, 'no'],
    ['7 characters: Z released, U homed', REPORT('XYZABCU', 'XY-ABCU', 'XY-----'), false, 'homed'],
    ['after a reset: nothing homed', REPORT('------', '------'), false, 'no'],
  ];
  for (const [what, line, wantFull, wantC] of cases) {
    for (const [f0, c0] of [[true, 'homed'], [false, 'unknown']]) {
      fresh({ full: f0, c: c0 });
      await ev('sendCmd')('M756');
      await answer(line);
      ok(`${what} (from ${f0 ? 'homed' : 'not homed'}, C ${c0}): full ${wantFull}, C '${wantC}'`, homed() === wantFull && cState() === wantC, [homed(), cState()]);
    }
  }

  // == 4: when the page asks ==
  console.log('\n4  M756 after the ok of G28 / M18 / M84 and on start, not after other oks or on M999');
  for (const cmd of ['G28', 'G28 C', 'G28 X Y', 'M18', 'M84', 'm84 x']) {
    fresh();
    await ev('sendCmd')(cmd);
    if (ev('isFullHomeCmd')(cmd)) { rx('ok'); rx('echo:RMR:HOMED_ALL'); }   // the G28, then the marker M118 behind it
    rx('ok'); await flush();
    ok(`the ok of ${cmd} sends M756`, queries() === 1 && wire.at(-1) === 'M756', [...wire]);
  }
  for (const cmd of ['G1 X10', 'M114', 'M280 P1 S30', 'M17', 'G280', 'M180']) {
    fresh();
    await ev('sendCmd')(cmd); rx('ok'); await flush();
    ok(`the ok of ${cmd} sends nothing more`, queries() === 0, [...wire]);
  }
  fresh();
  await ev('sendCmd')('G28 Z');
  ok('nothing is sent before the G28 is answered', queries() === 0, [...wire]);

  fresh({ full: true, c: 'homed' });
  await ev('sendCmd')('G1 X5');
  rx('start'); await flush();
  ok("'start': the old ledger is gone, M756, M211 (#542) and the beam report M757 are the only entries", JSON.stringify(ledger()) === '["M756","M211","M757"]' && wire.at(-1) === 'M757', [ledger(), [...wire]]);
  ok("'start': the inferred flags first (not homed, C no)", homed() === false && cState() === 'no', [homed(), cState()]);
  await answer(REPORT('------', '------'));
  await answer();   // the M211
  await answer('echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0');
  ok("'start': the report agrees", homed() === false && cState() === 'no' && ledger().length === 0, [homed(), cState(), ledger()]);

  for (const [support, want] of [['yes', true], ['unknown', false], ['no', false]]) {
    fresh({ full: true, c: 'homed', support });
    await ev('sendCmd')('M999');
    ok(`M999 sent, report support '${support}': full-home flag ${want ? 'kept (the firmware keeps it)' : 'cleared (inferred rule)'}`, homed() === want && cState() === 'homed', [homed(), cState()]);
    rx('Resend: 1'); rx('ok'); rx('ok'); await flush();
    ok(`  and 'Resend:' with its two oks sends nothing`, queries() === 0 && ledger().length === 0, [[...wire], ledger()]);
  }

  fresh({ full: true, c: 'homed' });
  webSerial(); ev('setConnected')(true);
  ok('a Web Serial connect (the board resets) sends nothing', wire.length === 0, [...wire]);

  // == 5: a report older than a homing command behind it is ignored ==
  console.log('\n5  a report written before a homing command still owed its ok is stale');
  fresh({ full: true, c: 'homed' });
  await ev('sendCmd')('M756');
  await ev('sendCmd')('M18');
  ok('M18 sent: full-home flag cleared at once', homed() === false);
  rx(ALL); await flush();
  ok('the earlier M756 report leaves the flag cleared', homed() === false, homed());
  rx('ok'); rx('ok'); await flush();   // the M756's ok, then M18's ok, which asks again
  ok("M18's ok asks again", wire.at(-1) === 'M756' && JSON.stringify(ledger()) === '["M756"]', [[...wire], ledger()]);
  await answer(REPORT('XYZABC', '------'));
  ok('the fresh report: not homed (released), C homed', homed() === false && cState() === 'homed', [homed(), cState()]);

  fresh({ full: false, c: 'no' });
  await ev('sendCmd')('M756');
  await ev('sendCmd')('G1 X5');
  await answer(ALL);
  ok('a move behind it does not make a report stale', homed() === true && cState() === 'homed', [homed(), cState()]);

  // == 6: older firmware ==
  console.log("\n6  'Unknown command: \"M756\"' keeps the inferred rules and stops asking");
  fresh({ full: false, c: 'unknown', support: 'unknown' });
  await ev('sendCmd')('M756');
  rx(UNKNOWN_M756); rx('ok'); await flush();
  ok("support is 'no', the flags are untouched", ev('homeReport') === 'no' && homed() === false && cState() === 'unknown', [ev('homeReport'), homed(), cState()]);
  wire.length = 0;
  await ev('sendCmd')('G28');
  rx('ok'); rx('echo:RMR:HOMED_ALL'); rx('ok'); await flush();
  ok('a G28 then asks nothing, and the marker still sets the flag', queries() === 0 && homed() === true, [[...wire], homed()]);
  await ev('sendCmd')('G28 C'); rx('ok'); await flush();
  ok("the G28 C's ok still sets C 'homed'", cState() === 'homed' && queries() === 0, [cState(), [...wire]]);
  rx('start'); await flush();
  ok("'start' (maybe a new build) asks again", ev('homeReport') === 'unknown' && queries() === 1, [ev('homeReport'), [...wire]]);
  rx(UNKNOWN_M756); rx('ok'); await flush();
  ok('an unknown-command echo of another command is not the fallback', (() => {
    ev(`homeReport = 'yes'`); rx('echo:Unknown command: "M7560"'); return ev('homeReport') === 'yes';
  })());

  // == 7: a report reaches every page on the bridge ==
  console.log("\n7  another client's M756: this page applies the report too");
  fresh({ full: false, c: 'unknown' });
  viaBridge();
  bridge({ _rmr: 'tx', cmd: 'M756', source: 'ws' });   // not this page's (nothing pending)
  await answer(REPORT('XYZAB-', 'XYZAB-'));
  ok("another client's report: full home, C 'no'", homed() === true && cState() === 'no', [homed(), cState()]);
  webSerial();

  // == 8: whole runs against a fake firmware that answers every line, M756 included ==
  console.log("\n8  a Homing block and a program run to the end with the queries in between");
  // Answers each written line in order, as Marlin does: G28 homes and trusts the axes it names (a
  // bare G28 of today's firmware: X Y Z A B), M18/M84 untrust every axis, M756 prints the report, M118 echoes its text.
  function fakeMarlin(state) {
    let seen = wire.length, stop = false;
    (async () => {
      while (!stop) {
        if (wire.length <= seen) { await sleep(1); continue; }
        const c = wire[seen++];
        if (c[0] === '{') continue;   // the page's {_rmr:...} to the bridge
        const u = c.toUpperCase();
        if (/^G28(\s|$)/.test(u)) { const ax = [...ev('g28Axes')(c)]; (ax.length ? ax : ['X', 'Y', 'Z', 'A', 'B']).forEach(a => { state.h.add(a); state.t.add(a); }); }
        else if (/^M(18|84)(?!\d)/.test(u)) state.t.clear();
        else if (/^M756(?!\d)/.test(u)) rx(REPORT(bitsOf(state.h), bitsOf(state.t), state.idle || 'XY----'));
        else if (/^M118 /.test(u)) rx(c.slice(5));
        rx('ok');
      }
    })();
    return () => { stop = true; };
  }
  const autoBox = el('autoReport'); if (autoBox) autoBox.checked = false;
  if (ev('autoReportInterval')) { ev('clearInterval(autoReportInterval); autoReportInterval = null'); }

  fresh({ full: false, c: 'unknown' });
  el('homeAll').checked = true;
  if (ev("!!document.getElementById('homeSpin')")) el('homeSpin').checked = false;
  {
    const stop = fakeMarlin({ h: new Set(), t: new Set() });
    ev('seqRunBlock')('homing');
    for (let i = 0; i < 2000 && ev('seqRunning'); i++) await sleep(2);
    await sleep(5); stop(); await sleep(5);   // the RELEASE goes out as the run ends
    const g = wire.filter(w => w[0] !== '{');
    ok('Homing block: G28, then the query, then the marker', JSON.stringify(g) === JSON.stringify([HOLD, 'G28', 'M756', 'M118 RMR:HOMED_ALL', RELEASE]), g);
    ok('Homing block: completed, homed, C not homed, nothing owed', ev('seqRunning') === false && /Homing<\/b> complete/.test(String(el('seqStatus').innerHTML)) &&
       homed() === true && cState() === 'no' && ledger().length === 0, [String(el('seqStatus').innerHTML), homed(), cState(), ledger()]);
  }

  fresh({ full: false, c: 'unknown' });
  {
    const stop = fakeMarlin({ h: new Set(['X', 'Y', 'Z', 'A', 'B']), t: new Set(['X', 'Y', 'Z', 'A', 'B']) });
    el('progTextarea').value = 'G28 C\nG1 X5 F3000\nM84';
    el('progWaitOk').checked = true;
    ev('progRun')();
    for (let i = 0; i < 2000 && ev('progRunning'); i++) await sleep(2);
    await sleep(20);
    stop(); await sleep(5);
    const g = wire.filter(w => w[0] !== '{');
    ok('program: every line once, in order, each query behind the line that asked', JSON.stringify(g) === JSON.stringify(['G28 C', 'M756', 'G1 X5 F3000', 'M84', 'M756']), g);
    ok("program: completed; M84 leaves C homed and unlocks nothing", ev('progRunning') === false && homed() === false && cState() === 'homed' && ledger().length === 0, [ev('progRunning'), homed(), cState(), ledger()]);
  }

  fresh({ full: true, c: 'homed' });
  ev('seqRunning = true');   // a run in a long UV cure: X and Y idle-released meanwhile
  await ev('sendCmd')('M756'); await answer(REPORT('XYZABC', '--ZABC'));
  ok('mid-run report with X and Y idle-released: the run stays unlocked', homed() === true && cState() === 'homed', [homed(), cState()]);
  await ev('sendCmd')('M756'); await answer(REPORT('XYZABC', '------'));
  ok('mid-run report after an M84: locked (the next gated block refuses)', homed() === false && cState() === 'homed', [homed(), cState()]);
  ev('seqRunning = false');
  // The hold's own command behind a report's (#575): it unhomes nothing, so the report still counts
  fresh();
  await ev('sendCmd')('M756'); await ev('sendCmd')('M84 S0'); await answer(ALL);
  ok('an M84 S0 queued behind the query does not make the report stale', homed() === true, homed());
  fresh();
  await ev('sendCmd')('M756'); await ev('sendCmd')('M84'); await answer(ALL);
  ok('...a plain M84 does', homed() === false, homed());
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exitCode = fails ? 1 : 0;
