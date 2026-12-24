// Issue #575: X and Y stay powered for a whole sequencer run.
//
// The firmware releases X and Y after DEFAULT_STEPPER_TIMEOUT_SEC (120 s) without a move, which falls inside every long
// UV cure. A motor nudged while it is off can settle one electrical cycle away (4 full steps, 0.56 mm), and the next
// stamp lands there. So each run, a block's Run button or Run All, starts with 'M84 S0' (idle timer off) and ends with
// 'M84 S120' (timer back), however it ends. M84 with a number after S releases nothing, so no page may lock on it.
//
// Two pages share one fake board through a fake bridge, on a fake clock: a 150 s cure takes no real time. The board
// models only what matters here: the idle timer as in MarlinCore.cpp and M17_M18_M84.cpp, the homed and trusted bits,
// and the M756 report.
//
//   node ui/tests/xy-hold.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { loadUI, HOLD, RELEASE } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const adv = readFileSync(join(root, 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'Configuration_adv.h'), 'utf8');
const realTurn = () => new Promise(r => setImmediate(r));
const RELEASED = /X or Y was released since the last home; the electrode can land up to 0\.56 mm off\. Send G28 first if registration matters\./;

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);

  // ---- the clock: timers of both pages, run in order of their time; nothing passes until the board has answered ----
  let now = 1000, timers = [], nextId = 1;
  const add = (fn, ms, every) => { const t = { id: nextId++, at: now + Math.max(0, ms || 0), fn, every, unref() {} }; timers.push(t); return t; };
  const drop = t => { if (t) timers = timers.filter(x => x !== t); };
  const pages = [];
  function page() {
    const p = loadUI(FILE), { ctx, ev } = p;
    ctx.performance = { now: () => now };
    ctx.setTimeout = (f, ms) => add(f, ms); ctx.setInterval = (f, ms) => add(f, ms, Math.max(1, ms || 0));
    ctx.clearTimeout = ctx.clearInterval = drop;
    ctx.WebSocket = { OPEN: 1 };
    p.toast = ev('globalThis.__toast = []'); p.errs = ev('globalThis.__errs = []');
    ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
    ev('{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }');
    ev('useWS = true');
    ctx.__send = c => { if (String(c)[0] !== '{') toBoard(String(c)); };
    ev('ws = { readyState: 1, send: c => globalThis.__send(c) }');
    pages.push(p);
    return p;
  }
  const tell = m => pages.forEach(p => p.ev('handleWSMessage')(typeof m === 'string' ? m : JSON.stringify(m)));

  // ---- the board ----
  const wire = [], net = [], queue = [];   // wire: all commands sent; net: not yet echoed; queue: not yet answered
  const fw = {};
  const bits = f => [...'XYZABCU'].map(a => f[a] ? a : '-').join('');
  function toBoard(cmd) { wire.push(cmd); net.push(cmd); }   // the bridge echoes it to every page, then writes it
  function idleTask() {   // MarlinCore.cpp, manage_inactivity(): only X and Y are released (DISABLE_IDLE_X / _Y)
    if (fw.timer && now >= fw.lastMove + fw.timer * 1000 && !fw.released) { fw.released = true; fw.trusted.X = fw.trusted.Y = false; fw.releasedAt.push(now); }
  }
  function execute(cmd) {
    let m;
    if (/^G28/.test(cmd)) { for (const a of 'XYZB') fw.homed[a] = fw.trusted[a] = true; fw.lastMove = now; fw.released = false; }
    else if (/^G[01] /.test(cmd)) { fw.lastMove = now; fw.released = false; }   // the drivers come back, the trust does not
    else if ((m = /^M(?:18|84)\b(.*)/.exec(cmd))) {
      const s = /S *([-+]?\.?\d[\d.]*)/.exec(m[1]);
      if (s) { fw.lastMove = now; fw.timer = +s[1]; fw.released = false; }
      else for (const a of (m[1].match(/[XYZABCU]/g) || [...'XYZABCU'])) fw.trusted[a] = false;
    }
    else if (cmd === 'M756') tell(fw.noReport ? 'echo:Unknown command: "M756"' : `echo:RMR_HOMEBITS: homed=${bits(fw.homed)} trusted=${bits(fw.trusted)} idle=XY-----`);
    else if (cmd === 'M114') tell('X:385.00 Y:0.00 Z:0.00 A:0.00 B:0.00 C:0.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0');
    else if ((m = /^M118 (.*)/.exec(cmd))) tell(m[1]);
    if (!fw.mute) tell('ok');
  }
  // Runs until pred() holds: answer what the board has, then let the pages react, then jump to the next timer.
  async function until(pred, limitS = 3600) {
    const end = now + limitS * 1000;
    for (;;) {
      await realTurn();
      if (pred()) return true;
      if (net.length) { const cmd = net.shift(); queue.push(...cmd.split('\n')); tell({ _rmr: 'tx', cmd, source: 'ws' }); continue; }
      if (queue.length) { execute(queue.shift()); continue; }
      const t = timers.reduce((a, b) => (!a || b.at < a.at ? b : a), null);
      if (!t || t.at > end) return false;
      now = Math.min(Math.max(now, t.at), now + 1000); idleTask();   // the board looks at its idle timer at least once a second
      if (now < t.at) continue;
      if (t.every) t.at += t.every; else drop(t);
      t.fn();
    }
  }
  const settle = () => until(() => !net.length && !queue.length);

  const a = page(), b = page();
  if (a.ev('typeof seqHoldXY') !== 'function') { ok('the page holds X and Y (seqHoldXY)', false, 'missing'); continue; }
  const $ = id => a.el(id);
  const homedOn = p => p.ev('seqHomed');
  const count = c => wire.filter(x => x === c).length;
  async function fresh({ report = 'yes' } = {}) {
    timers = timers.filter(t => t.every === 500);   // the panel state poll stays, as in the page
    net.length = queue.length = 0;
    Object.assign(fw, { timer: 120, lastMove: now, released: false, releasedAt: [], mute: false, noReport: report === 'no',
                        homed: { X: 1, Y: 1, Z: 1, B: 1 }, trusted: { X: 1, Y: 1, Z: 1, B: 1 } });
    for (const p of pages) {
      p.ev('isConnected = true; wsOwnPending = []; seqIdleHeld = false; seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null');
      p.ev('okLedgerReset')(); p.ev('seqSetHomed')(true, 'test'); p.ev('seqSetCHome')('homed', 'test');
      p.ev(`homeReport = '${report}'; lidLastDeg = 30`);
      p.toast.length = p.errs.length = 0;
    }
    wire.length = 0;
  }
  const start = fn => { a.ev(fn)(); };
  const runBlock = id => { a.ev('seqRunBlock')(id); };
  const done = async () => { const r = await until(() => !a.ev('seqRunning')); await settle(); return r; };

  $('uvTime').value = '150'; $('uvLid').checked = false; $('uvArgon').checked = false;
  if ($('uvSpinHome')) $('uvSpinHome').checked = false;
  $('stampGrabDelay').value = '0'; $('stampHold').value = '0';
  const enable = (...ids) => { for (const s of a.ev('SEQ_BLOCKS').map(x => x.id)) a.ev('seqBlockEl')(s); a.ctx.__on = ids; a.ev('seqIsEnabled = id => globalThis.__on.includes(id)'); };

  // == 1 ==
  console.log('\n1  the constant and the command form');
  const def = /^[ \t]*#define[ \t]+DEFAULT_STEPPER_TIMEOUT_SEC[ \t]+(\d+)/m.exec(adv);
  ok('STEPPER_IDLE_S is DEFAULT_STEPPER_TIMEOUT_SEC', !!def && a.ev('STEPPER_IDLE_S') === +def[1], [def && def[1], a.ev('STEPPER_IDLE_S')]);
  const timer = a.ev('idleTimerCmd');
  for (const c of ['M84 S0', 'M84 S120', 'M18 S60', 'm84 S0', 'M84 X S30', 'M84S0', 'M84 S.5', 'M84 S0 ; Stay on']) ok(`'${c}' only sets the timer`, timer(c) === true);
  for (const c of ['M84 S5 S', 'M84 *S5', 'M84', 'M18', 'M84 X', 'M84 X Y', 'M84 S', 'M84 s0', 'M84 ; S0', 'M840 S0', 'M84\nM84 S0', 'M84 S0\nM84', 'G28']) ok(`${JSON.stringify(c)} does not count as the timer form`, timer(c) === false);

  // == 2 ==
  console.log('\n2  a 150 s cure, then a stamp');
  await fresh(); enable('uv', 'stamp');
  start('seqRunAll'); await done();
  ok('the run completed', /complete/.test($('seqStatus').innerHTML), $('seqStatus').innerHTML);
  ok('one M84 S0, before the first block', count(HOLD) === 1 && wire[0] === HOLD, wire);
  ok('one M84 S120, last', count(RELEASE) === 1 && wire.at(-1) === RELEASE, wire.slice(-3));
  ok('X and Y were never released during the run', fw.releasedAt.length === 0, fw.releasedAt);
  ok('the stamp found X and Y trusted and warned of nothing', count('M756') === 1 && !a.errs.some(e => RELEASED.test(e)) && !a.toast.some(t => t[0] !== 'success'), [wire, a.errs, a.toast]);
  ok('both pages still count the machine as homed', homedOn(a) && homedOn(b), [homedOn(a), homedOn(b)]);
  const endAt = now;
  ok('the timer is back: X and Y let go 120 s after the run', fw.timer === 120 && (add(() => {}, 200000), await until(() => fw.releasedAt.length > 0)) && Math.abs(fw.releasedAt[0] - endAt - 120000) <= 1000, [fw.releasedAt, endAt]);
  await fresh(); enable('uv'); $('seqRepeat').checked = true; $('seqCycles').value = '2';
  start('seqRunAll'); await done(); $('seqRepeat').checked = false;
  ok('two cycles: still one M84 S0 and one M84 S120 around the whole run', count(HOLD) === 1 && count(RELEASE) === 1 && wire[0] === HOLD && wire.at(-1) === RELEASE && count('M42 P4 S1') === 2 && fw.releasedAt.length === 0, wire);
  {
    // The same board without the hold, to show that the test can see the fault
    await fresh(); enable('uv', 'stamp');
    a.ev('globalThis.__hold = seqHoldXY; seqHoldXY = async () => {}');
    start('seqRunAll'); await done();
    a.ev('seqHoldXY = globalThis.__hold');
    ok('control: without the hold the cure releases X and Y, and the stamp warns', fw.releasedAt.length === 1 && a.errs.some(e => RELEASED.test(e)), [fw.releasedAt, a.errs]);
  }

  // == 3 ==
  console.log('\n3  a Stop and a fault put the timer back too');
  await fresh(); runBlock('uv');
  await until(() => wire.includes('M42 P4 S1') && now - fw.lastMove > 60000);
  a.ev('seqStop')(); await done();
  ok('Stop in the cure: M410, the lamp-off, then the release', JSON.stringify(wire.slice(-3)) === JSON.stringify(['M410', 'M42 P4 S0', RELEASE]) && count(RELEASE) === 1, wire);
  ok('...and the machine stays homed on both pages', homedOn(a) && homedOn(b) && fw.timer === 120);
  await fresh(); runBlock('uv');
  await until(() => wire.includes('M42 P4 S1') && now - fw.lastMove > 60000);
  a.ev('seqFault')('test fault'); await done();
  ok('a fault in the cure: the lamp-off, then the release', JSON.stringify(wire.slice(-2)) === JSON.stringify(['M42 P4 S0', RELEASE]) && count(RELEASE) === 1 && /test fault/.test($('seqStatus').innerHTML), [wire, $('seqStatus').innerHTML]);
  await fresh(); fw.mute = true; runBlock('uv'); await settle();
  a.ev('seqStop')(); await until(() => !a.ev('seqRunning'));
  ok("Stop before the hold's own 'ok': the timer is still put back, no block command went out", JSON.stringify(wire) === JSON.stringify([HOLD, 'M410', RELEASE]), wire);
  await fresh(); runBlock('uv');
  await until(() => wire.includes('M42 P4 S1'));
  { const n = wire.length; a.ev('isConnected = false'); a.ev('okLedgerLost')('test', true, 'link lost'); await until(() => !a.ev('seqRunning'), 5); a.ev('isConnected = true');
    ok('link lost: nothing is sent, and the page remembers the hold', !wire.slice(n).includes(RELEASE) && a.ev('seqIdleHeld') === true && fw.timer === 0, wire.slice(n));
    a.ev('handleWSMessage')(JSON.stringify({ _rmr: 'status', serial: 'open' })); await settle();
    ok('...the bridge is back, its board was not reset: the timer is put back, once', wire.slice(n).filter(c => c === RELEASE).length === 1 && fw.timer === 120 && a.ev('seqIdleHeld') === false, wire.slice(n));
    a.ev('seqIdleHeld = true'); tell('start'); await settle();
    ok("...and after the firmware's 'start' there is nothing to put back", a.ev('seqIdleHeld') === false); }
  await fresh(); runBlock('uv');
  await until(() => wire.includes('M42 P4 S1'));
  { const n = wire.length;
    b.ev('lidLastDeg = 115'); b.ev('seqRunBlock')('syringe'); await until(() => !b.ev('seqRunning')); await settle();
    ok("a run on the second page, refused before it moved anything, ends with its own release; this page holds again", JSON.stringify(wire.slice(n)) === JSON.stringify([HOLD, RELEASE, HOLD]) && fw.timer === 0, wire.slice(n));
    await done();
    ok('...so the cure ends with X and Y never released, and the timer back', fw.releasedAt.length === 0 && fw.timer === 120 && wire.at(-1) === RELEASE && /complete/.test($('seqStatus').innerHTML), [fw.releasedAt, wire]); }
  await fresh(); toBoard(RELEASE); await settle();
  ok('with no run going, nobody answers a timer command', wire.length === 1, wire);
  await fresh(); enable();
  start('seqRunAll'); await settle();
  ok('a Run All that is refused sends neither', wire.length === 0, wire);

  // == 4 ==
  console.log('\n4  the homing gate');
  for (const [cmd, locks] of [['M84 S0', false], ['M84 S120', false], ['M18 S30', false], ['M84', true], ['M84 X', true], ['M84 S', true], ['M18', true], ['M84 S0\nM118 hi', false], ['G4 P1\nM84', true]]) {
    await fresh({ report: 'no' });   // the page's own rule, with no M756 to correct it
    toBoard(cmd); await settle();
    ok(`${JSON.stringify(cmd)} from another sender ${locks ? 'locks' : 'does not lock'} both pages`, homedOn(a) === !locks && homedOn(b) === !locks, [homedOn(a), homedOn(b)]);
    await fresh(); toBoard(cmd); await settle();
    ok(`${JSON.stringify(cmd)}: ${locks ? 'the pages ask for the firmware report' : 'no report is asked for'}`, (count('M756') > 0) === locks, wire);
  }

  // == 5 ==
  console.log("\n5  the stamp's own check");
  await fresh(); fw.trusted.X = false; runBlock('stamp'); await done();
  ok('X homed but released: warned in the console and by a warn toast, once', a.errs.filter(e => RELEASED.test(e)).length === 1 && a.toast.filter(t => t[0] === 'warn' && RELEASED.test(t[1])).length === 1, [a.errs, a.toast]);
  ok('...and the stamp goes on to its end', /complete/.test($('seqStatus').innerHTML) && wire.includes('M280 P0 S90'), $('seqStatus').innerHTML);
  await fresh(); fw.trusted.Y = false; runBlock('stamp'); await done();
  ok('Y alone released: warned too', a.errs.some(e => RELEASED.test(e)), a.errs);
  await fresh(); fw.trusted.Z = false; runBlock('stamp'); await done();
  ok('Z alone: no such warning', !a.errs.some(e => RELEASED.test(e)), a.errs);
  await fresh({ report: 'no' }); fw.trusted.X = false; runBlock('stamp'); await done();
  ok('firmware without M756: no question and no warning', count('M756') === 0 && !a.errs.some(e => RELEASED.test(e)) && /complete/.test($('seqStatus').innerHTML), [wire, a.errs]);
  await fresh({ report: 'no' }); a.ev("homeReport = 'unknown'; homeReportLast = null"); fw.trusted.X = false; runBlock('stamp'); await done();
  ok('not known yet, and the board answers Unknown command: the stamp still runs', count('M756') === 1 && !a.errs.some(e => RELEASED.test(e)) && /complete/.test($('seqStatus').innerHTML), [wire, a.errs]);
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
