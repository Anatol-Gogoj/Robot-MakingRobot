// Issue #447: both pages handle the Z crash input's lines (z_crash.cpp, compiled with Gripper-B).
// No firmware is needed: the tests feed the documented lines (claude.md gotcha 32).
//   - echo:Z CRASH STOP -- ...: the firmware aborted motion, cleared its queue and unhomed Z. Like
//     MOTOR POWER LOST: the ok ledger is lost (a running program halts), a running sequence faults
//     on every page and the full-home flag drops. Unlike it: C, the towers and the relays are kept.
//   - echo:Move refused: re-home (G28) after Z crash stop: the move lock. The existing re-home
//     handler faults the run and drops the flag; its fault text now names the cause from the line.
//   - echo:Move refused: Z crash input open (...): the input reads open with no trip latched. Like
//     the keep-out refusal: error, fault and program halt only for the page that sent the move.
//   - echo:Home refused: Z crash switch open (...) / Z crash stop (home Z first ...): the G28 homed
//     Z at most and did not open the lid; its HOMED_ALL marker must not unlock.
//
//   node ui/tests/z-crash.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));
const sleep = ms => new Promise(r => setTimeout(r, ms));

// The firmware's lines, verbatim (z_crash.cpp, G0_G1.cpp, G28.cpp, motor_power.cpp).
const TRIP = 'echo:Z CRASH STOP -- motion halted; re-home (G28) required';
const LOCKED = 'echo:Move refused: re-home (G28) after Z crash stop';
const OPEN = 'echo:Move refused: Z crash input open (lift Z, check the float switch)';
const G28_REFUSED = 'echo:Home refused: Z crash switch open (lift the head off the obstruction, check the float switch, then G28)';
const G28_NO_Z = 'echo:Home refused: Z crash stop (home Z first: G28 or G28 Z)';
const MP_LOCKED = 'echo:Move refused: re-home (G28) after motor power loss';

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  if (ev('typeof zCrashOpenRx') !== 'function') { ok('the page has the Z crash handling', false, 'missing'); continue; }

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
  ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
  const rx = line => ev('processLine')(line);
  const bridge = m => ev('handleWSMessage')(JSON.stringify(m));
  const homed = () => ev('seqHomed');
  const cState = () => ev('seqCHome');
  const tower = a => ev('towerState')[a];
  const gcode = () => wire.filter(w => w[0] !== '{');
  function fresh() {
    wire.length = 0; errs.length = 0; toasts.length = 0;
    ev('isConnected = true'); webSerial();
    ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test');
    ev('towerSet')('A', 'ref', 'test'); ev('towerSet')('U', 'ref', 'test');
    ev('seqRunning = false'); ev('seqFaultReason = null');
    wire.length = 0; errs.length = 0; toasts.length = 0;
  }

  // == 1: the trip line ==
  console.log('\n1  echo:Z CRASH STOP');
  fresh();
  rx(TRIP); await flush();
  ok('nothing running: the full-home flag drops, an error toast', homed() === false && toasts.some(t => t.k === 'error' && /Z CRASH STOP/.test(t.m)), [homed(), toasts]);
  ok('C and both towers are kept (the firmware unhomed Z only)', cState() === 'homed' && tower('A') === 'ref' && tower('U') === 'ref', [cState(), tower('A'), tower('U')]);
  ok('it sends nothing', gcode().length === 0, gcode());

  fresh();
  ev('seqRunning = true'); ev('seqAbort = false');
  {
    let err = null;
    const p = ev('seqCmd')('G1 Z40').catch(e => { err = e; });
    await flush();
    rx(TRIP); await flush();
    await p;
    ok('a running sequence faults at once, naming the crash stop', err !== null && /Z CRASH STOP/.test(ev('seqFaultReason') || ''), [err && err.message, ev('seqFaultReason')]);
    ok('the ok ledger is cleared (the firmware dropped its queue)', ev('okLedger.length') === 0, ev('okLedger.length'));
    ev('seqRunning = false'); ev('seqFaultReason = null');
  }

  fresh();
  el('progTextarea').value = ['G90', 'G1 Z40 F600', 'G1 X5'].join('\n');
  el('progWaitOk').checked = true;
  ev('progRun')(); await flush();
  rx('ok'); await flush();
  ok('program line 2 (the Z descent) sent', gcode().at(-1) === 'G1 Z40 F600', gcode());
  rx(TRIP); await flush();
  ok('the program is halted by the trip', ev('progRunning') === false, ev('progRunning'));
  rx('ok'); await flush(); await sleep(60);
  ok('a late ok sends nothing more', gcode().at(-1) === 'G1 Z40 F600', gcode());

  // == 2: the move lock ==
  console.log('\n2  "Move refused: re-home (G28) after Z crash stop"');
  fresh();
  ev('seqRunning = true'); ev('seqAbort = false');
  rx(LOCKED); await flush();
  ok('the flag drops and the run faults, naming the Z crash stop', homed() === false && /after Z crash stop/.test(ev('seqFaultReason') || '') && !/motor/.test(ev('seqFaultReason') || ''), [homed(), ev('seqFaultReason')]);
  ev('seqRunning = false'); ev('seqFaultReason = null');
  fresh();
  ev('seqRunning = true'); ev('seqAbort = false');
  rx(MP_LOCKED); await flush();
  ok('the motor-power lock still faults, now naming its own cause', homed() === false && /after motor power loss/.test(ev('seqFaultReason') || ''), ev('seqFaultReason'));
  ev('seqRunning = false'); ev('seqFaultReason = null');

  // == 3: the open input ==
  console.log('\n3  "Move refused: Z crash input open": error for the sender, warn elsewhere');
  fresh();
  rx(OPEN); await flush();
  ok('nothing running: an error and a toast, the flags kept',
     errs.some(e => /Z crash input open/.test(e)) && toasts.some(t => t.k === 'error' && /Z crash input open/.test(t.m)) && homed() === true && cState() === 'homed',
     [errs, toasts, homed(), cState()]);
  fresh();
  el('progTextarea').value = ['G90', 'G1 X20 F600', 'G1 X5'].join('\n');
  el('progWaitOk').checked = true;
  ev('progRun')(); await flush();
  rx('ok'); await flush();
  rx(OPEN); await flush();
  ok('own program: halted on the refusal line', ev('progRunning') === false && errs.some(e => /^Program halted: .*Z crash input open/.test(e)), [ev('progRunning'), errs]);
  rx('ok'); await flush(); await sleep(60);
  ok("the refused line's ok sends nothing more", gcode().at(-1) === 'G1 X20 F600', gcode());
  fresh();
  viaBridge();
  ev('seqRunning = true'); ev('seqAbort = false'); ev('seqFaultReason = null');
  {
    let err = null, done = false;
    const p = ev('seqCmd')('G1 X1').then(() => { done = true; }, e => { err = e; });
    await flush();
    bridge({ _rmr: 'tx', cmd: 'G1 Y5', source: 'ws' });   // another client's move, written first
    bridge({ _rmr: 'tx', cmd: 'G1 X1', source: 'ws' });
    rx(OPEN); rx('ok'); await flush();
    ok("bridge, another client's move refused: this page's step is not failed", err === null && ev('seqFaultReason') === null, [err && err.message, ev('seqFaultReason')]);
    ok('it is warned, not shown as an error', toasts.some(t => t.k === 'warn' && /Another client's move refused: Z crash input open/.test(t.m)) && !errs.some(e => /Z crash input/.test(e)), [toasts, errs]);
    rx('ok');
    const t0 = Date.now(); while (!done && err === null && Date.now() - t0 < 500) await sleep(5);
    ok("its own step then completes on its own 'ok'", done && err === null, err && err.message);
    ev('seqRunning = false'); ev('seqFaultReason = null');
  }
  webSerial();

  // == 4: the refused G28 ==
  console.log('\n4  "Home refused: Z crash ..."');
  for (const [what, line] of [['switch open', G28_REFUSED], ['after a trip, no Z', G28_NO_Z]]) {
    fresh();
    ev('lidTrackTx')('M280 P1 S115');
    ev('lidTrackTx')('G28');
    ok(`${what}: a G28 sent sets the tracked lid to its home angle`, ev('lidLastDeg') !== 115, ev('lidLastDeg'));
    ev('seqRunning = true'); ev('seqAbort = false');
    rx(line); await flush();
    ok(`${what}: the flag drops, the run faults, an error toast`, homed() === false && /refused G28/.test(ev('seqFaultReason') || '') && toasts.some(t => t.k === 'error' && /G28 refused/.test(t.m)), [homed(), ev('seqFaultReason'), toasts]);
    ok(`${what}: the lid angle goes back to its value before the G28 (this G28 did not move it)`, ev('lidLastDeg') === 115, ev('lidLastDeg'));
    ev('seqRunning = false'); ev('seqFaultReason = null');
    rx('ok'); rx('echo:RMR:HOMED_ALL'); await flush();
    ok(`${what}: the HOMED_ALL marker behind the refused G28 does not unlock`, homed() === false, homed());
  }
  fresh(); ev('seqSetHomed')(false, 'test');
  ev('homedTrackTx')('G28');
  rx('ok'); rx('echo:RMR:HOMED_ALL'); await flush();
  ok('the next G28 marker unlocks again', homed() === true, homed());
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
