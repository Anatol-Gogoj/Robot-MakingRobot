// Issues #593 and #404: what a G28 refuses with a low head, and the lid it leaves, in both UIs (claude.md gotcha 2).
//
//   node ui/tests/g28-rules.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  The lines are the firmware's (tools/g28_rules_host_test.py runs its rules).
// 2  "echo:Home refused: X and Y need the head up: <why>" fails the sender's step or program before the 'ok' and only warns
//    on another page. The marker behind it unlocks nothing.
// 3  "echo:G28: lid left at <n> deg" puts the lid angle back that the page assumed when the G28 was sent, whoever sent it.
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const src = f => readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', f), 'utf8');
const LEFT = n => 'echo:G28: lid left at ' + n + ' deg';
const HEAD = 'echo:Home refused: X and Y need the head up: ';
const WHY = { 'head low': 'head low (Z 20.00, limit 0.50), raise it first (G1 Z0)', 'Z not homed': 'Z not homed, home first (G28)',
              'Z crash': 'Z crash stop, home Z first (G28)', 'no motor power': 'no motor power (E-stop, contactor or the wire to pin 43)' };

console.log('\n1  the firmware\'s texts');
ok('G28.cpp and rmr_guards.cpp print them', src('gcode/calibrate/G28.cpp').includes('SERIAL_ECHO_MSG("G28: lid left at ", servo[1].read(), " deg")')
   && src('feature/rmr_guards.cpp').includes('SERIAL_ECHOPGM("' + HEAD.slice(5) + '")')
   && ['"head low (Z "', '"), raise it first (G1 Z0)"', '"Z not homed, home first (G28)"', '"Z crash stop, home Z first (G28)"'].every(p => src('feature/rmr_guards.cpp').includes(p)));

for (const FILE of process.argv.slice(2)) {
  const { ev } = loadUI(FILE), TOUCH = /Touch/.test(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const wire = ev('globalThis.__wire = []'), toast = ev('globalThis.__toast = []'), msgs = ev('globalThis.__msgs = []');
  ev('globalThis.WebSocket = { OPEN: 1 }');
  ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
  ev('{ const li = logInfo, le = logErr; logInfo = m => { globalThis.__msgs.push(String(m)); return li(m); }; logErr = m => { globalThis.__msgs.push("ERR " + m); return le(m); }; }');
  ev('homeQuery = () => {}');
  const rx = l => ev('processLine')(l);
  const echo = (cmd, source = 'button:x') => ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd, source }));
  const fresh = (ws, lid = 115) => {
    ev('seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null; seqIdleHeld = false; zCrashSkipMarker = false; bridgeCaps = []');
    if (ev('progRunning')) ev('progStop')();
    ev('okLedgerReset')(); ev('wsOwnPending = []'); ev('isConnected = true; useWS = ' + !!ws);
    ev(ws ? 'ws = { readyState: 1, send: c => { globalThis.__wire.push(c); } }' : 'ws = null; writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
    ev('seqSetHomed')(false, 'test'); ev('seqSetCHome')('unknown', 'test'); ev('lidLastDeg = ' + lid);
    wire.length = toast.length = msgs.length = 0;
  };

  console.log('\n2  X and Y refused under a low head');
  for (const [name, why] of Object.entries(WHY)) {
    fresh();
    const s = { err: null }; ev('seqBegin')(); ev('seqCmd')('G28 X Y Z B').catch(e => { s.err = e.message; }); await sleep(2);
    rx(HEAD + why); await sleep(2);
    ok(name + ': the step of this page fails before its ok and says why', (s.err || '').includes('X and Y need the head up: ' + why), s);
    ok(name + ': an error toast', toast.some(t => t[0] === 'error' && /head up/.test(t[1])), toast);
    ev('seqEnd')('');
  }
  fresh();
  ev('progLines = ["G28 X Y B", "G1 X20"]; progIndex = 1; progRunning = true'); ev('okLedgerAdd')('G28 X Y B', null);
  rx(HEAD + WHY['head low']);
  ok('a program halts', ev('progRunning') === false && msgs.some(m => /^ERR Program halted: .*head up/.test(m)), msgs);
  fresh(true);
  ev('seqBegin')(); echo('G28 X Y B'); rx(HEAD + WHY['head low']); await sleep(2);
  ok("another sender's: one warning, this page's run goes on", ev('seqFaultReason') === null && same(toast.map(t => t[0]), ['warn']), toast);
  ev('seqEnd')('');
  fresh();
  ev('sendCmd')('G28 X Y Z B'); await sleep(2); rx(HEAD + WHY['Z crash']); rx('ok'); rx('RMR:HOMED_ALL'); rx('ok');
  ok('the marker behind a refused G28 does not unlock', ev('seqHomed') === false && wire.length === 2, [ev('seqHomed'), wire]);
  if (TOUCH) ok("...and there is no 'Homing complete'", !toast.some(t => /Homing complete/.test(t[1])), toast);

  console.log('\n3  the lid angle after a G28 that left the lid');
  for (const ws of [false, true]) for (const [cmd, lid] of [['G28 C', 115], ['G28 B', 60], ['G28 A U', 115]]) {
    fresh(ws, lid);
    if (ws) echo(cmd); else { ev('sendCmd')(cmd); await sleep(2); }
    const assumed = ev('lidLastDeg');
    rx(LEFT(lid)); rx('ok');
    ok(`${ws ? 'another sender' : 'this page'}, ${cmd}: 30 until the line, then ${lid} again`, assumed === 30 && ev('lidLastDeg') === lid && !toast.some(t => t[0] !== 'success'), [assumed, ev('lidLastDeg'), toast]);
  }
  fresh(false, 30); ev('sendCmd')('G28 C'); await sleep(2); rx(LEFT(93)); rx('ok');
  ok('93 deg is the angle after a reset: unknown', ev('lidLastDeg') === null, ev('lidLastDeg'));
  fresh(false, 115); ev('sendCmd')('G28 C'); ev('sendCmd')('M280 P1 S50'); await sleep(2); rx(LEFT(115));
  ok('a lid command already on its way decides instead', ev('lidLastDeg') === 50, ev('lidLastDeg'));
}
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
