// Issue #394: both pages ready for the storage tower firmware of #393, against the serial contract
// on #394 ("Serial contract for #393 (firmware) and #394 (UI)"). No firmware is needed: the tests
// feed the documented lines.
//   - Full home is X Y Z B (owner, 2026-12-05): a bare G28, or a G28 naming those four, and the M756
//     report's X Y Z B bits (trusted unless idle-released). A, C and U are not part of it. Today's
//     firmware, whose bare G28 also homes A, still unlocks.
//   - M756 has a 7-character form, X Y Z A B C U; the 6-character form still parses with U unknown.
//   - The towers A (cartridge) and U (library) have a state each, shown in the homed chip: 'no' from a
//     clear bit or a reset, 'homed' from a set bit or the 'ok' of a G28 naming it, 'ref' from
//     echo:RMR_STACK, 'unref' from "Move refused: <A|U> not referenced ...", which faults and halts
//     only the page that sent the move (gotcha 30) and leaves the full-home flag and C alone.
//   - M757 (echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0) is shown read-only, asked on a bridge connect, on
//     'start', after the 'ok' of a G28 naming U or A and by the Read button; 'echo:Unknown command:
//     "M757"' stops the automatic queries until the next connect or 'start'.
//
//   node ui/tests/storage-towers.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (cond, limitMs = 1500) => { const t0 = Date.now(); while (!cond() && Date.now() - t0 < limitMs) await sleep(5); return cond(); };

// The contract's lines, verbatim.
const REPORT7 = (h, t, i = 'XY-----') => `echo:RMR_HOMEBITS: homed=${h} trusted=${t} idle=${i}`;
const REPORT6 = (h, t, i = 'XY----') => `echo:RMR_HOMEBITS: homed=${h} trusted=${t} idle=${i}`;
const BEAMS = (a, b, c1, c2) => `echo:RMR_BEAMS: A=${a} B=${b} C1=${c1} C2=${c2}`;
const UNREF = ax => `echo:Move refused: ${ax} not referenced (G28 ${ax}, then M758 ${ax}<n>)`;
const STACK = (ax, n, pos) => `echo:RMR_STACK: axis=${ax} n=${n} pos=${pos}`;
const UNKNOWN_M757 = 'echo:Unknown command: "M757"';

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE);
  const html = readFileSync(FILE, 'utf8');
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  if (ev('typeof towerSet') !== 'function' || ev('typeof beamReportParse') !== 'function') { ok('the page has the tower state and beam report', false, 'missing'); continue; }

  const wire = ev('globalThis.__wire = []');
  const webSerial = () => {
    ev('useWS = false'); ev('ws = null');
    ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  };
  const viaBridge = () => { ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); };
  ev('globalThis.WebSocket = { OPEN: 1 }');
  const errs = ev('globalThis.__errs = []');
  const toasts = ev('globalThis.__toasts = []');
  ev(`{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }`);
  ev(`showToast = (m, k) => { globalThis.__toasts.push({ m: String(m), k }); }`);
  const rx = line => ev('processLine')(line);
  const bridge = m => ev('handleWSMessage')(JSON.stringify(m));
  const homed = () => ev('seqHomed');
  const cState = () => ev('seqCHome');
  const tower = a => ev('towerState')[a];
  const ledger = () => ev('okLedger.map(e => e.cmd)');
  const chip = () => String(el('seqHomedChip').textContent);
  const gcode = () => wire.filter(w => w[0] !== '{');
  const sent = c => gcode().filter(w => w === c).length;
  function fresh({ full = false, c = 'unknown', a = 'unknown', u = 'unknown', home = 'yes', beams = 'yes' } = {}) {
    wire.length = 0; errs.length = 0; toasts.length = 0;
    ev('isConnected = true'); webSerial();
    ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev('seqSetHomed')(full, 'test'); ev('seqSetCHome')(c, 'test');
    ev('towerSet')('A', a, 'test'); ev('towerSet')('U', u, 'test');
    ev(`homeReport = '${home}'`); ev(`beamReport = '${beams}'`); ev('beamValues = null'); ev('homeReportGreet = false');
    ev('seqRunning = false'); ev('seqFaultReason = null');
    wire.length = 0; errs.length = 0; toasts.length = 0;
  }
  async function answer(line) { if (line) rx(line); rx('ok'); await flush(); }

  // == 1: the full-home rule ==
  console.log('\n1  a full home is X Y Z B');
  const full = c => ev('isFullHomeCmd')(c);
  for (const [cmd, want] of [['G28', true], ['G28 X Y Z B', true], ['G28 X Y Z A B', true], ['G28 X Y Z B C', true],
                             ['G28 X Y Z B U', true], ['g28 b z y x ; home', true],
                             ['G28 X Y Z A', false], ['G28 X Y Z', false], ['G28 A', false], ['G28 U', false], ['G28 C', false],
                             ['G28 X Y B', false], ['G1 X0', false], ['G280', false]])
    ok(`${cmd}: ${want ? 'a full home' : 'not a full home'}`, full(cmd) === want, full(cmd));
  ok('the axes a G28 names include U', JSON.stringify([...ev('g28Axes')('G28 U A')]) === '["U","A"]', ev('g28Axes')('G28 U A'));
  ok('towers a G28 names: G28 U A -> A U; a bare G28 names none', JSON.stringify([...ev('towerHomeAxes')('G28 U A')]) === '["A","U"]' && ev('towerHomeAxes')('G28').length === 0);

  // A manual G28 X Y Z B gets the marker behind it, as a bare G28 does
  fresh();
  await ev('sendCmd')('G28 X Y Z B');
  await flush();
  ok('a manual G28 X Y Z B is followed by the HOMED_ALL marker', JSON.stringify(gcode()) === '["G28 X Y Z B","M118 RMR:HOMED_ALL"]', gcode());
  rx('ok'); rx('echo:RMR:HOMED_ALL'); rx('ok'); await flush();
  ok('its marker unlocks the gate', homed() === true, homed());
  ok("and its ok asks M756 only (no tower named, no beam query)", sent('M756') === 1 && sent('M757') === 0, gcode());

  // == 2: the M756 report, both lengths ==
  console.log('\n2  M756: 7 characters (X Y Z A B C U), and 6 with U unknown');
  const P = l => ev('homeReportParse')(l);
  const r7 = P(REPORT7('XYZ-B-U', 'XY--B-U'));
  ok('7 characters: U parsed, hasU', r7 && r7.hasU === true && r7.homed.U === true && r7.homed.A === false && r7.trusted.Z === false && r7.idle.X === true && r7.idle.U === false, r7);
  const r6 = P(REPORT6('XYZABC', 'XYZABC'));
  ok('6 characters: U is null (unknown)', r6 && r6.hasU === false && r6.homed.U === null && r6.trusted.U === null && r6.homed.C === true, r6);
  for (const bad of [REPORT7('XYZABCU', 'XYZABC', 'XY----'), REPORT7('XYZABC', 'XYZABCU', 'XY----'), REPORT7('XYZABCU', 'XYZABCU', 'XY----'),
                     REPORT7('XYZABUC', 'XYZABCU'), REPORT7('XYZABCUV', 'XYZABCU'), REPORT7('XYZABCu', 'XYZABCU')])
    ok('not a report (mixed lengths or wrong order): ' + bad.slice(20), P(bad) === null, P(bad));

  const cases = [
    ['#393 bare G28: X Y Z B homed, A C U not', REPORT7('XYZ-B--', 'XYZ-B--'), true, 'no', 'no', 'no'],
    ['everything homed', REPORT7('XYZABCU', 'XYZABCU'), true, 'homed', 'homed', 'homed'],
    ['B lost', REPORT7('XYZA-CU', 'XYZA-CU'), false, 'homed', 'homed', 'homed'],
    ['X Y idle-released: still full', REPORT7('XYZ-B--', '--Z-B--'), true, 'no', 'no', 'no'],
    ['M18: all untrusted', REPORT7('XYZABCU', '-------'), false, 'homed', 'homed', 'homed'],
    ["today's firmware, a bare G28 (6 characters, A homed)", REPORT6('XYZAB-', 'XYZAB-'), true, 'no', 'homed', 'unknown'],
    ["today's firmware, G28 X Y Z B (A not homed)", REPORT6('XYZ-B-', 'XYZ-B-'), true, 'no', 'no', 'unknown'],
  ];
  for (const [what, line, wantFull, wantC, wantA, wantU] of cases) {
    fresh();
    await ev('sendCmd')('M756'); await answer(line);
    ok(`${what}: full ${wantFull}, C ${wantC}, A ${wantA}, U ${wantU}`,
       homed() === wantFull && cState() === wantC && tower('A') === wantA && tower('U') === wantU, [homed(), cState(), tower('A'), tower('U')]);
  }
  // a set bit does not erase what the report cannot see (the stack count)
  for (const st of ['homed', 'ref', 'unref']) {
    fresh({ a: st, u: st });
    await ev('sendCmd')('M756'); await answer(REPORT7('XYZABCU', 'XYZABCU'));
    ok(`a set bit leaves '${st}' alone`, tower('A') === st && tower('U') === st, [tower('A'), tower('U')]);
  }
  fresh({ a: 'ref', u: 'unref' });
  await ev('sendCmd')('M756'); await answer(REPORT7('XYZ-B--', 'XYZ-B--'));
  ok("a clear bit makes 'ref' and 'unref' 'no'", tower('A') === 'no' && tower('U') === 'no', [tower('A'), tower('U')]);

  // == 3: tower state events ==
  console.log('\n3  tower states from G28, M758, resets');
  fresh({ a: 'no', u: 'no' });
  await ev('sendCmd')('G28 U');
  ok('before the ok of G28 U nothing changes', tower('U') === 'no' && sent('M757') === 0, [tower('U'), gcode()]);
  rx('ok'); await flush();
  ok("the ok of G28 U: U 'homed', A untouched", tower('U') === 'homed' && tower('A') === 'no', [tower('U'), tower('A')]);
  ok('and it asks M756 then M757', JSON.stringify(gcode()) === '["G28 U","M756","M757"]', gcode());
  await answer(REPORT7('XYZ-B-U', 'XYZ-B-U'));
  await answer(BEAMS(0, 1, 0, 0));
  rx(STACK('U', 12, '187.250')); await flush();
  ok("echo:RMR_STACK axis=U: U 'ref'", tower('U') === 'ref', tower('U'));
  rx(STACK('A', 3, '40.000')); await flush();
  ok("echo:RMR_STACK axis=A: A 'ref'", tower('A') === 'ref', tower('A'));
  rx('echo:Stack refused: not homed (G28 U)'); await flush();
  ok('a Stack refused line changes no state', tower('U') === 'ref' && tower('A') === 'ref');
  ok('the chip shows both towers', /A ✓/.test(chip()) && /U ✓/.test(chip()), chip());
  for (const [what, act, want] of [
    ["'start'", () => rx('start'), 'no'],
    ['MOTOR POWER LOST', () => rx('echo:MOTOR POWER LOST'), 'no'],
    ['the kill line', () => rx('Error:Printer halted. kill() called!'), 'no'],
    ['M112 sent', () => ev('sendCmd')('M112'), 'unknown'],
    ['M18 sent', () => ev('sendCmd')('M18'), 'ref'],
  ]) {
    fresh({ a: 'ref', u: 'ref' });
    await act(); await flush();
    ok(`${what}: towers '${want}'`, tower('A') === want && tower('U') === want, [tower('A'), tower('U')]);
  }
  fresh({ a: 'ref', u: 'ref' });
  ev('setConnected')(true);
  ok("a Web Serial connect: towers 'no'", tower('A') === 'no' && tower('U') === 'no', [tower('A'), tower('U')]);
  fresh({ a: 'ref', u: 'ref' });
  viaBridge(); ev('setConnected')(true);
  ok("a bridge connect: towers 'unknown'", tower('A') === 'unknown' && tower('U') === 'unknown', [tower('A'), tower('U')]);
  webSerial();

  // == 4: the not-referenced refusal ==
  console.log('\n4  "Move refused: <A|U> not referenced": error for the sender, warn elsewhere');
  for (const ax of ['U', 'A']) {
    fresh({ full: true, c: 'homed', a: 'homed', u: 'homed' });
    rx(UNREF(ax)); await flush();
    ok(`${ax}, nothing running: an error, ${ax} 'unref', full home and C kept`,
       errs.some(e => new RegExp('refused an? ' + ax + ' move').test(e)) && tower(ax) === 'unref' && homed() === true && cState() === 'homed',
       [errs, tower(ax), homed(), cState()]);
    ok(`${ax}: the other tower untouched`, tower(ax === 'U' ? 'A' : 'U') === 'homed');
  }
  // a running sequencer step of this page fails at once
  fresh({ full: true, c: 'homed' });
  ev('seqRunning = true'); ev('seqAbort = false');
  {
    let err = null;
    const p = ev('seqCmd')('G1 U10').catch(e => { err = e; });
    await flush();
    rx(UNREF('U')); await flush();
    ok('own step: the run faults on the refusal, before its ok', err !== null && /not referenced/.test(ev('seqFaultReason') || ''), [err && err.message, ev('seqFaultReason')]);
    rx('ok'); await p;
    ev('seqRunning = false'); ev('seqFaultReason = null');
  }
  // the Program Runner halts before the refused line's ok
  fresh({ full: true, c: 'homed' });
  el('progTextarea').value = ['G90', 'G1 A20 F600', 'G1 X5'].join('\n');
  el('progWaitOk').checked = true;
  ev('progRun')(); await flush();
  rx('ok'); await flush();
  ok('program line 2 (the A move) sent', gcode().at(-1) === 'G1 A20 F600', gcode());
  rx(UNREF('A')); await flush();
  ok('the program is halted on the refusal line', ev('progRunning') === false && errs.some(e => /^Program halted: .*A is not referenced/.test(e)), [ev('progRunning'), errs]);
  rx('ok'); await flush(); await sleep(60);
  ok("the refused line's ok sends nothing more", gcode().at(-1) === 'G1 A20 F600', gcode());
  // over the bridge another client's refused move only warns here
  fresh({ full: true, c: 'homed', u: 'homed' });
  viaBridge();
  ev('seqRunning = true'); ev('seqAbort = false'); ev('seqFaultReason = null');
  {
    let err = null, done = false;
    const p = ev('seqCmd')('G1 X1').then(() => { done = true; }, e => { err = e; });
    await flush();
    bridge({ _rmr: 'tx', cmd: 'G1 U5', source: 'ws' });   // another client's U move, written first
    bridge({ _rmr: 'tx', cmd: 'G1 X1', source: 'ws' });
    rx(UNREF('U')); rx('ok'); await flush();
    ok("bridge, another client's U move refused: this page's step is not failed", err === null && ev('seqRunning') === true && ev('seqFaultReason') === null, [err && err.message, ev('seqFaultReason')]);
    ok("it is warned, not shown as an error, and U is 'unref' here too",
       toasts.some(t => t.k === 'warn' && /Another client's move refused: U is not referenced/.test(t.m)) && !errs.some(e => /refused a U move/.test(e)) && tower('U') === 'unref',
       [toasts, errs, tower('U')]);
    rx('ok');
    await until(() => done || err !== null, 500);
    ok("its own step then completes on its own 'ok'", done && err === null, err && err.message);
    ev('seqRunning = false'); ev('seqFaultReason = null');
    await p;
  }
  webSerial();
  ok('the new tokens hold no existing one (gotcha 17)',
     ![BEAMS(0, 0, 0, 0), UNREF('U'), STACK('U', 1, '0.000')].some(l => /HOMED_ALL|RMR_HOMEBITS|MOTOR POWER LOST|C not homed|re-home|keep-out/.test(l)));

  // == 5: the beam report ==
  console.log('\n5  M757: parse, display, when it is asked, and older firmware');
  const B = l => ev('beamReportParse')(l);
  ok('parse: 1 = broken, 0 = clear, per key', JSON.stringify(B(BEAMS(1, 0, 0, 1))) === '{"A":1,"B":0,"C1":0,"C2":1}', B(BEAMS(1, 0, 0, 1)));
  for (const bad of ['RMR_BEAMS: A=0 B=0 C1=0 C2=0', 'echo:RMR_BEAMS: B=0 A=0 C1=0 C2=0', 'echo:RMR_BEAMS: A=2 B=0 C1=0 C2=0',
                     'echo:RMR_BEAMS: A=0 B=0 C1=0', 'echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0 C3=0', 'echo:Unknown command: "M118 RMR_BEAMS: A=0 B=0 C1=0 C2=0"'])
    ok('not a beam report: ' + bad, B(bad) === null, B(bad));
  for (const id of ['beamA', 'beamB', 'beamC1', 'beamC2', 'beamStatus'])
    ok(`the page shows #${id}`, new RegExp('id="' + id + '"').test(html));
  ok('a Read button sends M757', /onclick="beamQuery\('Read button', true\)"/.test(html));

  fresh();
  rx(BEAMS(0, 1, 0, 1)); await flush();
  ok('a report is shown as given', el('beamA').textContent === '0 clear' && el('beamB').textContent === '1 broken' && el('beamC2').textContent === '1 broken' && ev('beamReport') === 'yes',
     [el('beamA').textContent, el('beamB').textContent, el('beamC2').textContent]);
  ok('a broken beam is marked, nothing else happens', el('beamB').classList.contains('broken') && !el('beamA').classList.contains('broken') && gcode().length === 0 && errs.length === 0, [gcode(), errs]);

  fresh();
  ev('beamQuery')('Read button', true); await flush();
  ok('Read: one M757 through the ok ledger', JSON.stringify(gcode()) === '["M757"]' && JSON.stringify(ledger()) === '["M757"]', [gcode(), ledger()]);
  await answer(BEAMS(0, 0, 0, 0));
  ok('its own ok answers it', ledger().length === 0, ledger());

  for (const cmd of ['G28 A', 'G28 U', 'G28 A U', 'G28 X Y Z A B']) {
    fresh();
    await ev('sendCmd')(cmd); rx('ok'); await flush();
    if (ev('isFullHomeCmd')(cmd)) { rx('ok'); await flush(); }
    ok(`the ok of ${cmd} asks M757 after M756`, sent('M757') === 1 && gcode().indexOf('M756') < gcode().indexOf('M757'), gcode());
  }
  for (const cmd of ['G28', 'G28 X Y', 'G28 C', 'M18', 'G1 A5', 'M758 U3']) {
    fresh();
    await ev('sendCmd')(cmd); rx('ok'); await flush();
    if (ev('isFullHomeCmd')(cmd)) { rx('ok'); await flush(); }
    ok(`the ok of ${cmd} asks no M757`, sent('M757') === 0, gcode());
  }

  // a bridge connect asks once the greeting says the port is open
  fresh();
  viaBridge(); ev('setConnected')(true); wire.length = 0;
  ok('a bridge connect forgets the last beam values', ev('beamValues') === null && ev('beamReport') === 'unknown', [ev('beamValues'), ev('beamReport')]);
  bridge({ _rmr: 'status', serial: 'open', port: '/dev/rmr-mega' });
  ok('the greeting asks M756, M211 (#542), then M757', JSON.stringify(gcode()) === '["M756","M211","M757"]', gcode());
  webSerial();

  // older firmware
  fresh({ beams: 'unknown' });
  ev('beamQuery')('Read button', true); await flush();
  rx(UNKNOWN_M757); rx('ok'); await flush();
  ok("'Unknown command: \"M757\"': unsupported, said so on the page", ev('beamReport') === 'no' && /no M757/.test(el('beamStatus').textContent), [ev('beamReport'), el('beamStatus').textContent]);
  wire.length = 0;
  await ev('sendCmd')('G28 U'); rx('ok'); await flush();
  ok('then a G28 U asks no M757 (M756 still)', sent('M757') === 0 && sent('M756') === 1, gcode());
  rx('ok'); await flush();
  wire.length = 0;
  ev('beamQuery')('Read button', true); await flush();
  ok('the Read button still asks (the operator may retry)', sent('M757') === 1, gcode());
  rx(UNKNOWN_M757); rx('ok'); await flush();
  wire.length = 0;
  rx('start'); await flush();
  ok("'start' (maybe a new build) asks M757 again", ev('beamReport') === 'unknown' && sent('M757') === 1, [ev('beamReport'), gcode()]);
  ev(`beamReport = 'yes'`); rx('echo:Unknown command: "M7570"');
  ok('an unknown-command echo of another command is not the fallback', ev('beamReport') === 'yes');

  // == 6: the A settings no longer carry the filter feeder's numbers ==
  console.log("\n6  M92 / M203 for A, and G28 U in the keep-out model");
  fresh();
  ok('the A steps/mm field starts empty (no filter feeder 320)', String(el('stepsA').value) === '' && !/id="stepsA" value="320"/.test(html), el('stepsA').value);
  ok('the A max feedrate starts at 20 mm/s', /id="frA" value="20"/.test(html));
  el('stepsX').value = '57.1425'; el('stepsY').value = '57.1425'; el('stepsZ').value = '320'; el('stepsE').value = '1600'; el('stepsB').value = '320';
  el('stepsA').value = '';
  ev('applySteps')(); await flush();
  ok('Apply M92 with A empty leaves A out', /^M92 /.test(gcode().at(-1)) && !/\bA/.test(gcode().at(-1).slice(3)) && /X57\.1425/.test(gcode().at(-1)) && /C1600/.test(gcode().at(-1)), gcode());
  el('stepsA').value = '1333.333';
  ev('applySteps')(); await flush();
  ok('Apply M92 with A filled sends it', / A1333\.333(\s|$)/.test(gcode().at(-1)), gcode());
  // the keep-out mirror's model: G28 U homes only U, so X Y Z B stay as they were
  ev('kpPos = { X: 100, Y: 50, Z: 10, B: 20 }');
  ev('kpTrackTx')('G28 U');
  ok('G28 U leaves the keep-out model of X Y Z B alone', JSON.stringify(ev('kpPos')) === '{"X":100,"Y":50,"Z":10,"B":20}', ev('kpPos'));
  ev('kpTrackTx')('G28 A');
  ok('G28 A leaves it alone too', JSON.stringify(ev('kpPos')) === '{"X":100,"Y":50,"Z":10,"B":20}', ev('kpPos'));
  ev('kpTrackTx')('G28');
  ok('a bare G28 zeroes X Y Z B', JSON.stringify(ev('kpPos')) === '{"X":0,"Y":0,"Z":0,"B":0}', ev('kpPos'));
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exitCode = fails ? 1 : 0;
