// Issue #638: the X1P storage tower and the pages. The pages do not know the tower. A refused command still
// answers "ok", so what stops a program is one line of the firmware: "Move refused: A not referenced (X1P ...)".
// This test takes the lines from the firmware's source and feeds them to the shipped pages.
//   - Every refusal and every lock halts a program on that line. The next line, the head going down, is never sent.
//   - The same for a run of the Process Sequencer. Another client's refusal leaves this page's program alone.
//   - The tower's text sets off nothing else: the full home of X, Y, Z and B stays, and so does C.
//   - The lines that mean success, and the report, halt nothing.
//
//   node ui/tests/x1p-lock.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const flush = () => sleep(0);

// == The firmware's own words ==
const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower.cpp'), 'utf8');
const core = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower_core.h'), 'utf8');
const names = core.match(/enum Why : uint8_t \{([\s\S]*?)WHY_COUNT/)[1].replace(/\/\/.*/g, '').match(/\b[A-Z][A-Z_]+\b/g);
const texts = Object.fromEntries([...src.matchAll(/case ([A-Z_]+): *return F\("([^"]*)"\);/g)].map(m => [m[1], m[2]]));
const refuse = src.slice(src.indexOf('static bool refuse('), src.indexOf('static void said('));
const [start, locked, end, close] = [...refuse.matchAll(/ECHO(?:LN)?PGM\("([^"]*)"\)/g)].map(m => m[1]);
const firstFault = names.indexOf('STOP');
// Two refusals name the slot of the set that is out
const [, slotNames, OUT] = refuse.match(/if \(([^()]*)\) SERIAL_ECHOPGM\("([^"]*)", int\(tower\.out\)\);/), withSlot = slotNames.match(/\b[A-Z][A-Z_]+\b/g);
// Each refusal is one line of its own, and each command prints it or its OK, never both
const flat = src.replace(/\s+/g, ' '), has = s => flat.includes(s);
const said = src.slice(src.indexOf('static void said('), src.indexOf('void stopped()'));
const OK = what => 'echo:' + said.match(/ECHOPGM\("([^"]*)"\)/)[1] + what + said.match(/ECHOLNPGM\("([^"]*)"/)[1] + '3';
const report = src.slice(src.indexOf('void report() {'));
const parts = [...report.matchAll(/(?:ECHOPGM\(|flag\(F\()"([^"]*)"/g)].map(m => m[1]).filter(s => /=/.test(s));
const REPORT = 'echo:' + parts.map(s => s + (/deck=/.test(s) ? 'set' : /(?: A| U|inB|backA)=$/.test(s) ? '0.000' : /lock=/.test(s) ? texts.STOP : '1')).join('');
const lines = names.filter(n => n !== 'FINE' && n !== 'LOCKED')
  .map(n => 'echo:' + start + (names.indexOf(n) >= firstFault ? locked + texts[n] + end : texts[n] + (withSlot.includes(n) ? OUT + '16' : '')) + close);
const LOCK = lines[lines.length - 1];
console.log('\n=== the firmware\'s lines ===');
ok('one text for each reason', names.length > 30 && names.every(n => texts[n]), names.filter(n => !texts[n]));
ok('every line starts with the refusal that the pages know', lines.every(l => /^echo:Move refused: A not referenced \(X1P .+\)$/.test(l)), lines.filter(l => !/^echo:Move refused: A not referenced \(X1P .+\)$/.test(l)));
ok('a refusal is printed as one whole line, and says so to its caller', /if \(w == FINE\) return false;\s*SERIAL_ECHO_START\(\);/.test(refuse) && /SERIAL_ECHOLNPGM\("\)"\);\s*return true;/.test(refuse), refuse);
ok('a take and a put say that they worked only without a refusal', has('if (!refuse(tower.take(slot))) said(F("take"), slot);') && has('if (!refuse(tower.put(slot, looked))) said(F("put"), slot);'), said);
ok('every other command prints its refusal', ['refuse(tower.home(doU, doA));', 'refuse(tower.expect(empty));', 'refuse(tower.setTeach(on));', 'refuse(tower.jog(ax, target, feed));', 'return refuse(tower.gantry('].every(has));
ok('the report is known', parts.length === 15 && OK('take') === 'echo:RMR_X1P_OK: take S3', [parts, OK('take')]);
ok('the refusals about a set that is out name its slot', withSlot.join() === 'NOT_TAKEN,SET_OUT' && OUT === '; out=' && lines.filter(l => l.endsWith('; out=16)')).length === 2, [withSlot, OUT]);
ok('no line is longer than 160 characters', lines.every(l => l.length <= 160), lines.filter(l => l.length > 160));

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const { ev, el } = loadUI(FILE, {}, 'B');         // the tower works with Gripper-B
  ev('globalThis.WebSocket = { OPEN: 1 }');
  const wire = ev('globalThis.__wire = []'), errs = ev('globalThis.__errs = []');
  ev('{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }');
  ev('boardGate = () => true');                       // the head check of #542 has its own test
  const rx = line => ev('processLine')(line);
  const state = () => JSON.stringify([ev('seqHomed'), ev('seqCHome')]);
  function fresh(bridge = false) {
    if (ev('progRunning')) ev('progStop')();
    ev('isConnected = true');
    if (bridge) { ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); }
    else { ev('useWS = false'); ev('ws = null'); ev('writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }'); }
    ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test');
    ev('seqRunning = false'); ev('seqAbort = false'); ev('seqFaultReason = null');
    wire.length = 0; errs.length = 0;
  }
  const DOWN = 'G1 Z60 F600';
  async function program(...list) {
    el('progTextarea').value = list.join('\n'); el('progWaitOk').checked = true;
    ev('progRun')(); await flush();
  }
  const sent = c => wire.includes(c);

  // 1: every line of the firmware halts the program, before the ok that follows it
  const went = [], blamed = [];
  for (const line of lines) {
    fresh(); const before = state();
    await program('M760 S3', DOWN);
    if (!sent('M760 S3') || !ev('progRunning')) { went.push('not started: ' + line); continue; }
    rx(line); const stopped = !ev('progRunning');
    rx('ok'); await flush(); await flush();
    if (!stopped || sent(DOWN)) went.push(line);
    if (state() !== before || !errs.some(e => /^Program halted/.test(e))) blamed.push([line, state(), errs.slice()]);
  }
  ok(`a take that ends in any of the ${lines.length} lines halts the program, and the head stays up`, !went.length, went);
  ok('the page says that the program was halted, and keeps the homes of X, Y, Z, B and C', !blamed.length, blamed);
  await sleep(80);
  ok('nothing goes out later either', !sent(DOWN), wire.slice());

  // 2: a lock that came between two commands: the next move is refused, and the line after it is not sent
  fresh(); await program('G1 X506 Y85 F6000', DOWN);
  rx(LOCK); rx('ok'); await flush();
  ok('a lock found by the next move halts the program too', !ev('progRunning') && !sent(DOWN), wire.slice());

  // 3: a refused home of the tower, alone and with the other axes. It is no failed home of the gantry
  const PUSH = lines.find(l => l.includes(texts.PUSH_FORK));
  for (const home of ['G28 U A', 'G28 U', 'G28']) {
    fresh(); const before = state();
    await program(home, DOWN);
    rx(PUSH); rx('ok'); await flush();
    ok(`a refusal in answer to ${home} halts the program`, sent(home) && !ev('progRunning') && !sent(DOWN) && state() === before, [wire.slice(), state()]);
  }

  // 4: what is no refusal
  fresh(); await program('M760 S3', DOWN);
  rx(OK('take')); rx('ok'); await flush();
  ok('a take that worked goes on', ev('progRunning') === true && sent(DOWN), wire.slice());
  fresh(); await program('M762', 'G90');
  rx(REPORT); rx('ok'); await flush();
  ok('the report alone halts nothing', ev('progRunning') === true && sent('G90'), wire.slice());

  // 5: a run of the Process Sequencer
  fresh(); ev('seqRunning = true');
  let done = false, err = null;
  ev('seqCmd')('M760 S3').then(() => { done = true; }, e => { err = String(e && e.message || e); });
  await flush(); rx(LOCK); rx('ok'); await flush();
  ok('a run of the sequencer fails on the line', !done && err !== null && !!ev('seqFaultReason'), [done, err, ev('seqFaultReason')]);
  ev('seqRunning = false');

  // 6: over the bridge, the take of another client
  fresh(true); await program('G4 S5', 'G90');
  ev('okLedger.unshift({ cmd: "M760 S3", own: false })');
  rx(LOCK); await flush();
  ok("another client's refused take leaves this page's program running", ev('progRunning') === true, errs.slice());
  ev('progStop')();
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
