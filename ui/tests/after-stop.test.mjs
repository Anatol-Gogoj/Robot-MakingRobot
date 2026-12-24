// Issue #594: a Stop (M410) and the commands sent before it (gcode.cpp, claude.md gotcha 27), in both UIs.
//
//   node ui/tests/after-stop.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  The two texts the pages parse are the firmware's.
// 2  "echo:Skipped after Stop: <command>": a step or a program of this page fails before the 'ok', another sender's only
//    warns, and the quoted command matches no other pattern. The 'ok' behind it still counts.
// 3  A skipped G28 homes nothing on the page: not C, not a tower, not the full home, and the lid angle comes back.
// 4  An M410 of another sender stops this page's run and program, once, with no second M410.
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI, RELEASE } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (cond, ms = 1500) => { const t0 = Date.now(); while (!cond() && Date.now() - t0 < ms) await sleep(5); return cond(); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const src = f => readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', f), 'utf8');

console.log('\n1  the firmware\'s texts');
ok('gcode.cpp prints them', src('gcode/gcode.cpp').includes('SERIAL_ECHOPGM("Skipped after Stop: ", parser.command_ptr)') && src('gcode/gcode.cpp').includes('SERIAL_ECHOPGM("; lid left at ", servo[1].read(), " deg")'));

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE), TOUCH = /Touch/.test(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const wire = ev('globalThis.__wire = []'), toast = ev('globalThis.__toast = []'), msgs = ev('globalThis.__msgs = []'), rl = ev('globalThis.__rl = []');
  ev('globalThis.WebSocket = { OPEN: 1 }');
  ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
  ev('{ const li = logInfo, le = logErr; logInfo = m => { globalThis.__msgs.push(String(m)); return li(m); }; logErr = m => { globalThis.__msgs.push("ERR " + m); return le(m); }; }');
  ev('{ const o = rlEvent; rlEvent = (k, d) => { globalThis.__rl.push(k); return o(k, d); }; }');
  ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
  const rx = l => ev('processLine')(l), bridge = m => ev('handleWSMessage')(JSON.stringify(m));
  const echo = (cmd, source = 'ws') => bridge({ _rmr: 'tx', cmd, source });
  const count = c => wire.filter(x => x === c).length;
  const fresh = (ws = false) => {
    ev('seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null; seqIdleHeld = false; zCrashSkipMarker = false; bridgeCaps = []');
    if (ev('progRunning')) ev('progStop')();
    ev('okLedgerReset')(); ev('wsOwnPending = []');
    ev('isConnected = true; useWS = ' + ws);
    ev(ws ? 'ws = { readyState: 1, send: c => { globalThis.__wire.push(c); } }' : 'ws = null; writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
    ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test'); ev('towerSetAll')('no', 'test'); ev('lidLastDeg = 115');
    wire.length = toast.length = msgs.length = rl.length = 0;
  };
  const warned = re => toast.some(t => t[0] === 'warn' && re.test(t[1]));
  // A step of this page's run in flight: [error text or null, done]
  const step = cmd => { const s = { err: null, done: false }; ev('seqBegin')(); ev('seqCmd')(cmd).then(() => { s.done = true; }, e => { s.err = e.message; }); return s; };

  console.log('\n2  a skipped command');
  {
    fresh();
    const s = step('G1 X50 F3000'); await sleep(2);
    rx('echo:Skipped after Stop: G1 X50 F3000'); await sleep(2);
    ok('a step of this page fails before its ok, and says why', !s.done && /G1 X50 F3000.*before a Stop/.test(s.err || ''), s);
    ok('...its ok still leaves the ledger', ev('okLedger').length === 1 && (rx('ok'), ev('okLedger').length === 0), ev('okLedger'));
    ev('seqEnd')('');
  }
  {
    fresh();
    ev('progLines = ["G1 X10", "G1 X20", "G1 X30"]; progIndex = 1; progRunning = true');
    ev('okLedgerAdd')('G1 X10', null);
    rx('echo:Skipped after Stop: G1 X10');
    ok('a program halts', ev('progRunning') === false && msgs.some(m => /^ERR Program halted: .*G1 X10/.test(m)), msgs);
  }
  {
    fresh(true);
    const s = step('G4 P1'); echo('G1 Y9', 'button:jog');
    rx('echo:Skipped after Stop: G1 Y9'); await sleep(2);
    ok("another sender's: a warning, and this page's run goes on", !s.err && ev('seqFaultReason') === null && warned(/another client.*G1 Y9/i), [s, toast]);
    ev('seqEnd')('');
  }
  {   // the quoted command must not be read as anything else
    for (const q of ['M118 RMR:HOMED_ALL', 'M118 Move refused: re-home', 'M118 MOTOR POWER LOST', 'M118 echo:UV LAMP OFF: x', 'M118 start']) {
      fresh(); ev('seqSetHomed')(q.includes('HOMED') ? false : true, 'test');
      const was = [ev('seqHomed'), ev('seqCHome')];
      ev('okLedgerAdd')(q, null); rx('echo:Skipped after Stop: ' + q);
      ok('quoted text is not parsed: ' + q, same([ev('seqHomed'), ev('seqCHome')], was) && ev('okLedger').length === 1, [ev('seqHomed'), ev('seqCHome')]);
    }
  }
  {
    fresh(); ev('kpPos = { X: 50, Y: 0, Z: 0, B: 0 }');
    ev('okLedgerAdd')('G1 X50', null); rx('echo:Skipped after Stop: G1 X50');
    ok('the position model forgets where the head is', ev('kpPos').X === null, ev('kpPos'));
  }
  {
    const cls = id => el(id).classList.contains('on'), ON = TOUCH ? 'fabUvOn' : 'uvOnBtn', OFF = TOUCH ? 'fabUvOff' : 'uvOffBtn';
    fresh(); ev('relaySentPin.uv = 4'); ev('relayMark')('uv', 1);
    ev('okLedgerAdd')('M42 P4 S1', null); rx('echo:Skipped after Stop: M42 P4 S1');
    ok('a skipped lamp-on: neither lamp button stays marked', !cls(ON) && !cls(OFF), [cls(ON), cls(OFF)]);
    fresh(); ev('relayMark')('uv', 0);
    ev('okLedgerAdd')('M42 P4 S1', null); ev('okLedgerAdd')('M42 P4 S0', null); rx('echo:Skipped after Stop: M42 P4 S1');
    ok('...unless a later lamp command waits: that one decides', !cls(ON) && cls(OFF), [cls(ON), cls(OFF)]);
    ev('relaySentPin.uv = null');
  }

  console.log('\n3  a skipped home or lid command');
  for (const own of [true, false]) {
    const who = own ? 'this page' : 'another sender';
    fresh(!own); ev('seqSetCHome')('unknown', 'test');
    if (own) { ev('sendCmd')('G28 C U'); await sleep(2); } else echo('G28 C U', 'button:x');
    rx('echo:Skipped after Stop: G28 C U; lid left at 115 deg'); rx('ok');
    ok(who + ': a skipped G28 C U leaves C and U as they were', ev('seqCHome') === 'unknown' && ev('towerState').U === 'no', [ev('seqCHome'), ev('towerState').U]);
    ok(who + ': the tracked lid angle comes back', ev('lidLastDeg') === 115, ev('lidLastDeg'));
    if (own) ev('sendCmd')('G28 C'), await sleep(2); else echo('G28 C', 'button:x');
    rx('ok');
    ok(who + ': the next G28 C that runs sets C homed', ev('seqCHome') === 'homed', ev('seqCHome'));
  }
  {
    fresh(); ev('seqSetHomed')(false, 'test');
    ev('sendCmd')('G28'); await sleep(2);
    ok('a manual G28 sends its marker behind it', same(wire, ['G28', 'M118 RMR:HOMED_ALL']), wire);
    rx('echo:Skipped after Stop: G28; lid left at 115 deg'); rx('ok'); rx('RMR:HOMED_ALL'); rx('ok');
    ok('...which does not unlock after a skipped G28', ev('seqHomed') === false, ev('seqHomed'));
    if (TOUCH) ok("...and there is no 'Homing complete'", !toast.some(t => /Homing complete/.test(t[1])), toast);
    ev('sendCmd')('G28'); await sleep(2); rx('ok'); rx('RMR:HOMED_ALL'); rx('ok');
    ok('the next G28 unlocks', ev('seqHomed') === true, ev('seqHomed'));
  }
  {
    fresh(); ev('sendCmd')('M280 P1 S30'); await sleep(2);
    rx('echo:Skipped after Stop: M280 P1 S30; lid left at 115 deg'); rx('ok');
    ok('a skipped lid opening: the lid still counts as closed', ev('lidLastDeg') === 115, ev('lidLastDeg'));
    if (TOUCH) ok('...on the lid buttons too', el('fabLidClose').classList.contains('on') && !el('fabLidOpen').classList.contains('on'));
  }

  console.log('\n4  an M410 of another sender');
  const cure = async () => {   // over the bridge: this page's UV block, lamp on
    fresh(true);
    el('uvSeqPin').value = '4'; el('uvTime').value = '30'; el('uvLid').checked = el('uvArgon').checked = false;
    if (ev("!!document.getElementById('uvSpinHome')")) el('uvSpinHome').checked = false;
    let seen = 0;
    const answer = () => { while (seen < wire.length) { const c = wire[seen++]; if (c[0] !== '{') { echo(c); rx('ok'); } } };
    ev('seqRunBlock')('uv');
    await until(() => { answer(); return wire.includes('M42 P4 S1'); }); answer(); await sleep(5);
    return answer;
  };
  for (const [name, source, button] of [['another page', 'ws', false], ['the panel button', 'button:stop', true]]) {
    const answer = await cure();
    ok(name + ': the cure runs', ev('seqRunning') === true && ev('uvCureLit') === true, [ev('seqRunning'), ev('uvCureLit')]);
    const n = wire.length;
    echo('M410', source); if (button) bridge({ _rmr: 'button', name: 'stop', cmd: 'M410', action: 'stop' });
    await until(() => !ev('seqRunning')); answer(); await sleep(5);
    ok(name + ': the run stops, the lamp goes off, X and Y are released, no M410 from here', !ev('seqRunning') && same(wire.slice(n), ['M42 P4 S0', RELEASE]), wire.slice(n));
    ok(name + ': it stops once', rl.filter(k => k === 'seq.stop').length === 1 && toast.filter(t => /Stopped/.test(t[1])).length === 1, [rl, toast]);
  }
  {
    await cure();
    ev('seqStop')(); await until(() => !ev('seqRunning'));
    ok("this page's own Stop sends one M410", count('M410') === 1, wire);
    ev('seqBegin')();   // a new run, before the bridge has echoed that M410
    for (const c of wire.slice(wire.indexOf('M410')).filter(x => x[0] !== '{')) echo(c);
    ok('...and its late echo does not stop the next run', ev('seqAbort') === false, ev('seqAbort'));
    ev('seqEnd')('');
  }
  {
    fresh(true); ev('progLines = ["G4 S1", "G4 S1"]; progIndex = 1; progRunning = true');
    echo('M410'); ok('a program stops too', ev('progRunning') === false);
    fresh(true); ev('progLines = ["G4 S1", "G4 S1"]; progIndex = 1; progRunning = true');
    for (const c of ['M4100', 'M41', 'G1 X1 ; M410', 'M114']) echo(c, 'button:x');
    ok('...but only for an M410', ev('progRunning') === true);
    ev('progStop')(); toast.length = 0; echo('M410');
    ok('nothing runs: no message', toast.length === 0, toast);
  }
  {
    fresh(); step('G4 P1').err; await sleep(2);
    await ev('sendCmd')('M410'); await sleep(2);
    ok("an M410 typed on this page stops its run, once", ev('seqAbort') === true && count('M410') === 1, [ev('seqAbort'), wire]);
    ev('seqEnd')('');
  }
  for (const program of [false, true]) {   // a jog behind an index search, a Stop, a new run, and only then the skip line of the jog
    fresh();
    ev('sendCmd')('M752'); ev('sendCmd')('G1 X50 F3000'); ev('sendCmd')('M410'); await sleep(2);
    let s = null;
    if (program) { ev('progLines = ["G4 S1", "G4 S1"]; progIndex = 1; progRunning = true'); ev('okLedgerAdd')('G4 S1', null); }
    else s = step('G4 P1');
    await sleep(2);
    rx('ok'); rx('echo:Skipped after Stop: G1 X50 F3000'); rx('ok'); await sleep(2);
    ok('an old skip line leaves a new ' + (program ? 'program' : 'run') + ' alone', program ? ev('progRunning') === true : !s.err && ev('seqFaultReason') === null, [s, msgs]);
    ev(program ? 'progStop' : 'seqEnd')('');
  }
  for (const [cmd, again] of [['M750 S1000 D50', 1], ['G1 X50 F3000', 1], ['M42 P4 S1', 1], ['M42 P4 S0', 0], ['M114', 0], ['G90', 0]]) {
    fresh(true); step(cmd).err; await sleep(2);   // sent, but the bridge has written another sender's M410 before it
    echo('M410', 'button:stop'); await sleep(2);
    ok(`a ${cmd} on its way behind another sender's Stop: ${again ? 'one more M410 follows it' : 'no second M410'}`, count('M410') === again && (!again || wire.indexOf('M410') > wire.indexOf(cmd)), wire);
    ev('seqEnd')('');
  }
  if (TOUCH) {
    const cls = id => el(id).classList.contains('on');
    fresh(true); ev('jogRepeatInterval = 1; clearInterval = () => {}');
    echo('M410', 'button:stop'); ok('a held jog button ends at a Stop', ev('jogRepeatInterval') === null, ev('jogRepeatInterval'));
    fresh(); ev('gripClose')(); await sleep(2); rx('ok'); ev('gripOpen')(); await sleep(2);
    rx('echo:Skipped after Stop: M280 P0 S170'); ok('a skipped gripper move: neither button stays marked', !cls('fabGripOpen') && !cls('fabGripClose'));
    rx('ok'); ev('gripOpen')(); ev('gripClose')(); await sleep(2);
    rx('echo:Skipped after Stop: M280 P0 S170'); ok('...unless a later gripper move waits', !cls('fabGripOpen') && cls('fabGripClose'));
  }
  {   // Start Spin closes the lid first; a Stop in that time must not be followed by the M750
    fresh(true); el('spinRPM').value = '1000';
    ev('spinStart')(); await sleep(2);
    for (const c of wire.filter(x => x[0] !== '{')) echo(c);
    ok('setup: Start Spin waits for the lid', wire.some(c => /^M280 P1/.test(c)) && !wire.some(c => /^M750/.test(c)), wire);
    echo('M410'); rx('ok'); rx('ok'); await sleep(5);
    ok('Start Spin sends no M750 after a Stop', !wire.some(c => /^M750/.test(c)) && msgs.some(m => /not started, a Stop/.test(m)), wire);
  }
}
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
