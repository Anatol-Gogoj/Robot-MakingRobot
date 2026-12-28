// Issue #542: HEAD, the setting that must match the firmware's RMR_HEAD, and the M211 board check.
//
//   node ui/tests/heads.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  Gripper-A: what the page shows, and that no control and no move is locked.
// 2  Gripper-B: what the page shows; the position after a G28; every sequence that moves the head stays in range.
// 3  Gripper-B: the gripper controls, the Stamp block, Run All with it, and programs with an M280 P0 S are locked.
// 4  Gripper-B: a place outside the range is not sent, and only where the page is sure.
// 5  The board check for both heads: the report, the banner, what it locks and what it leaves alone.
// keepout.test.mjs compares HEAD and HEADS with the firmware's files.
//
// Given several pages, it runs itself once per page, each in its own process.
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { loadUI, insideHold } from './harness.mjs';

const FILES = process.argv.slice(2);
if (FILES.length > 1) {
  const runs = await Promise.all(FILES.map(f => new Promise(res => {
    let out = '';
    const p = spawn(process.execPath, [fileURLToPath(import.meta.url), f]);
    p.stdout.on('data', d => { out += d; }); p.stderr.on('data', d => { out += d; });
    p.on('close', code => res({ code, out }));
  })));
  runs.forEach(r => process.stdout.write(r.out));
  process.exit(runs.some(r => r.code !== 0) ? 1 : 0);
}
const FILE = FILES[0], TOUCH = /Touch/.test(FILE);
const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const waitFor = async (pred, ms = 8000) => { const t0 = Date.now(); while (!pred() && Date.now() - t0 < ms) await sleep(3); return pred(); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const GRIPPER_MSG = 'Gripper-A only: with Gripper-B, servo 0 drives the pushers';
const STAMP_MSG = "Stamp has only Gripper-A's places and heights";
const LOCKED_IDS = TOUCH ? ['fabGripOpen', 'fabGripClose', 'servo0Override', 'servo0OverrideBtn']
                         : ['servo0', 'servo0SetBtn', 'servo0OpenBtn', 'servo0CloseBtn', 'servo0Override', 'servo0OverrideBtn'];
const RANGE = { A: { X: [0, 770], Y: [0, 200], Z: [0, 186] }, B: { X: [16, 770], Y: [0, 170], Z: [0, 40] } };
const f2 = v => v.toFixed(2);
// M211's second line as print_pos() writes it, axes X Y Z A B C U. shift: what a G92 or an M206 adds to both ends.
const report = (r, shift = {}) => {
  const word = (a, i) => ' ' + a + f2((r[a] || { A: [0, 195.242], B: [0, 295], C: [0, 125], U: [0, 225.877] }[a])[i] + (shift[a] || 0));
  const all = i => ['X', 'Y', 'Z', 'A', 'B', 'C', 'U'].map(a => word(a, i)).join('');
  return '  Min: ' + all(0) + '   Max: ' + all(1);
};

// The page for one head on a small fake Marlin: limits of `board`, homes to their minimum, one 'ok' per line.
function open(head, board = RANGE[head]) {
  const ui = loadUI(FILE, undefined, head), { ev } = ui;
  const p = Object.assign(ui, { board, answering: true, answered: 0, pos: { X: 0, Y: 0, Z: 0, B: 0, C: 10 }, rel: false, shift: {}, m211: true });
  ev('globalThis.WebSocket = { OPEN: 1 }'); ev('confirm = () => true');
  p.wire = ev('globalThis.__wire = []'); p.toast = ev('globalThis.__toast = []'); p.errs = ev('globalThis.__errs = []');
  ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
  ev('{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }');
  p.rx = line => ev('processLine')(line.trim());   // both transports hand it over trimmed
  p.gcode = () => p.wire.filter(c => c[0] !== '{');
  p.moves = () => p.gcode().filter(c => /^G[01] /.test(c));
  p.run = cmd => {
    let m;
    if (/^G90/.test(cmd)) p.rel = false;
    else if (/^G91/.test(cmd)) p.rel = true;
    else if (/^G[01] /.test(cmd)) for (const w of cmd.matchAll(/([XYZBC])(-?[\d.]+)/g)) {
      const [lo, hi] = p.board[w[1]] || [-1e9, 1e9], to = (p.rel ? p.pos[w[1]] : 0) + +w[2];
      p.pos[w[1]] = Math.min(hi, Math.max(lo, to));
      if (p.pos[w[1]] !== to) p.cut.push(cmd);
    }
    else if (/^G28/.test(cmd)) for (const a of cmd.slice(3).match(/[XYZBC]/g) || ['X', 'Y', 'Z', 'B']) p.pos[a] = (p.board[a] || [0])[0];
    else if (cmd === 'M114') p.rx(`X:${f2(p.pos.X)} Y:${f2(p.pos.Y)} Z:${f2(p.pos.Z)} A:0.00 B:${f2(p.pos.B)} C:${f2(p.pos.C)} Count X:0 Y:0 Z:0 A:0 B:0 C:0`);
    else if (cmd === 'M211' && p.m211) { p.rx('  M211 S1 ; ON'); p.rx(report(p.board, p.shift)); }
    else if (cmd === 'M752') ['echo:SPIN STATE:HOMING', 'echo:SPIN OK: INDEX_COMPLETE'].forEach(p.rx);
    else if ((m = /^M118 (.*)/.exec(cmd))) p.rx(m[1]);
  };
  p.answer = () => { while (p.answered < p.wire.length) { const c = p.wire[p.answered++]; if (c[0] !== '{') c.split('\n').forEach(l => { p.run(l); p.rx('ok'); }); } };
  p.idle = () => waitFor(() => p.answered === p.wire.length);
  // A board that has just homed all axes
  p.fresh = ({ homed = true, at = {} } = {}) => {
    ev('isConnected = true; useWS = false; ws = null; wsOwnPending = []'); ev('okLedgerReset')();
    ev('writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
    ev('seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null'); if (ev('progRunning')) ev('progStop')();
    p.shift = {}; p.rel = false; p.cut = []; p.m211 = true; p.answering = true;
    Object.assign(p.pos, { X: p.board.X[0], Y: p.board.Y[0], Z: 0, B: 0, C: 10 }, at);
    p.wire.length = 0; p.answered = 0;
    p.rx('start'); p.answer();
    ev('seqSetHomed')(homed, 'test'); ev('seqSetCHome')(homed ? 'homed' : 'no', 'test'); ev('lidLastDeg = 30');
    p.run('M114');
    p.wire.length = 0; p.answered = 0; p.toast.length = p.errs.length = 0;
  };
  (async () => { for (;;) { if (p.answering) p.answer(); await sleep(1); } })();
  return p;
}
const program = async (p, text) => { p.el('progTextarea').value = text; p.ev('progRun')(); await waitFor(() => !p.ev('progRunning')); await p.idle(); };
const enable = (p, ids) => p.ev('SEQ_BLOCKS').forEach(b => { p.ev(`seqIsEnabled = id => ${JSON.stringify(ids)}.includes(id)`); });

console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
const A = open('A'), B = open('B');

console.log('\n1  Gripper-A: as before');
ok('the limits text', same(['limX', 'limY', 'limZ'].map(i => A.el(i).textContent), ['0–770', '0–200', '0–186']), ['limX', 'limY', 'limZ'].map(i => A.el(i).textContent));
ok('the text about Y above 150 stays as in the markup', A.el('limYNote').textContent === '' && /<span id="limYNote"><b>Y above 150 only on the right half/.test(readFileSync(FILE, 'utf8')), A.el('limYNote').textContent);
ok('the Stamp fields go to 186', +A.el('stampForce').max === 186 && +A.el('stampLiftZ').max === 186, A.el('stampForce').max);
ok('no control is locked', LOCKED_IDS.every(i => !A.el(i).disabled && !A.el(i).classList.contains('head-locked')));
A.fresh();
if (TOUCH) { A.ev('gripOpen')(); await A.idle(); A.ev('gripClose')(); await A.idle(); } else { A.el('servo0').value = 90; A.ev('setServo')(0); }
A.el('servo0Override').value = '85'; A.ev('servo0OverrideSend')(); await A.idle();
ok('the gripper controls send M280 P0', A.gcode().filter(c => /M280 P0 S/.test(c)).length === (TOUCH ? 3 : 2) && A.gcode().at(-1) === 'M280 P0 S85', A.gcode());
A.fresh({ at: { X: 400 } });
await A.ev('sendCmd')('G1 Y205'); await A.ev('sendCmd')('G1 X773'); await A.idle();
ok('a place outside the range is sent as before (the firmware cuts it)', same(A.gcode(), ['G1 Y205', 'G1 X773']) && !A.toast.length, [A.gcode(), A.toast]);
A.fresh();
await program(A, 'M280 P0 S90\nG1 Y0');
ok('a program with M280 P0 runs', same(A.gcode(), ['M280 P0 S90', 'G1 Y0']), A.gcode());

console.log('\n2  Gripper-B: limits and sequences');
ok('the limits text', same(['limX', 'limY', 'limZ'].map(i => B.el(i).textContent), ['16–770', '0–170', '0–40']), ['limX', 'limY', 'limZ'].map(i => B.el(i).textContent));
ok('its own text about Y beside the syringe, in place of the one about Y above 150', B.el('limYNote').textContent === 'Left of X 300 keep Y at 8 or less unless Z is 100 or more (syringe guard).', B.el('limYNote').textContent);
ok('the press height goes to 40, and the Z for the Y move under the syringe is fixed at 100 (#636)', +B.el('stampForce').max === 40 && +B.el('stampLiftZ').value === 100 && B.el('stampLiftZ').disabled && !A.el('stampLiftZ').disabled, [B.el('stampForce').max, B.el('stampLiftZ').value]);
ok('the syringe guard: beam at Y 50, the side at X 300, the rails from Y 8 and above Z 100', same([B.ev('SYRINGE.beamY'), B.ev('SYRINGE.sideX'), B.ev('SYRINGE.railsY'), B.ev('SYRINGE.railsZ'), B.ev('railsOn()'), A.ev('railsOn()')], [50, 300, 8, 100, true, false]), B.ev('SYRINGE'));
{ const N = loadUI(FILE, undefined, 'B', 'new');
  ok('the same page with the syringe at its new place: the column rule, no rails', N.el('limYNote').textContent === 'Left of X 300 keep Y at 50 or less (syringe guard).' && N.ev('railsOn()') === false && !N.el('stampLiftZ').disabled, N.el('limYNote').textContent); }
B.fresh({ at: { X: 400, Y: 100, Z: 20 } });
await B.ev('sendCmd')('G28'); await B.idle();
ok('the page puts the head at X 16, Y 0, Z 0 after a G28', same({ ...B.ev('kpPos') }, { X: 16, Y: 0, Z: 0, B: 0 }), B.ev('kpPos'));
for (const [name, fn] of [['Homing', 'runHomingBlock'], ['Dispense', 'runSyringeBlock'], ['Purge', 'runSyringePurge']]) for (const at of [{}, { X: 100, Y: 100, Z: 20 }, { X: 700, Y: 150, Z: 40 }]) {
  B.fresh({ at });
  let err = null;
  B.ev('seqBegin')(); await B.ev(fn)(false).catch(e => { err = e.message; }); B.ev('seqEnd')(''); await B.idle();
  const y = B.moves().filter(c => /Y/.test(c));
  ok(`${name} from ${JSON.stringify(at)}: runs, nothing cut by the board, and Y goes to 0 only`, !err && !B.cut.length && B.gcode().length > 2 && y.every(c => /^G1 Y0 /.test(c)) && (name === 'Homing' || y.length > 0), [err, B.cut, B.gcode()]);
}
B.fresh({ at: { X: 400, Y: 100, Z: 20 } });
B.el('syrPos').value = '100'; B.ev('syrLower')(); await sleep(30); await waitFor(() => B.gcode().some(c => /B\d/.test(c)) && B.answered === B.wire.length); await sleep(20);
ok('Lower: X 385, Y 0, Z 0 before the syringe goes down, nothing cut', !B.cut.length && B.pos.X === 385 && B.pos.Y === 0 && B.pos.Z === 0 && B.pos.B === 100, [B.pos, B.gcode(), B.toast]);

console.log('\n3  Gripper-B: the locks');
ok('the controls are off, still there, with the reason as their title', LOCKED_IDS.every(i => B.el(i).disabled && B.el(i).title === GRIPPER_MSG && B.el(i).classList.contains('head-locked')), LOCKED_IDS.map(i => [i, B.el(i).disabled, B.el(i).title]));
const markup = readFileSync(FILE, 'utf8').replace(/\r\n/g, '\n');
ok('and each of them is in the page once', LOCKED_IDS.every(i => markup.split(`id="${i}"`).length === 2), LOCKED_IDS.filter(i => markup.split(`id="${i}"`).length !== 2));
const m280 = (markup.match(/on\w+="[^"]*M280 P0[^"]*"/g) || []);
ok('no button in the markup sends M280 P0 by itself', m280.length === 0, m280);
B.el('servo0Override').value = '90'; if (TOUCH) B.el('servoSheetOverride').value = '90';
const presses = [['setServo(0)', () => B.ev('setServo')(0, 90)], ['the angle field', () => B.ev('servo0OverrideSend')()]];
if (TOUCH) presses.push(['Grip OPEN', () => B.ev('gripOpen')()], ['Grip CLOSE', () => B.ev('gripClose')()], ['the long press', () => B.ev('openServoSheet')(0)],
  ['the sheet: Send', () => { B.ev('activeServoSheet = 0'); B.ev('servoSheetSendOverride')(); }], ['the sheet: a preset', () => { B.ev('activeServoSheet = 0'); B.ev('servoSheetPreset')(90); }], ['the sheet: Set', () => { B.ev('activeServoSheet = 0'); B.ev('servoSheetSet')(); }]);
for (const [name, press] of presses) {
  B.fresh(); press(); await sleep(5);
  ok(`${name}: nothing sent, and the toast says why`, !B.gcode().length && B.toast.some(t => t[1] === GRIPPER_MSG), [B.gcode(), B.toast]);
}
if (TOUCH) ok('the Grip buttons do not light up', !B.el('fabGripOpen').classList.contains('on') && !B.el('fabGripClose').classList.contains('on') && !B.el('fabGripOpen').classList.contains('active'), [[...B.el('fabGripOpen').classList._s], [...B.el('fabGripClose').classList._s]]);
B.fresh();
if (TOUCH) B.ev('setServo')(1, 30); else { B.el('servo1').value = 30; B.ev('setServo')(1); }
await B.idle();
ok('the lid servo still works', B.gcode().some(c => /M280 P1 S30/.test(c)), B.gcode());
B.fresh(); await B.ev('sendCmd')('M280 P0 S20'); await B.idle();
ok('the console stays free', same(B.gcode(), ['M280 P0 S20']), B.gcode());
B.fresh(); await B.ev('seqRunBlock')('stamp'); await sleep(5);
ok('Stamp, Run: nothing sent, and it says why', !B.gcode().length && B.toast.some(t => t[0] === 'error' && t[1].includes(STAMP_MSG)), [B.gcode(), B.toast]);
{ // the Enabled boxes themselves, set by a preset (the stub DOM does not know their selector)
  const boxes = { homing: { checked: true }, stamp: { checked: false } }, real = B.document.querySelector;
  B.document.querySelector = sel => { const m = /^\.seq-enable\[data-block="(\w+)"\]$/.exec(sel); return m ? boxes[m[1]] || null : real(sel); };
  const quiet = console.error; console.error = () => {};   // the stub has no block elements for the page's redraw
  B.ev('rmrLog').seqApply({ 'enable.homing': true, 'enable.stamp': true }); console.error = quiet;
  B.fresh(); await B.ev('seqRunAll')(); await sleep(5);
  ok('a preset that turns Stamp on: Run All sends nothing, and it says why', boxes.stamp.checked && !B.gcode().length && B.toast.some(t => t[0] === 'error' && t[1].includes(STAMP_MSG)), [boxes, B.gcode(), B.toast]);
  B.document.querySelector = real;
}
{ // the lift height that Gripper-B fixes (#636): a preset neither changes it nor takes it along
  const quiet = console.error; console.error = () => {}; const log = p => p.ev('rmrLog');
  log(B).seqApply({ stampLiftZ: '75', stampHold: '3' }); A.el('stampLiftZ').value = '80'; log(A).seqApply(log(B).seqSnapshot()); console.error = quiet;
  ok("Gripper-B's fixed lift height: a preset leaves it at 100, and one made here leaves the other head's alone", +B.el('stampLiftZ').value === 100 && +B.el('stampHold').value === 3 &&
     !('stampLiftZ' in log(B).seqSnapshot()) && +A.el('stampLiftZ').value === 80 && 'stampLiftZ' in log(A).seqSnapshot(), [B.el('stampLiftZ').value, A.el('stampLiftZ').value]);
}
enable(B, ['homing', 'stamp']);
B.fresh(); await B.ev('seqRunAll')(); await sleep(5);
ok('Run All with Stamp on: nothing sent, and it says why', !B.gcode().length && B.toast.some(t => t[0] === 'error' && t[1].includes(STAMP_MSG)), [B.gcode(), B.toast]);
enable(B, ['homing']);
B.fresh(); await B.ev('seqRunAll')(); await B.idle();
ok('Run All without it runs', insideHold(B.gcode()).includes('G28'), B.gcode());
enable(A, ['homing', 'stamp']); A.fresh(); A.answering = false; A.ev('seqRunAll')(); await sleep(5);
ok('with Gripper-A, Run All with Stamp on starts', A.gcode().length > 0 && !A.toast.some(t => t[1].includes(STAMP_MSG)), [A.gcode(), A.toast]);
A.ev('seqAbort = true; seqRunning = false');
for (const line of ['M280 P0 S90', 'M280P0S90', ' M280  S90 P0 ; close', 'M280 P00 S+90', 'N10 M280 P0 S170*33']) {
  B.fresh(); await program(B, 'G1 X100\n' + line);
  ok(`a program with "${line}": refused before its first line`, !B.gcode().length && B.toast.some(t => t[0] === 'error' && t[1].includes(GRIPPER_MSG)) && B.el('progStatus').textContent !== 'Running', [B.gcode(), B.toast]);
}
for (const line of ['M280 P0', 'M280 P1 S30', 'M280 P10 S30', '; M280 P0 S90', 'M2800 P0 S90']) {
  B.fresh(); await program(B, 'G1 X100\n' + line);
  ok(`a program with "${line}": runs`, B.gcode()[0] === 'G1 X100', [B.gcode(), B.toast]);
}
B.fresh(); await program(B, readFileSync(join(root, 'firmware', 'programs', 'DemoProgram.gcode'), 'utf8'));
ok('DemoProgram.gcode: refused before its first line', !B.gcode().length && B.toast.some(t => t[1].includes(GRIPPER_MSG)), B.gcode());

console.log('\n4  Gripper-B: a place outside the range');
const tried = async (cmd, setup = {}) => { B.fresh(setup); if (setup.before) { await B.ev('sendCmd')(setup.before); await B.idle(); B.wire.length = B.answered = 0; } await B.ev('sendCmd')(cmd); await sleep(4); return B.gcode(); };
for (const [cmd, why] of [['G1 Y175', 'Y 175'], ['G1 X10 F3000', 'X 10'], ['G0 X771', 'X 771'], ['G1 Z40.5', 'Z 40.5'], ['G1 Z-1', 'Z -1'], ['G1Y-1F3000', 'Y -1'], ['G1 X500 Y201', 'Y 201'], ['G91\nG1 X-5\nG90\nG1 Y175', 'Y 175']]) {
  const g = await tried(cmd, { at: { X: 400, Y: 5 } });   // Y 5: the way to the left is free (#636)
  ok(`${JSON.stringify(cmd)}: not sent, and it says why`, !g.length && B.toast.some(t => t[0] === 'error' && t[1].includes(why)), [g, B.toast]);
}
for (const cmd of ['G1 Y0', 'G1 Y170', 'G1 X770', 'G1 Z40', 'G1 Y-0.005', 'G1 C-5', 'G1 B0', 'G91\nG1 Y-50\nG90']) ok(`${JSON.stringify(cmd)}: sent`, same(await tried(cmd, { at: { X: 400, Y: 40 } }), [cmd]), B.gcode());
ok('X 16 with Y at the rear: sent', same(await tried('G1 X16', { at: { X: 400 } }), ['G1 X16']), B.gcode());
B.fresh({ at: { Y: -0.01 } }); await B.ev('sendCmd')('G1 X20'); await B.idle();
ok('G1 X20 while Y reads -0.01: sent, an axis that the line does not name does not count', same(B.gcode(), ['G1 X20']), [B.gcode(), B.toast]);
B.fresh(); await B.ev('sendCmd')('G91'); await B.ev('sendCmd')('G1 Y-10 F3000'); await B.ev('sendCmd')('G90'); await B.idle();
ok('a relative jog at the end of the travel: sent as before', B.gcode().length === 3 && !B.toast.length, [B.gcode(), B.toast]);
ok('not homed: sent', same(await tried('G1 Y175', { homed: false }), ['G1 Y175']), B.gcode());
ok('after G92 Y0: sent (the numbers are not those of the table)', same(await tried('G1 Y175', { before: 'G92 Y0' }), ['G1 Y175']), B.gcode());
ok('after G92 Y0, X still counts', !(await tried('G1 X5', { before: 'G92 Y0' })).length, B.gcode());
ok('after M206 Y5: sent', same(await tried('G1 Y175', { before: 'M206 Y5' }), ['G1 Y175']), B.gcode());
ok('after M211 S0: sent', same(await tried('G1 Y175', { before: 'M211 S0' }), ['G1 Y175']), B.gcode());
B.fresh(); B.ev('kpRel = null'); await B.ev('sendCmd')('G1 Y175'); await B.idle();
ok('G90 or G91 unknown (a bridge connect): sent', same(B.gcode(), ['G1 Y175']), B.gcode());
B.fresh(); await program(B, 'G90\nG1 X400\nG1 Y175\nG1 X500');
ok('a program stops at the line, and the lines after it are not sent', same(B.gcode(), ['G90', 'G1 X400']) && B.errs.some(e => /Program halted: range/.test(e)), [B.gcode(), B.errs]);
{ B.fresh({ at: { X: 400 } }); let err = null; B.ev('seqBegin')(); await B.ev('seqCmd')('G1 Y175 F3000').catch(e => { err = e.message; }); B.ev('seqEnd')('');
  ok('a sequence fails at the step', /range/.test(err || '') && !B.gcode().includes('G1 Y175 F3000'), [err, B.gcode()]); }

console.log('\n5  the board check');
const Msg = h => `This page is for Gripper-${h}, the board is built for other limits. Open the page that belongs to the firmware.`;
const banner = p => (p.el('boardBanner').hidden ? null : p.el('boardBanner').textContent);
for (const [head, p] of [['A', A], ['B', B]]) {
  const mine = RANGE[head], other = RANGE[head === 'A' ? 'B' : 'A'];
  const boot = async (r, shift = {}) => { p.board = mine; p.fresh(); p.board = r; p.shift = shift; p.rx('start'); await sleep(2); await p.idle(); };
  const connect = async (r, shift = {}) => {   // the Pi bridge: a page load beside a board that runs already
    p.board = mine; p.fresh(); p.board = r; p.shift = shift;
    p.ev('useWS = true; ws = { readyState: 1, send: s => globalThis.__wire.push(s) }'); p.ev('setConnected')(true);
    p.ev('handleWSMessage')(JSON.stringify({ _rmr: 'status', serial: 'open', port: '/dev/rmr-mega' })); await sleep(2); await p.idle();
  };
  await boot(mine);
  ok(`Gripper-${head}: after 'start' it asks M211 once, and a board that fits shows no banner`, p.gcode().filter(c => c === 'M211').length === 1 && banner(p) === null && !p.errs.length, [p.gcode(), banner(p), p.errs]);
  await connect(mine);
  ok(`Gripper-${head}: a bridge connect asks M211 once, no banner`, p.gcode().filter(c => c === 'M211').length === 1 && banner(p) === null, [p.gcode(), banner(p)]);
  await connect(other);
  ok(`Gripper-${head}: a bridge connect to a board for the other head: the banner`, banner(p) === Msg(head), banner(p));
  await connect({ ...mine, Z: [0, mine.Z[1] + 100] });
  ok(`Gripper-${head}: a bridge connect to a board where only the length of Z differs (#222): the banner`, banner(p) === Msg(head), banner(p));
  p.ev('setConnected')(false);
  ok(`Gripper-${head}: disconnected, the banner goes`, banner(p) === null);
  await boot(other);
  ok(`Gripper-${head}: after 'start', a board for the other head: the banner, and the log has both ranges`, banner(p) === Msg(head) && p.errs.some(e => e.includes('X ' + other.X.join(' to ')) && e.includes('X ' + mine.X.join(' to '))), [banner(p), p.errs]);
  p.ev('seqSetHomed')(true, 'test'); p.ev('seqSetCHome')('homed', 'test');
  p.ev('seqIsEnabled = id => id === "homing"');
  p.wire.length = p.answered = 0;
  const starts = { 'Run All': () => p.ev('seqRunAll')(), 'Homing block': () => p.ev('seqRunBlock')('homing'), 'Dispense block': () => p.ev('seqRunBlock')('syringe'), Program: () => program(p, 'G1 X100') };
  for (const [name, start] of Object.entries(starts)) {
    p.toast.length = 0; await start(); await sleep(3);
    ok(`   ${name}: does not start, and it says why`, !p.gcode().length && p.toast.some(t => t[0] === 'error' && t[1].includes('not started')), [p.gcode(), p.toast]);
  }
  p.el('servo0Override').value = '170';
  const others = { Lower: () => p.ev('syrLower')(), Purge: () => p.ev('syrPurgeNow')(), 'Initial purge': () => p.ev('syrPrimeNow')(), 'Start in the spin panel': () => p.ev('spinStart')(),
                   'the gripper angle field': () => p.ev('servo0OverrideSend')(), 'the gripper buttons': () => (TOUCH ? p.ev('gripOpen')() : p.ev('setServo')(0)) };
  for (const [name, start] of Object.entries(others)) {
    p.toast.length = 0; await start(); await sleep(3);
    ok(`   ${name}: nothing sent, and it says why`, !p.gcode().length && p.toast.some(t => t[1].includes(Msg(head)) || (head === 'B' && t[1] === GRIPPER_MSG)), [p.gcode(), p.toast]);
  }
  await p.ev('sendCmd')('G1 X100'); p.ev('stepSize = 1'); p.ev(TOUCH ? 'jogOnce' : 'jog')('X', 1); await p.idle(); await sleep(3);
  ok('   the console and the jog buttons stay', p.gcode()[0] === 'G1 X100' && p.gcode().some(c => /^G1 X1 /.test(c)), p.gcode());
  p.rx(report(mine));
  ok('   a report that fits takes the banner away', banner(p) === null);
  p.wire.length = p.answered = 0; await program(p, 'G1 X100');
  ok('   and a program runs again', same(p.gcode(), ['G1 X100']), p.gcode());

  await boot(mine, { Z: -5 });
  ok(`Gripper-${head}: both ends off by 5 right after a 'start': the banner`, banner(p) === Msg(head), banner(p));
  await boot(mine, { X: 2 });
  ok(`Gripper-${head}: X off by 2 at both ends right after a 'start' (another head offset): the banner`, banner(p) === Msg(head), banner(p));
  await connect(mine, { X: 2 });
  ok(`Gripper-${head}: the same on a bridge connect: only a warning in the log`, banner(p) === null && p.errs.some(e => /Board check: warning/.test(e)), [banner(p), p.errs]);
  p.ev('seqSetHomed')(true, 'test'); p.ev('kpRel = false'); p.wire.length = p.answered = 0;
  await p.ev('sendCmd')('G1 X' + (mine.X[1] + 1)); await p.idle();
  ok(`Gripper-${head}: and X then counts as shifted: a place that the shifted board may take is sent`, p.ev('kpShift').has('X') && !p.ev('kpShift').has('Y') && p.gcode().length === 1, [[...p.ev('kpShift')], p.gcode()]);
  await boot(mine);
  await p.ev('sendCmd')('G92 Y0'); await p.idle(); p.shift = { Y: -50 };
  p.errs.length = 0; await p.ev('sendCmd')('M211'); await p.idle();
  ok(`Gripper-${head}: a G92, then a typed M211: no banner, a warning`, banner(p) === null && p.errs.some(e => /Board check: warning/.test(e)), [banner(p), p.errs]);
  await p.ev('sendCmd')('G28'); await p.idle(); await p.ev('sendCmd')('M211'); await p.idle();
  ok(`Gripper-${head}: the same after a G28 (it does not prove the frame)`, banner(p) === null, banner(p));
  p.board = other; p.shift = { Y: -50 }; await p.ev('sendCmd')('M211'); await p.idle();
  ok(`Gripper-${head}: a board for the other head is found behind a G92 too`, banner(p) === Msg(head), banner(p));
  p.board = mine; await p.ev('sendCmd')('M211'); await p.idle();
  ok(`Gripper-${head}: spans that fit in a shifted frame do not take the banner away`, banner(p) === Msg(head), banner(p));

  p.board = mine; p.fresh(); p.m211 = false; p.wire.length = p.answered = 0; p.rx('start'); await sleep(2); await p.idle();
  ok(`Gripper-${head}: no report in the answer: the page keeps what it knew`, banner(p) === null, banner(p));
  await boot(mine);
  for (const bad of ['Min:', 'Min:  X0.00 Y0.00 Z0.00', report(other) + ' x', 'echo:' + report(other).trim(), 'n ' + report(other).trim(), 'Min:  X0.00 Y0.00   Max:  X1.00 Y1.00', report(other).replace('Z0.00', 'Znan')]) p.rx(bad);
  ok(`Gripper-${head}: lines that are no report leave the page alone`, banner(p) === null, banner(p));
  p.answering = false; await p.ev('sendCmd')('M118 ' + report(other).trim()); p.rx(report(other)); p.rx('ok'); p.answered = p.wire.length; p.answering = true;
  ok(`Gripper-${head}: an M118 that prints such a line does not set the banner`, banner(p) === null, banner(p));
  p.board = mine; await p.ev('sendCmd')('M211'); await p.idle();
  ok(`Gripper-${head}: older firmware without the U axis is read too`, (p.rx(report(other).replace(/ U[\d.]+/g, '')), banner(p) === Msg(head)), banner(p));
  p.rx(report(mine));

  p.fresh(); p.el('progTextarea').value = 'G1 X100\nG1 X110\nG1 X120'; p.answering = false; p.ev('progRun')(); await sleep(3);
  p.rx(report(other));
  p.answering = true; await waitFor(() => !p.ev('progRunning')); await p.idle();
  ok(`Gripper-${head}: a program that runs already goes on to its end under the banner`, banner(p) === Msg(head) && same(p.moves(), ['G1 X100', 'G1 X110', 'G1 X120']), [banner(p), p.gcode()]);
  p.rx(report(mine));
  p.fresh(); p.answering = false; p.el('progTextarea').value = 'G1 X100\nG1 X110'; p.ev('progRun')(); await sleep(2); p.ev('progPause')(); p.rx(report(other));
  p.answering = true; await p.idle(); p.ev('progRun')(); await waitFor(() => !p.ev('progRunning')); await p.idle();
  ok(`Gripper-${head}: and a paused one can be resumed`, same(p.moves(), ['G1 X100', 'G1 X110']), p.gcode());
  p.rx(report(mine));
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
