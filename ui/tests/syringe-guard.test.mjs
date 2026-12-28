// Issue #568: the syringe guard (syringe_guard.cpp; claude.md gotcha 34) and what both pages do with it.
//
//   node ui/tests/syringe-guard.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  Each page's SYRINGE setting equals the block in Configuration_adv.h, and its rails rule is on in the same builds.
// 2  syringeGate() gives the hand-written answer for every case of syringe-guard-vectors.json, at both syringe
//    places and for both heads. tools/syringe_guard_host_test.py runs the same cases through the firmware's syringe_guard_core.h.
// 3  A move the guard would refuse is not sent, where the page knows the position; else the firmware decides.
// 4  The firmware's refusals (a move, and the X home of a G28) fail the sender's step or program before the 'ok',
//    only warn on another client's page, and say what to do, also for a jog before the first G28.
// 5  No button homes X or Y with the head left low: the home buttons send a bare G28 (#593). Lower, dispense and purge clear the head first; Stamp needs the lid open.
// 6  Every built-in sequence runs on a fake Marlin that has the guard, at both places and from bad starting
//    points (a stamp stopped at the pick or at the press), without a refusal.
//
// Sections 3 to 6 run Gripper-A's page. rails.test.mjs is the same for Gripper-B with the syringe at today's place (#636).
//
// Given several pages, it runs itself once per page, each in its own process.
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { loadUI } from './harness.mjs';
import { headBuild, selectedHead } from './firmware-heads.mjs';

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
const FILE = FILES[0];
const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const { ev, el } = loadUI(FILE);
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const waitFor = async (pred, ms = 8000) => { const t0 = Date.now(); while (!pred() && Date.now() - t0 < ms) await sleep(3); return pred(); };
const TOUCH = /Touch/.test(FILE);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const html = readFileSync(FILE, 'utf8');
const vectors = JSON.parse(readFileSync(join(here, 'syringe-guard-vectors.json'), 'utf8'));

console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
ev('globalThis.WebSocket = { OPEN: 1 }');
ev('confirm = () => true');
const toast = ev('globalThis.__toast = []'), wire = ev('globalThis.__wire = []'), msgs = ev('globalThis.__msgs = []');
ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
ev(`{ const li = logInfo, le = logErr;
      logInfo = m => { globalThis.__msgs.push({ m: String(m) }); return li(m); };
      logErr  = m => { globalThis.__msgs.push({ m: String(m), err: true }); return le(m); }; }`);
ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
const rx = line => ev('processLine')(line);
const errToast = re => toast.some(t => t[0] === 'error' && re.test(t[1]));

// == 1 ==
console.log('\n1  the page mirrors Configuration_adv.h');
const adv = readFileSync(join(root, 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'Configuration_adv.h'), 'utf8').replace(/\r\n/g, '\n');
// The head's block (#542) gives the offsets once per head: keep only the lines of the head that RMR_HEAD selects.
const fwHead = /^#define RMR_HEAD[ \t]+(\w+)/m.exec(adv)[1];
const cfg = adv.replace(/^#if RMR_HEAD == RMR_HEAD_GRIPPER_B\n([\s\S]*?)^#elif RMR_HEAD == RMR_HEAD_GRIPPER_A\n([\s\S]*?)^#else\n[\s\S]*?^#endif\n/m,
  (all, b, a) => ({ RMR_HEAD_GRIPPER_A: a, RMR_HEAD_GRIPPER_B: b })[fwHead]);
const src = f => readFileSync(join(root, 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', f), 'utf8').replace(/\r\n/g, '\n');
const raw = n => { const m = new RegExp('^[ \\t]*#define[ \\t]+' + n + '[ \\t]+([^\\n]*?)[ \\t]*(?://.*)?$', 'm').exec(cfg); return m ? m[1] : null; };
const val = n => { const t = raw(n); return t === null ? null : t.replace(/[()]/g, ' ').split('+').reduce((s, w) => s + (/^\s*-?[\d.]+\s*$/.test(w) ? +w : val(w.trim())), 0); };
const SYR = loadUI(FILE, undefined, null).ev('SYRINGE');   // the page as it ships; the rest of this test runs it for Gripper-A
const fwPlace = { RMR_SYRINGE_PLACE_TODAY: 'today', RMR_SYRINGE_PLACE_NEW: 'new' }[raw('RMR_SYRINGE_PLACE')];
ok('enabled = RMR_SYRINGE_GUARD, and the firmware ships with it on', SYR.enabled === true && /^#define RMR_SYRINGE_GUARD$/m.test(cfg), SYR.enabled);
ok('place = RMR_SYRINGE_PLACE', !!fwPlace && SYR.place === fwPlace, [SYR.place, raw('RMR_SYRINGE_PLACE')]);
ok('the four limits', same([SYR.beamY, SYR.columnY, SYR.sideX, SYR.bUp], ['BEAM_Y', 'COLUMN_Y', 'SIDE_X', 'B_UP'].map(n => val('RMR_SYRINGE_' + n))) && SYR.beamY === 50 + headBuild(adv, selectedHead(adv)).yOffset,
   [SYR, ['BEAM_Y', 'COLUMN_Y', 'SIDE_X', 'B_UP'].map(n => val('RMR_SYRINGE_' + n))]);
ok('where the rails begin (#636), written as numbers that the firmware can print', same([SYR.railsY, SYR.railsZ], [val('RMR_RAILS_Y'), val('RMR_RAILS_Z')]) && [raw('RMR_RAILS_Y'), raw('RMR_RAILS_Z')].every(n => /^\d+$/.test(n)), [SYR, val('RMR_RAILS_Y'), val('RMR_RAILS_Z')]);
ok('the rails rule: in the firmware behind Gripper-B and today\'s place, in the page the same',
   /#if RMR_SYRINGE_PLACE == RMR_SYRINGE_PLACE_NEW\n[^#]*#define RMR_SYRINGE_COLUMN[^\n]*\n[^#]*#elif RMR_HEAD == RMR_HEAD_GRIPPER_B\n[^#]*#define RMR_SYRINGE_RAILS\b/.test(cfg)
   && same([['A', 'today'], ['A', 'new'], ['B', 'today'], ['B', 'new']].map(([h, p]) => loadUI(FILE, undefined, h, p).ev('railsOn()')), [false, false, true, false]), cfg.match(/#if RMR_SYRINGE_PLACE ==[\s\S]{0,900}/)?.[0]);
ok('the same tolerance as syringe_guard_core.h', new RegExp('constexpr float Tol = ' + ev('SYRINGE_TOL') + 'f;').test(src('feature/syringe_guard_core.h')), ev('SYRINGE_TOL'));
// Nothing here compiles the two hooks (pio run does), so hold their place and order in the source.
const inOrder = (text, ...parts) => { let at = -1; return parts.every(p => { at = text.indexOf(p, at + 1); return at >= 0; }); };
ok('G0_G1.cpp: waits for a free block, then the locks, then the guard before the keep-out gate, then queues; no idle() after the test',
   inOrder(src('gcode/motion/G0_G1.cpp'), 'while (planner.is_full()) idle();', 'motor_power::needs_rehome()', 'z_crash::locked()', 'get_destination_from_command();', 'if (syringe_guard::refusesMove(destination)) {', 'return;', 'keepout::refuses(destination)', 'prepare_line_to_destination();')
   && !/idle\(|safe_delay\(|synchronize\(/.test(src('gcode/motion/G0_G1.cpp').split('syringe_guard::refusesMove(destination)')[1].split('prepare_line_to_destination();')[0]));
ok('G28.cpp: Y and B home, then the X check, then the gripper, then X, then the lock (tools/g28_rules_host_test.py has the rules)',
   inOrder(src('gcode/calibrate/G28.cpp'), 'homeaxis(J_AXIS)', 'if (doX && !xyHomeRefused && !stopped()) xHomeRefused = syringe_guard::refusesXHome()', 'if (doX && !xyHomeRefused && !xHomeRefused && !stopped()) {', 'if (!xyHomeRefused && !xHomeRefused && (doX', 'homeaxis(X_AXIS)', 'motor_power::clear_rehome()'));

// == 2 ==
console.log('\n2  syringeGate() against the hand-written cases');
const setPlace = p => ev(`SYRINGE.place = '${p}'`);
for (const place of ['today', 'new']) {
  setPlace(place);
  const wrong = vectors.moves.filter(v => ev('syringeGate')(v.p0, v.p1, v.homed) !== v[place]).map(v => v.name);
  ok(`${vectors.moves.length} cases, syringe at ${place === 'today' ? "today's" : 'its new'} place`, wrong.length === 0, wrong);
}
setPlace(fwPlace);
{
  const gateB = loadUI(FILE, undefined, 'B', 'today').ev('syringeGate');
  let wrong = vectors.moves.filter(v => gateB([...v.p0, 150], [...v.p1, 150], v.homed) !== v.today).map(v => v.name);
  ok(`${vectors.moves.length} cases, Gripper-B with the syringe at today's place, deep enough for the rails`, wrong.length === 0, wrong);
  wrong = vectors.rails.filter(v => gateB(v.p0, v.p1, v.homed, v.zHomed) !== v.rails).map(v => v.name);
  ok(`${vectors.rails.length} cases under the rails`, vectors.rails.length > 50 && wrong.length === 0, wrong);
}

// ---- fake Marlin with the guard. Its path test samples the path, so it shares no code with the page. ----
const REAR = 0, XMAX = 770;
const fw = {};
function region(a, b) {
  if (b[0] >= a[0] && b[1] <= a[1] && b[2] <= a[2]) return null;
  if (!(fw.homed.X && fw.homed.Y && fw.homed.B)) return 'not homed';
  for (let i = 0; i <= 2000; i++) {
    const [x, y, s] = [0, 1, 2].map(k => a[k] + (b[k] - a[k]) * i / 2000);
    if (y > 50 && s > 20) return 'beam';
    if (fw.place === 'new' && x < 300 && y > 50) return 'column';
    if (x < 300 && s > 20) return 'head';
  }
  return null;
}
function execute(cmd) {
  let m;
  if (/^G90\b/.test(cmd)) fw.rel = false;
  else if (/^G91\b/.test(cmd)) fw.rel = true;
  else if (/^G[01]\b/.test(cmd)) {
    const to = { ...fw.pos }, lim = ev('KEEPOUT').limits;
    for (const w of cmd.slice(2).matchAll(/([XYZBC])\s*(-?[\d.]+)/g)) {
      to[w[1]] = (fw.rel ? fw.pos[w[1]] : 0) + +w[2];
      if (fw.homed[w[1]] && lim[w[1]]) to[w[1]] = Math.min(lim[w[1]][1], Math.max(lim[w[1]][0], to[w[1]]));
    }
    const r = region([fw.pos.X, fw.pos.Y, fw.pos.B], [to.X, to.Y, to.B]);
    if (r) {
      fw.refused.push(cmd);
      rx(r === 'not homed' ? 'echo:Move refused: syringe guard, X, Y or B not homed (G28; until then no X-, Y+ or B+)'
                           : 'echo:Move refused: syringe guard, ' + r + ' (look first; then B to 0, Y back, X right)');
      return;
    }
    if (to.B > fw.pos.B) fw.lowered.push({ X: fw.pos.X, Y: fw.pos.Y, Z: fw.pos.Z });
    // Under the raised syringe (#539): no rise past the Stamp block's lift height, and never down to it
    if (fw.pos.X < 300 && fw.pos.Y > REAR + 1 && to.Z !== fw.pos.Z && (to.Z < 75 || to.Z > fw.pos.Z)) fw.under.push(cmd);
    // Any move under it with the head higher than that (the stamp's way in and out, #539)
    if (Math.min(fw.pos.X, to.X) < 300 && Math.max(fw.pos.Y, to.Y) > REAR + 1 && Math.min(fw.pos.Z, to.Z) < 75 && !same(to, fw.pos)) fw.high.push(cmd);
    if ((to.X !== fw.pos.X || to.Y !== fw.pos.Y) && fw.pos.Z > 80) fw.dragged.push(cmd);   // sideways with a low head (80: above the post-press lift)
    fw.pos = to;
  }
  else if (/^G28(?!\d)/.test(cmd)) {
    let named = cmd.slice(3).match(/[XYZBC]/g) || ['X', 'Y', 'Z', 'B'];
    if (!named.includes('Z') && (!fw.homed.Z || fw.pos.Z > 0.5) && /[XY]/.test(named.join(''))) {   // #593
      fw.refused.push(cmd); named = named.filter(a => a !== 'X' && a !== 'Y');
      rx('echo:Home refused: X and Y need the head up: ' + (fw.homed.Z ? 'head low (Z ' + fw.pos.Z.toFixed(2) + ', limit 0.50), raise it first (G1 Z0)' : 'Z not homed, home first (G28)'));
    }
    for (const a of ['Z', 'Y', 'B', 'X', 'C']) {
      if (!named.includes(a)) continue;
      if (a === 'X') {
        const why = !fw.homed.Y ? 'Y not homed' : fw.pos.Y > REAR + 1 ? 'Y not at the rear' : !fw.homed.B ? 'B not homed' : fw.pos.B > 20 ? 'B down' : null;
        if (why) { fw.refused.push(cmd); rx('echo:Home refused: X needs Y at its rear stop and B up (' + why + '; look first, then G28 X Y B)'); continue; }
      }
      fw.homed[a] = true; fw.pos[a] = 0;
    }
  }
  else if (cmd === 'M114') { if (!fw.noPos) rx(`X:${fw.pos.X.toFixed(2)} Y:${fw.pos.Y.toFixed(2)} Z:${fw.pos.Z.toFixed(2)} A:0.00 B:${fw.pos.B.toFixed(2)} C:${fw.pos.C.toFixed(2)} Count X:0 Y:0 Z:0 A:0 B:0 C:0`); }
  else if (cmd === 'M752') ['echo:SPIN STATE:HOMING', 'echo:SPIN OK: INDEX_COMPLETE'].forEach(rx);
  else if ((m = /^M118 (.*)/.exec(cmd))) rx(m[1]);
}
let answered = 0;
const answer = () => { while (answered < wire.length) { const c = wire[answered++]; if (c[0] !== '{') { c.split('\n').forEach(l => { execute(l); rx('ok'); }); } } };
let answering = true;
(async () => { for (;;) { if (answering) answer(); await sleep(1); } })();

// The page's own jog button for an axis
const jog = (axis, dir) => ev(TOUCH ? 'jogOnce' : axis === 'B' ? 'jogAxis' : 'jog')(axis, dir);
// know: the page has seen an M114, so its mirror knows where the head is
function fresh({ pos = {}, homed = true, place = fwPlace, know = true, lid = 30 } = {}) {
  Object.assign(fw, { place, rel: false, refused: [], lowered: [], dragged: [], under: [], high: [], noPos: false, pos: { X: 0, Y: 0, Z: 0, B: 0, C: 10, ...pos },
                      homed: { X: homed, Y: homed, Z: homed, B: homed, C: homed } });
  wire.length = 0; answered = 0; answering = true;
  setPlace(place);
  ev('isConnected = true; useWS = false; ws = null; wsOwnPending = []'); ev('okLedgerReset')();
  ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  ev('seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null'); if (ev('progRunning')) ev('progStop')();
  rx('start');
  ev('seqSetHomed')(homed, 'test'); ev('seqSetCHome')(homed ? 'homed' : 'no', 'test');
  ev('lidLastDeg = ' + lid);
  if (know) { execute('M114'); }
  toast.length = msgs.length = 0;
}
const gcode = () => wire.filter(c => c[0] !== '{');

// == 3 ==
console.log('\n3  the mirror before sending');
fresh({ pos: { X: 385, B: 250 } });
await ev('sendCmd')('G1 Y80 F3000'); await sleep(5);
ok('Y forward with the syringe down: not sent', gcode().length === 0, gcode());
ok('...logged and toasted with the reason and the way out', errToast(/not sent.*X beam would hit the lowered syringe.*raise the syringe \(B0\).*Y back.*X right/i) && msgs.some(x => x.err && /Syringe guard: not sent/.test(x.m)), toast);
await ev('sendCmd')('G1 X100 F3000'); await sleep(5);
ok('X left into the head region: not sent', gcode().length === 0 && errToast(/head would hit/), gcode());
await ev('sendCmd')('G1 B0 F1500'); await ev('sendCmd')('G1 X100 F3000'); await waitFor(() => answered === 2);
ok('syringe up, then X left: both sent', same(gcode(), ['G1 B0 F1500', 'G1 X100 F3000']) && !fw.refused.length, gcode());
fresh({ pos: { X: 100, Y: 80, B: 100 }, place: 'new' });
ev('stepSize = 10'); jog('X', -1); await waitFor(() => answered >= 2); await sleep(5);
ok('jog X left inside all three regions: only G91 and G90 go out', same(gcode(), ['G91', 'G90']), gcode());
for (const [axis, dir] of [['X', 1], ['Y', -1], ['B', -1]]) {
  fresh({ pos: { X: 100, Y: 80, B: 100 }, place: 'new' });
  jog(axis, dir); await waitFor(() => answered >= 3); await sleep(5);
  ok(`jog ${axis}${dir > 0 ? '+' : '-'} from the same place is sent and allowed`, gcode().length === 3 && !fw.refused.length, [gcode(), fw.refused]);
}
fresh({ pos: { X: 385, B: 250 }, know: false });
await ev('sendCmd')('G1 Y80 F3000'); await waitFor(() => answered === 1); await sleep(5);
ok('position unknown: sent, and the firmware refuses it', gcode().length === 1 && fw.refused.length === 1 && errToast(/^Move refused: the X beam/), [gcode(), toast]);
ok('...the full-home flag stays set', ev('seqHomed') === true);
fresh({ pos: { X: 600, Y: 80 }, place: 'today' });
await ev('sendCmd')('G1 X100 F3000'); await waitFor(() => answered === 1); await sleep(5);
ok("today's place has no column rule", gcode().length === 1 && !fw.refused.length, gcode());

// == 4 ==
console.log("\n4  the firmware's refusals");
fresh({ homed: false });
jog('Y', 1); await waitFor(() => answered >= 3); await sleep(5);
ok('a jog before the first G28: sent, refused, and the toast says to home first and what may move',
   gcode().length === 3 && errToast(/home first \(G28\).*only X right, Y back and syringe up/i), toast);
fresh({ homed: false });
jog('X', 1); await waitFor(() => answered >= 3); await sleep(5);
ok('X right before the first G28 passes', !fw.refused.length && toast.length === 0, [fw.refused, toast]);

fresh({ place: 'today' }); answering = false;   // at the new place the page itself would not send this move
{
  let err = null, done = false;
  ev('seqBegin')();
  ev('seqCmd')('G1 Y80 F3000').then(() => { done = true; }, e => { err = e.message; });
  await sleep(5);
  rx('echo:Move refused: syringe guard, beam (look first; then B to 0, Y back, X right)'); await sleep(5);
  ok("a sequencer step fails before its 'ok', with the reason", !done && /X beam/.test(err || ''), [done, err]);
  ev('seqEnd')('');
}
fresh(); answering = false;
ev('progLines = ["G1 X10", "G1 X20"]; progIndex = 1; progRunning = true');
rx('echo:Move refused: syringe guard, column (look first; then B to 0, Y back, X right)');
ok('the Program Runner halts', ev('progRunning') === false && msgs.some(x => /Program halted: .*Z column/.test(x.m)), msgs);

// Another client's command, over the bridge
fresh(); answering = false;
{
  let failed = false;
  ev('seqBegin')(); ev('seqCmd')('G4 P1').catch(() => { failed = true; });
  await sleep(5);
  ev('useWS = true; ws = { readyState: 1, send() {} }'); ev('okLedgerReset')(); ev('okLedgerEcho')('G1 Y80', 'button');
  rx('echo:Move refused: syringe guard, beam (look first; then B to 0, Y back, X right)');
  rx('echo:Home refused: X needs Y at its rear stop and B up (B down; look first, then G28 X Y B)');
  await sleep(5);
  ok("another client's refusals only warn", !failed && toast.length === 2 && toast.every(t => t[0] === 'warn') && ev('seqFaultReason') === null, [failed, toast]);
  ev('seqEnd')('');
}

fresh({ homed: false }); ev('sendCmd')('G28 X Y Z'); await waitFor(() => answered >= 1); await sleep(5);
ok('G28 X Y Z after a reset: X home refused, with an error toast that names what is missing', fw.homed.Y && !fw.homed.X && errToast(/^X home refused: .*B not homed.*G28 X Y B/), toast);
ok('...and does not unlock the sequencer', ev('seqHomed') === false);
if (TOUCH) {
  ok("...and shows no 'Homing complete'", !toast.some(t => /Homing complete/.test(t[1])), toast);
  ev('sendCmd')('G28 X Y B'); await waitFor(() => answered >= 2); await sleep(5);
  ok("the next G28 that homes X shows it again", toast.some(t => /Homing complete/.test(t[1])), toast);
}
fresh({ pos: { X: 200, B: 250 } });
el('homeAll').checked = false;
{
  let e1 = null;
  ev(`document.querySelectorAll = (q => s => s === '.home-axis:checked' ? [{ value: 'X' }, { value: 'Z' }] : q(s))(document.querySelectorAll)`);
  ev('seqBegin')(); await ev('runHomingBlock')().catch(e => { e1 = e.message; }); ev('seqEnd')('');
  ok('the Homing block with X and Z fails when the X home is refused', /did not home X.*B down/.test(e1 || ''), e1);
}
el('homeAll').checked = true;

// == 5 ==
console.log('\n5  the buttons and the blocks');
{
  const sent = [...html.matchAll(/sendCmd\(\s*['"`](G28[^'"`]*)['"`]/g)].map(m => m[1]);
  ok('no button or function sends a G28 with X or Y in it', sent.length > 3 && !sent.some(c => /[XY]/.test(c)), sent);
  ok('two buttons at least send a bare G28', sent.filter(c => c === 'G28').length >= 2 && !/homeXY/.test(html), sent);
}
const CLEAR = ['G90', 'M114', 'G1 Z0 F3000', 'M400', 'G1 Y0 F24000', 'G1 X385 F24000', 'M400'];
const idle = () => waitFor(() => !ev('seqRunning')).then(() => sleep(5));
el('syrPos').value = '250'; el('syrPosFeed').value = '1500'; el('syrDwell').value = '0';
fresh(); ev('syrLower')(); await idle();
ok('Lower after a G28: Z up, Y to the rear, X385, then B', same(gcode(), [...CLEAR, 'G1 B250.000 F1500', 'M400']) && !fw.refused.length, gcode());
fresh(); ev('syrLower')(); await sleep(0); ev('seqStop')(); await idle();
ok('Stop during Lower: B is never lowered', !gcode().some(c => /B250/.test(c)) && gcode().includes('M410'), gcode());
{
  ev("KEEPOUT.limits.Y[0] = 30");
  fresh({ pos: { Y: 30 } }); ev('syrLower')(); await idle();
  ok("the rear end is the page's own Y limit (30 with #542)", gcode().includes('G1 Y30 F24000') && !gcode().includes('G1 Y0 F24000'), gcode());
  ev("KEEPOUT.limits.Y[0] = 0");
}
fresh({ lid: 115 });
{
  const before = ev('stampAltNext'); let e1 = null;
  ev('seqBegin')(); await ev('runStampBlock')().catch(e => { e1 = e.message; }); ev('seqEnd')('');
  ok('Stamp with the lid closed: refused, nothing sent, the alternating side kept', /lid was last commanded closed/.test(e1 || '') && gcode().length === 0 && ev('stampAltNext') === before, [e1, gcode()]);
  fresh(); rx('echo:SPIN WARN: G28_LID_HELD: chuck speed unreadable; lid left at 93 deg. Open it with M280 P1 S30 once the chuck is seen stopped');
  e1 = null;
  ev('seqBegin')(); await ev('runStampBlock')().catch(e => { e1 = e.message; }); ev('seqEnd')('');
  ok('Stamp after a reset whose G28 held the lid (angle unknown): refused, nothing sent', /where the lid is/.test(e1 || '') && gcode().length === 0 && ev('stampAltNext') === before, [e1, gcode()]);
}
if (TOUCH) ok('a held jog button arms its repeat before the first jog, so a refusal can clear it', /jogRepeatTimer = setTimeout\([^\n]*\n  buzz\(15\); jogOnce\(/.test(html.replace(/\r\n/g, '\n')));

// == 6 ==
console.log('\n6  every built-in sequence, on a firmware with the guard');
const starts = {
  'after a G28': {},
  'after a stamp stopped at the pick': { X: 747, Y: 143, Z: 43 },
  'after a stamp stopped at the press': { X: 111, Y: 23, Z: 167 },
  'under the raised syringe, above the lift height': { X: 111, Y: 23, Z: 40 },
  'left with Y at the rear, head low': { X: 111, Y: 0, Z: 167 },
  'after a dispense stopped with the syringe down': { X: 385, B: 250 },
};
el('stampGrabDelay').value = '0'; el('stampHold').value = '0';
const side = s => { ev(`document.querySelector('input[name="stampSide"][value="${s}"]').checked = true`); };
const blocks = {
  Homing: 'runHomingBlock', Dispense: 'runSyringeBlock', Purge: 'runSyringePurge', Lower: null, 'Stamp left': 'runStampBlock', 'Stamp right': 'runStampBlock',
};
for (const place of ['today', 'new']) for (const [from, pos] of Object.entries(starts)) {
  const bad = [];
  for (const [name, fn] of Object.entries(blocks)) {
    fresh({ pos, place });
    if (/^Stamp/.test(name)) side(name.slice(6));
    let e1 = null;
    if (fn) { ev('seqBegin')(); await ev(fn)(false).catch(e => { e1 = e.message; }); ev('seqEnd')(''); }
    else { ev('syrLower')(); await idle(); e1 = msgs.filter(x => x.err).map(x => x.m)[0] || null; }
    const g = gcode().filter(c => /^G1 /.test(c)), low = pos.X < 300, first = !low || !pos.Y ? /^G1 Z0 / : pos.Z > 75 ? /^G1 Z75\.000 / : /^G1 Y0 /;
    const order = name === 'Homing' || !low && !pos.Z || first.test(g[0]) && (!low || !pos.Y || g.findIndex(c => /^G1 Y0 /.test(c)) < g.findIndex(c => /^G1 Z0 /.test(c)));
    const bAt = fw.lowered.every(p => p.X === 385 && p.Y === 0 && p.Z === 0);
    if (e1 || fw.refused.length || !gcode().length || !bAt || fw.dragged.length || !order || (!/^Stamp/.test(name) && fw.under.length) || (/^Stamp/.test(name) && !same(fw.high, pos.Z === 40 ? ['G1 Y0 F24000'] : [])))   // from Z40 under the syringe, headUp()'s way out is the one move higher than 75
      bad.push([name, e1, fw.refused, fw.lowered, fw.dragged, fw.under, fw.high, g]);
  }
  ok(`${place}, ${from}: every block runs, B goes down only at X385 Y0 Z0, no sideways move with a low head, no rise under the syringe, and the stamp passes under it at Z75 or lower, in and out`, bad.length === 0, bad);
}
for (const place of ['today', 'new']) {
  fresh({ homed: false, place });
  for (const l of readFileSync(join(root, 'firmware', 'programs', 'DemoProgram.gcode'), 'utf8').split(/\r?\n/)) { const c = l.replace(/;.*/, '').trim(); if (c) execute(c); }
  ok(`${place}: DemoProgram.gcode meets no refusal and passes under the syringe at Z75 or lower, in and out (its press depth is another matter, #572)`, fw.refused.length === 0 && fw.high.length === 0, [fw.refused, fw.high]);
}

{
  fresh({ pos: { X: 111, Y: 23, Z: 167 } }); el('stampLiftZ').value = '0';
  ev('syrLower')(); await idle();
  ok('Lower with the head under the raised syringe and a Z of 0 for the Y move there: nothing moves', same(gcode(), ['G90', 'M114']) && msgs.some(x => x.err && /cannot leave it safely/.test(x.m)), [gcode(), msgs]);
  el('stampLiftZ').value = '75';
}
for (const [name, fn] of Object.entries(blocks)) {
  if (name === 'Homing') continue;
  fresh({ pos: { X: 111, Y: 23, Z: 167 } }); fw.noPos = true; el('syrStroke').value = '0';   // no stroke guard, so its own M114 cannot stop the run first
  const before = ev('stampAltNext'); ev(`document.querySelector('input[name="stampSide"][value="alt"]').checked = true`);
  let e1 = null;
  if (fn) { ev('seqBegin')(); await ev(fn)(false).catch(e => { e1 = e.message; }); ev('seqEnd')(''); }
  else { ev('syrLower')(); await idle(); e1 = msgs.filter(x => x.err).map(x => x.m)[0] || null; }
  ok(`${name}: no position in the M114 reply, nothing moves`, /no X, Y and Z position/.test(e1 || '') && same(gcode(), /^Stamp/.test(name) ? ['M756', 'G90', 'M114'] : ['G90', 'M114']) && ev('stampAltNext') === before, [e1, gcode()]);
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
