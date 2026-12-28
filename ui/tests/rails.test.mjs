// Issue #636: Gripper-B on its own collar with the syringe at today's place. At the chuck the Z column stands under the
// rails that carry the syringe, and a lift there would drive it into them.
//
//   node ui/tests/rails.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  The page's mirror: the way to the chuck and back is sent, a lift or a short cut is not.
// 2  After a Stop at the chuck, whatever raises the head goes up to Z 100, back with Y, and only then up.
// 3  A G28: asked before every one, from a button, the console, a program and a sequence, also while the page says homed
//    (it cannot see a power loss without pin 43, or a push by hand). No sends nothing, faults the run and halts the
//    program. Not asked again in a run that has homed after a yes, until its place is lost; never asked for Gripper-A, or
//    with the syringe at its new place.
// 4  The firmware's refusals (rails, Z not homed, a G28 under the rails) fault the run and halt the program before the 'ok'.
//
// The machine here has two positions: what the board believes, and where the head really is. A reset forgets only the
// first. A lift or a move to the front that takes the real head under the rails counts as a crash, whoever let it through.
// syringe-guard.test.mjs runs the hand-written cases through the page's rule; the C++ has them from
// tools/syringe_guard_host_test.py.
//
// Given several pages, it runs itself once per page, each in its own process.
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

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
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const waitFor = async (pred, ms = 8000) => { const t0 = Date.now(); while (!pred() && Date.now() - t0 < ms) await sleep(3); return pred(); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const AXES = ['X', 'Y', 'Z', 'B'], f2 = v => v.toFixed(2);
const L = {
  rails: 'echo:Move refused: syringe guard, rails (left of X 300 and in front of Y 8 Z must be 100 or more; way out: Z to 100, Y back to 8, then up)',
  noZ: 'echo:Move refused: syringe guard, Z not homed (look first; until then only Y back and B up)',
  not: 'echo:Move refused: syringe guard, X, Y or B not homed (G28; until then no X-, Y+ or B+)',
  home: 'echo:Home refused: head under the syringe rails (way out: Z to 100, then Y back to 8 or less, then G28)',
  homeNoZ: 'echo:Home refused: head under the syringe rails, Z unknown (motor power off, push Y back by hand to 8 or less, then reset the board)',
};

// One page on a fake Marlin that has the rails rule where `rails` is set. Z reaches 138, as after the first day.
function open(head, place) {
  const ui = loadUI(FILE, undefined, head, place), { ev } = ui, rails = head === 'B' && place === 'today';
  const p = Object.assign(ui, { rails, answering: true, answered: 0, asked: [], answer: true, crash: [], refused: [] });
  ev('HEADS.B.limits.Z[1] = 138');
  const lim = ev('KEEPOUT').limits;
  ev('globalThis.WebSocket = { OPEN: 1 }');
  ev('globalThis.confirm = 0'); p.ctx.confirm = q => { p.asked.push(q); return typeof p.answer === 'function' ? p.answer() : p.answer; };
  p.wire = ev('globalThis.__wire = []'); p.toast = ev('globalThis.__toast = []'); p.errs = ev('globalThis.__errs = []');
  ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
  ev('{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }');
  ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
  p.rx = line => ev('processLine')(line);
  p.gcode = () => p.wire.filter(c => c[0] !== '{');
  // The real head on a straight way from a to b: does it get under the rails with the column up? Sampled, no code shared.
  const travel = (a, b, why) => {
    for (let i = 0; i <= 500; i++) {
      const [x, y, z] = ['X', 'Y', 'Z'].map(k => a[k] + (b[k] - a[k]) * i / 500);
      if (rails && x < 299.9 && y > 8.1 && z < 99.9) { p.crash.push([why, a, b]); return; }
    }
  };
  p.run = cmd => {
    let m;
    if (/^G90/.test(cmd)) p.rel = false;
    else if (/^G91/.test(cmd)) p.rel = true;
    else if (/^G[01] /.test(cmd)) {
      const to = { ...p.pos };
      for (const w of cmd.matchAll(/([XYZBC])(-?[\d.]+)/g)) {
        to[w[1]] = (p.rel ? p.pos[w[1]] : 0) + +w[2];
        if (p.homed[w[1]] && lim[w[1]]) to[w[1]] = Math.min(lim[w[1]][1], Math.max(lim[w[1]][0], to[w[1]]));
      }
      const d = k => to[k] - p.pos[k], back = d('X') >= 0 && d('Y') <= 0;
      const all = p.homed.X && p.homed.Y && p.homed.B;
      let no = null;
      if (rails && !p.homed.Z && (d('X') || d('Z') || d('Y') > 0 || d('B') > 0)) no = L.noZ;
      else if (!(back && d('B') <= 0) && !all) no = L.not;
      else if (rails && all && !(back && d('Z') >= 0)) for (let i = 0; i <= 500 && !no; i++) {
        const [x, y, z] = ['X', 'Y', 'Z'].map(k => p.pos[k] + d(k) * i / 500);
        if (x < 300 && y > 8 && z < 100) no = L.rails;
      }
      if (no) { p.refused.push(cmd); p.rx(no); return; }
      const real = { ...p.real }; AXES.forEach(k => { real[k] += d(k); });
      travel(p.real, real, cmd); p.real = real; p.pos = to;
    }
    else if (/^G28(?!\d)/.test(cmd)) {
      if (rails && p.homed.X && p.homed.Y && p.pos.X < 300 && p.pos.Y > 8) { p.refused.push(cmd); p.rx(p.homed.Z ? L.home : L.homeNoZ); return; }
      for (const a of ['Z', 'Y', 'B', 'X']) {
        if (/[XYZB]/.test(cmd.slice(3)) && !cmd.slice(3).includes(a)) continue;
        const to = { ...p.real, [a]: lim[a][0] };
        travel(p.real, to, cmd); p.real = to; p.pos = { ...p.pos, [a]: lim[a][0] }; p.homed[a] = true;
      }
    }
    else if (cmd === 'M114') p.rx(`X:${f2(p.pos.X)} Y:${f2(p.pos.Y)} Z:${f2(p.pos.Z)} A:0.00 B:${f2(p.pos.B)} C:${f2(p.pos.C)} Count X:0 Y:0 Z:0 A:0 B:0 C:0`);
    else if (/^M752/.test(cmd)) ['echo:SPIN STATE:HOMING', 'echo:SPIN OK: INDEX_COMPLETE'].forEach(p.rx);
    else if ((m = /^M118 (.*)/.exec(cmd))) p.rx(m[1]);
  };
  p.reply = () => { while (p.answered < p.wire.length) { const c = p.wire[p.answered++]; if (c[0] !== '{') c.split('\n').forEach(l => { p.run(l.replace(/^N\d+ */, '')); p.rx('ok'); }); } };
  p.idle = async () => { await sleep(3); await waitFor(() => p.answered === p.wire.length); await sleep(3); };
  // The board has homed and knows the head at `at`; lost = it was reset there, so only the machine knows.
  p.fresh = ({ at = {}, lost = false, answer = true } = {}) => {
    ev('isConnected = true; useWS = false; ws = null; wsOwnPending = []'); ev('okLedgerReset')();
    ev('writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
    ev('seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null'); if (ev('progRunning')) ev('progStop')();
    p.real = { X: lim.X[0], Y: 0, Z: 0, B: 0, ...at };
    p.pos = lost ? { X: lim.X[0], Y: 0, Z: 0, B: 0, C: 0 } : { ...p.real, C: 10 };
    p.homed = Object.fromEntries(AXES.map(a => [a, !lost]));
    Object.assign(p, { rel: false, answering: true, answered: 0, answer }); p.wire.length = 0;
    p.rx('start');
    ev('seqSetHomed')(!lost, 'test'); ev('seqSetCHome')(lost ? 'no' : 'homed', 'test'); ev('lidLastDeg = 30');
    if (!lost) p.run('M114');
    [p.wire, p.asked, p.crash, p.refused, p.toast, p.errs].forEach(l => { l.length = 0; }); p.answered = 0;
  };
  (async () => { for (;;) { if (p.answering) p.reply(); await sleep(1); } })();
  return p;
}
const error = (p, re) => p.toast.some(([k, t]) => k === 'error' && re.test(t));
const program = async (p, text) => { p.el('progTextarea').value = text; p.ev('progRun')(); await waitFor(() => !p.ev('progRunning')); await p.idle(); };
const block = async (p, fn) => { let err = null; p.ev('seqBegin')(); await p.ev(fn)(false).catch(e => { err = e.message; }); p.ev('seqEnd')(''); await p.idle(); return err; };

console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
const B = open('B', 'today'), N = open('B', 'new'), A = open('A', 'today');
const CHUCK = { X: 117, Y: 31, Z: 138 }, BEHIND = { X: 117, Y: 0, Z: 138 };

console.log('\n1  the way to the chuck and back');
const IN = ['G90', 'G1 X117 F24000', 'G1 Z100 F3000', 'G1 Y31 F3000', 'G1 Z138 F300'], OUT = ['G1 Z100 F3000', 'G1 Y0 F3000', 'G1 Z0 F3000'];
B.fresh(); await program(B, [...IN, ...OUT].join('\n'));
ok('in and out in this order: every line is sent, nothing refused, no crash', same(B.gcode(), [...IN, ...OUT]) && !B.refused.length && !B.crash.length && B.pos.Z === 0, [B.gcode(), B.refused, B.crash, B.toast]);
for (const [cmd, at] of [['G1 Z0', CHUCK], ['G1 Z99', CHUCK], ['G1 Z75', CHUCK], ['G1 Y0 Z0', CHUCK], ['G1 Y31', { X: 117 }], ['G1 Y9', { X: 117, Z: 99 }], ['G1 X117', { X: 400, Y: 100 }], ['G1 Z100\nG1 Z0', CHUCK]]) {
  B.fresh({ at }); await B.ev('sendCmd')(cmd); await B.idle();
  ok(`${JSON.stringify(cmd)} from ${JSON.stringify(at)}: not sent, and the toast has the way out`, !B.gcode().length && error(B, /^Move not sent: the Z column would hit the rails.*move Z to 100, Y back to 8, and only then up/), [B.gcode(), B.toast]);
}
for (const [cmd, at] of [['G1 Y8', { X: 117 }], ['G1 X300', { X: 400, Y: 100 }], ['G1 X400', CHUCK], ['G1 X110', CHUCK], ['G1 Z0', BEHIND], ['G1 Z0', { X: 607, Y: 143, Z: 40 }]]) {
  B.fresh({ at }); await B.ev('sendCmd')(cmd); await B.idle();
  ok(`${cmd} from ${JSON.stringify(at)}: sent, no crash`, same(B.gcode(), [cmd]) && !B.refused.length && !B.crash.length, [B.gcode(), B.refused, B.crash, B.toast]);
}
B.fresh({ at: CHUCK }); B.ev('stepSize = 10');
B.ev(TOUCH ? 'jogOnce' : 'jog')('Z', -1); await B.idle();
ok('the jog button up at the chuck by one step stays below the rails: sent', B.pos.Z === 128 && !B.crash.length, [B.gcode(), B.pos]);
B.fresh({ at: { ...CHUCK, Z: 105 } }); B.ev(TOUCH ? 'jogOnce' : 'jog')('Z', -1); await B.idle();
ok('the same from Z 105: not sent', B.pos.Z === 105 && error(B, /rails/), [B.gcode(), B.pos]);
for (const [name, p] of [["with the syringe at its new place", N], ['with Gripper-A', A]]) {
  p.fresh({ at: { X: 117, Y: 20, Z: 100 } }); await p.ev('sendCmd')('G1 Z0'); await p.idle();
  ok(`${name} the same lift is sent`, same(p.gcode(), ['G1 Z0']), [p.gcode(), p.toast]);
}

console.log('\n2  after a Stop at the chuck');
const WAY = ['M114', 'G90', 'M114', 'G1 Z100.000 F3000', 'M400', 'G1 Y0 F24000', 'M400', 'G1 Z0 F3000', 'M400'];
for (const [name, fn] of [['Dispense', 'runSyringeBlock'], ['Purge', 'runSyringePurge']]) for (const z of [138, 100, 99.99]) {
  B.fresh({ at: { ...CHUCK, Z: z } }); B.el('stampLiftZ').value = '75';   // an old preset put its 75 back: it does not count here
  await B.ev('sendCmd')('M410'); await B.idle(); B.wire.length = B.answered = 0;
  const err = await block(B, fn), way = z > 100 ? WAY : WAY.filter((c, i) => i !== 3 && i !== 4);
  ok(`${name} from Z ${z}: up to 100, Y to the rear, then up; no refusal, no crash`, !err && same(B.gcode().slice(0, way.length), way) && !B.refused.length && !B.crash.length, [err, B.gcode(), B.refused, B.crash]);
}
B.fresh({ at: CHUCK }); await B.ev('sendCmd')('M410'); B.el('syrPos').value = '0'; B.ev('syrLower')(); await waitFor(() => !B.ev('seqRunning')); await B.idle();
ok('Lower with 0 as the syringe height is a way out by one button: the head ends at X 385, Y 0, Z 0', B.pos.X === 385 && B.pos.Y === 0 && B.pos.Z === 0 && B.pos.B === 0 && !B.crash.length, [B.pos, B.gcode(), B.crash]);

console.log('\n3  the question before a G28');
const HAND = 'motor power off, push Y back by hand to 8 or less, reset the board, then home', JOG = 'if the motor power stayed on and nobody pushed the head since the last home, move Z to 100, Y back to 8, then home. If not: ';
const asks = (q, way) => /^Is the head behind the chuck \(Y 8 or less\)\?\nTo the right of X 300 is good too\./.test(q) && q.endsWith('Then: ' + way + '.');
const consoleSend = (p, cmd) => { p.el('cmdInput').value = cmd; p.ev('sendManual')(); };
const page = (await import('fs')).readFileSync(FILE, 'utf8');
const buttons = [...new Set([...page.matchAll(/onclick="(sendCmd\('G28[^"]*'\))"/g)].map(m => m[1]))];
ok('the page has buttons that home', buttons.length >= 4, buttons);
const senders = Object.fromEntries([
  ...buttons.map(b => ['the button ' + b, p => p.ev(b)]),
  ...['G28', 'G28 Z', 'G28 Y B', 'G28 O', 'G028', 'G 28 Z', 'N7 G28', 'G90\nG28'].map(c => ['the console: ' + JSON.stringify(c), p => (c.includes('\n') ? p.ev('sendCmd')(c) : consoleSend(p, c))]),
]);
for (const [name, send] of Object.entries(senders)) {
  B.fresh({ at: CHUCK, lost: true, answer: false }); send(B); await B.idle();
  const no = B.asked.length === 1 && asks(B.asked[0], HAND) && !B.gcode().length && B.toast.some(([k, t]) => k === 'warn' && t === 'G28 not sent. Way out: ' + HAND) && !B.crash.length && same([B.real.X, B.real.Y, B.real.Z], [117, 31, 138]);
  const got = [B.asked, B.gcode(), B.toast, B.crash];
  B.fresh({ at: BEHIND, lost: true, answer: true }); send(B); await B.idle();
  ok(`${name}: asked once; no: nothing is sent and the head stays; yes: it homes`, no && B.asked.length === 1 && B.gcode().some(c => /G *0*28/.test(c)) && !B.crash.length, [got, B.asked, B.gcode(), B.crash]);
  // The motor power was off, and pin 43 is not wired: board and page count on as homed at Y 0, and the head stands at the chuck.
  B.fresh({ at: CHUCK, answer: false }); B.pos = { ...B.pos, X: 16, Y: 0, Z: 0 }; send(B); await B.idle();
  ok(`${name}: asked too while the page says homed; no: nothing is sent`, B.ev('seqHomed') === true && B.asked.length === 1 && asks(B.asked[0], JOG + HAND) && !B.gcode().length &&
    B.toast.some(([k, t]) => k === 'warn' && t === 'G28 not sent. Way out: ' + JOG + HAND) && !B.crash.length, [B.asked, B.gcode(), B.toast]);
}
B.fresh({ at: CHUCK, lost: true }); await B.ev('sendCmd')('G28'); await B.idle();
ok('the test sees the crash when the answer is a wrong yes', B.crash.length > 0, B.crash);
for (const cmd of ['G280', 'M28', 'M118 G28', '; G28', 'g28', 'G1 Y-5', 'M756']) {
  B.fresh({ at: BEHIND, lost: true, answer: false }); await B.ev('sendCmd')(cmd); await B.idle();
  ok(`${cmd}: no question`, !B.asked.length && B.gcode()[0] === cmd, [B.asked, B.gcode()]);
}
B.fresh({ at: CHUCK, lost: true, answer: false }); await program(B, 'M400\nG28\nG1 X100');
ok('a program: No halts it, and neither the G28 nor a later line goes out', B.asked.length === 1 && same(B.gcode(), ['M400']) && B.errs.some(e => /Program halted: homing: not sent/.test(e)), [B.asked, B.gcode(), B.errs]);
B.fresh({ at: BEHIND, lost: true }); await program(B, 'M400\nG28\nG1 X100\nG28');
ok('a program: Yes lets it run, and its second G28 has a known position: not asked again', B.asked.length === 1 && B.gcode().filter(c => c === 'G28').length === 2 && B.gcode().includes('G1 X100') && !B.crash.length, [B.asked, B.gcode(), B.crash]);
B.el('homeAll').checked = true;
B.fresh({ at: CHUCK, lost: true, answer: false });
{ const err = await block(B, 'runHomingBlock');
  ok('a sequence: No fails the Homing block, nothing that moves is sent, and the layer gets no flag', B.asked.length === 1 && /homing: not sent/.test(err || '') && !B.gcode().some(c => /^G|M752/.test(c)) && B.ev('seqNothingRan') === true, [err, B.asked, B.gcode()]); }
B.fresh({ at: BEHIND, lost: true });
{ const err = await block(B, 'runHomingBlock');
  ok('a sequence: Yes homes', B.asked.length === 1 && !err && B.gcode().includes('G28') && B.ev('seqHomed') === true && !B.crash.length, [err, B.asked, B.gcode()]); }
B.fresh({ at: BEHIND, lost: true, answer: () => { const t0 = Date.now(); while (Date.now() - t0 < 150); return true; } });
{ let err = null; B.ev('seqBegin')(); await B.ev('seqCmd')('G28', true, 100).catch(e => { err = e.message; }); B.ev('seqEnd')('');
  ok('a person who takes longer to answer than the G28 may take: the time counts from the answer', !err && B.gcode()[0] === 'G28', [err, B.gcode()]); }
// In a run that has homed after a yes a G28 is not asked again. Whatever loses the place ends that.
const bridge = m => () => { B.ev('useWS = true'); B.ev('handleWSMessage')(JSON.stringify(m)); B.ev('useWS = false'); };
const released = 'echo:RMR_HOMEBITS: homed=XYZ-B-- trusted=--Z-B-- idle=XY-----';
for (const [why, lose] of [['a reset', 'start'], ['a reset in the middle of a line', 'X:117.00 Y:3start'], ['a power loss', 'echo:MOTOR POWER LOST \u2014 motion halted; re-home (G28) required'],
  ['a kill', 'Error:Printer halted. kill() called!'], ['a crash stop', 'echo:Z CRASH STOP -- motion halted; re-home (G28) required'], ['the E-stop message of the bridge', bridge({ _rmr: 'estop', pressed: true })],
  ['a new port on the bridge', bridge({ _rmr: 'status', serial: 'open' })], ['an M84', () => B.ev('sendCmd')('M84')], ['an M84 X Y whose report says homed', async () => { await B.ev('sendCmd')('M84 X Y'); await B.idle(); B.rx(released); }]]) {
  B.fresh({ at: BEHIND }); await program(B, 'G28'); const first = B.asked.length, again = B.ev("homeAsk('G28', true)"), quiet = B.asked.length;
  if (typeof lose === 'string') B.rx(lose); else await lose();
  await B.idle(); B.answer = false; const sent = B.ev("homeAsk('G28', true)");
  ok(`homed after a yes: not asked again; after ${why}: asked`, first === 1 && again === true && quiet === 1 && sent === false && B.asked.length === 2, [first, again, quiet, sent, B.asked.length]);
}
B.fresh({ at: BEHIND }); await program(B, 'G28'); B.asked.length = 0; await program(B, 'G28');
ok('the next program is asked again', B.asked.length === 1, B.asked);
for (const [name, p] of [['with the syringe at its new place', N], ['with Gripper-A', A]]) {
  p.fresh({ lost: true, answer: false }); await p.ev('sendCmd')('G28'); await p.idle();
  ok(`${name}: no question`, !p.asked.length && p.gcode()[0] === 'G28', [p.asked, p.gcode()]);
}

console.log("\n4  the firmware's refusals");
B.fresh({ lost: true }); B.ev(TOUCH ? 'jogOnce' : 'jog')('X', 1); await B.idle();
ok('a jog right after a reset: refused by the firmware, and the toast says to home first and what may move', B.refused.length === 1 && error(B, /^Move refused: home first \(G28\).*Until Z is homed, only Y back and syringe up are allowed/), [B.refused, B.toast]);
B.fresh({ lost: true }); B.ev(TOUCH ? 'jogOnce' : 'jog')('Y', -1); await B.idle();
ok('Y back right after a reset passes', !B.refused.length && !B.toast.length, [B.refused, B.toast]);
B.fresh({ at: CHUCK }); B.ev('lidLastDeg = 115'); await B.ev('sendCmd')('G28'); await B.idle();
ok('G28 at the chuck with a known position and a wrong yes: the firmware refuses it, with the way out in an error toast', B.asked.length === 1 && same(B.refused, ['G28']) && error(B, /^G28 refused: head under the syringe rails \(way out: Z to 100, then Y back to 8/) && !B.crash.length, [B.asked, B.refused, B.toast, B.crash]);
ok('...and the page still counts the machine as homed, with the lid where it was', B.ev('seqHomed') === true && B.ev('lidLastDeg') === 115, [B.ev('seqHomed'), B.ev('lidLastDeg')]);
await B.ev('sendCmd')('M114'); for (const c of OUT) { await B.ev('sendCmd')(c); await B.idle(); } await B.ev('sendCmd')('G28'); await B.idle();
ok('...and after the way out the same G28 homes', B.homed.X && B.pos.X === 16 && !B.crash.length && B.refused.length === 1, [B.pos, B.refused, B.crash]);
B.fresh({ at: CHUCK }); await program(B, 'M400\nG28\nG1 X100');
ok('in a program: it halts before the next line', same(B.gcode(), ['M400', 'G28']) && B.errs.some(e => /Program halted: the firmware refused G28: head under/.test(e)), [B.gcode(), B.errs]);
B.fresh({ at: CHUCK });
{ const err = await block(B, 'runHomingBlock');
  ok('in a sequence: the Homing block fails, and no index search follows', /refused G28: head under the syringe rails/.test(err || '') && !B.gcode().some(c => /^M752/.test(c)), [err, B.gcode()]); }
B.fresh({ at: CHUCK }); B.homed.Z = false; B.ev('seqSetHomed')(false, 'test'); await B.ev('sendCmd')('G28'); await B.idle();
ok('with Z unknown after a crash stop: asked, then refused with its own way out, and the flag stays off', B.asked.length === 1 && error(B, /^G28 refused: head under the syringe rails, Z unknown \(motor power off, push Y back by hand/) && B.ev('seqHomed') === false && !B.crash.length, [B.asked, B.toast]);
for (const [name, line, re] of [['rails', L.rails, /the Z column would hit the rails/], ['Z not homed', L.noZ, /Until Z is homed/]]) {
  B.fresh(); B.answering = false; let err = null, done = false;
  B.ev('seqBegin')(); B.ev('seqCmd')('G1 X100 F3000').then(() => { done = true; }, e => { err = e.message; }); await sleep(5);
  B.rx(line); await sleep(5);
  ok(`${name}: a sequencer step fails before its 'ok', with the reason`, !done && re.test(err || ''), [done, err]); B.ev('seqEnd')('');
  B.fresh(); B.answering = false; B.ev('progLines = ["G1 X100", "G1 X120"]; progIndex = 1; progRunning = true'); B.rx(line);
  ok(`${name}: the Program Runner halts`, B.ev('progRunning') === false && B.errs.some(e => /Program halted: /.test(e) && re.test(e)), B.errs);
}
B.fresh(); B.answering = false; B.ev('seqBegin')(); B.ev('seqCmd')('G4 P1').catch(() => {}); await sleep(5);
B.ev('useWS = true; ws = { readyState: 1, send() {} }'); B.ev('okLedgerReset')(); B.ev('okLedgerEcho')('G28', 'button'); B.rx(L.home); await sleep(5);
ok("another client's refused G28 only warns, and the homed flag stays", B.ev('seqFaultReason') === null && B.toast.length === 1 && B.toast[0][0] === 'warn' && B.ev('seqHomed') === true, [B.ev('seqFaultReason'), B.toast]);
B.ev('seqEnd')('');

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
