// Issue #285 (ADR-0023): the firmware keep-out gate's zone table and its UI mirror.
//
//   node ui/tests/keepout.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  The generated table: both pages carry the same RMR-KEEPOUT block, and its zones equal the
//    firmware header's (keepout_zones.h) and the generator's report (the ZONE lines of
//    CAD/16_head_interface/16-00_Head_interface_v01_checks.txt), name for name and number for number.
// 2  Each page's settings match the firmware build: KEEPOUT.enabled = KEEPOUT_GATE, HEAD = RMR_HEAD, and both rows of HEADS =
//    the soft endstops and the Y offset of a build for that head (#542). With the other head in the firmware, or with
//    Gripper-B on a page that has the syringe at today's place, the comparison fails. ARC_SUPPORT is off (G2/G3 would
//    bypass the gate).
// 3  The page's keepoutGate() gives the reference gate's answer for every test vector the generator
//    wrote (ui/tests/keepout-vectors.json); tools/keepout_host_test.py does the same for the firmware.
// 4  With the mirror on: a move into a zone is not sent, an allowed one is, and wherever the page does
//    not know the position, G90/G91, the homing or the frame, the move goes out and the firmware decides.
// 5  The firmware's refusal line is shown as an error, fails a running sequencer step before its 'ok',
//    halts the Program Runner, and leaves the homed flags alone; the same for the page's own refusal.
//    Over the bridge a refusal of another client's move only warns, and this page's step carries on.
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { loadUI } from './harness.mjs';
import { configAdv, headBuild, selectedHead, withHead } from './firmware-heads.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const fw = join(root, 'firmware', 'Marlin-2.1.2.7', 'Marlin');
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (cond, limitMs = 1500) => { const t0 = Date.now(); while (!cond() && Date.now() - t0 < limitMs) await sleep(5); return cond(); };
const lf = s => (s || '').replace(/\r\n/g, '\n');
const HEADS = { A: ['RMR_HEAD_GRIPPER_A', 'Gripper-A'], B: ['RMR_HEAD_GRIPPER_B', 'Gripper-B'] };

// The report's ZONE lines, per head
function reportZones() {
  const text = lf(readFileSync(join(root, 'CAD', '16_head_interface', '16-00_Head_interface_v01_checks.txt'), 'utf8'));
  const out = {};
  for (const [key, [, label]] of Object.entries(HEADS)) {
    const a = text.indexOf('Zone table, ' + label + ' ');
    const b = text.indexOf('\n\n', a);
    out[key] = a < 0 ? [] : text.slice(a, b).split('\n').filter(l => /^\s+ZONE /.test(l) && !/ZONE name,/.test(l)).map(l => {
      const f = l.trim().slice(5).split(',').map(s => s.trim());
      return [f[0], ...f.slice(1, 7).map(Number), Number(f[7])];
    });
  }
  return out;
}
// The firmware header's zones, per head
function headerZones() {
  const text = lf(readFileSync(join(fw, 'src', 'feature', 'keepout_zones.h'), 'utf8'));
  const out = {};
  for (const [key, [macro]] of Object.entries(HEADS)) {
    const a = text.indexOf('RMR_HEAD == ' + macro);
    let b = text.indexOf('#elif', a); if (b < 0) b = text.indexOf('#else', a);
    const sect = a < 0 ? '' : text.slice(a, b);
    const names = [...sect.matchAll(/KeepoutName\d+\[\] PROGMEM = "([^"]+)";/g)].map(m => m[1]);
    const rows = [...sect.matchAll(/\{ ([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f, (\d) \},\s+\/\/ (\S+)/g)];
    out[key] = rows.map((m, i) => [names[i], ...m.slice(1, 7).map(Number), Number(m[7]), m[8]]);
  }
  return out;
}
const sameRows = (a, b) => a.length === b.length && a.every((r, i) => r[0] === b[i][0] && r.slice(1, 8).every((v, k) => Math.abs(v - b[i][k + 1]) < 1e-9));

// The firmware build's settings
const cfgAdv = lf(readFileSync(join(fw, 'Configuration_adv.h'), 'utf8'));
const defined = (text, name) => new RegExp('^\\s*#define\\s+' + name + '\\b', 'm').test(text);
const defval = (text, name) => { const m = text.match(new RegExp('^\\s*#define\\s+' + name + '\\s+(\\S+)', 'm')); return m ? m[1] : null; };
const fwSetting = {
  enabled: defined(cfgAdv, 'KEEPOUT_GATE'),
  head: selectedHead(cfgAdv),
};
// What in a page does not belong to a firmware with this Configuration_adv.h: [] when all fits
function misfits(ui, adv) {
  const out = [], page = { HEAD: ui.ev('HEAD'), HEADS: ui.ev('HEADS'), KEEPOUT: ui.ev('KEEPOUT'), place: ui.ev('SYRINGE').place };
  const place = { RMR_SYRINGE_PLACE_TODAY: 'today', RMR_SYRINGE_PLACE_NEW: 'new' }[defval(adv, 'RMR_SYRINGE_PLACE')];
  const differ = (what, a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) out.push(`${what}: page ${JSON.stringify(a)}, firmware ${JSON.stringify(b)}`); };
  differ('HEAD and RMR_HEAD', page.HEAD, selectedHead(adv));
  for (const h of ['A', 'B']) differ('HEADS.' + h, page.HEADS[h], headBuild(adv, h));
  differ('KEEPOUT.head', page.KEEPOUT.head, selectedHead(adv));
  differ('KEEPOUT.limits', page.KEEPOUT.limits, headBuild(adv, selectedHead(adv)).limits);
  differ('SYRINGE.place and RMR_SYRINGE_PLACE', page.place, place);   // both heads build at both places (#636)
  return out;
}
const vectors = JSON.parse(readFileSync(join(here, 'keepout-vectors.json'), 'utf8')).cases;
const report = reportZones(), header = headerZones();

console.log('\n1  the generated table: pages, firmware header and generator report agree');
const BLOCK = /<!-- RMR-KEEPOUT:BEGIN -->[\s\S]*?<!-- RMR-KEEPOUT:END -->/g;
const pages = process.argv.slice(2);
const blocks = pages.map(p => readFileSync(p, 'utf8').match(BLOCK) || []);
blocks.forEach((b, i) => ok(`${pages[i].split(/[\\/]/).pop()} carries exactly one RMR-KEEPOUT block`, b.length === 1, b.length));
if (blocks.length === 2) ok('the two pages\' blocks are identical (line endings aside)', lf(blocks[0][0]) === lf(blocks[1][0]));
for (const key of Object.keys(HEADS)) {
  ok(`report: ${HEADS[key][1]} has zones`, report[key].length > 0, report[key].length);
  ok(`firmware header: ${HEADS[key][1]} equals the report (${report[key].length} zones)`, sameRows(header[key], report[key]),
     [header[key].length, report[key].length]);
  ok(`firmware header: ${HEADS[key][1]} comments name their rows`, header[key].every(r => r[0] === r[8]));
}

console.log('\n2  the firmware build: KEEPOUT_GATE, RMR_HEAD, soft endstops, ARC_SUPPORT');
ok('ARC_SUPPORT is off (owner 2026-12-02)', !defined(cfgAdv, 'ARC_SUPPORT'));
ok('RMR_HEAD names a head', fwSetting.head !== null, defval(cfgAdv, 'RMR_HEAD'));
ok('KEEPOUT_GATE ships disabled', fwSetting.enabled === false);
ok('the vectors cover both heads, refusals and allowed moves',
   ['A', 'B'].every(h => vectors.some(v => v.head === h && v.want) && vectors.some(v => v.head === h && !v.want)), vectors.length);

for (const FILE of pages) {
  const { ev, el } = loadUI(FILE);
  ev('homeQuery = () => {}');   // firmware without M756 (#290): this check counts the page's own writes and 'ok's; home-report.test.mjs covers the report
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  if (ev('typeof keepoutGate') !== 'function' || ev('typeof keepoutCheck') !== 'function') { ok('the page has the keep-out mirror', false, 'missing'); continue; }
  const page = ev('KEEPOUT_ZONES');
  for (const key of Object.keys(HEADS)) ok(`the page's ${HEADS[key][1]} table equals the report`, sameRows(page[key], report[key]));
  const setting = ev('KEEPOUT');
  ok('KEEPOUT.enabled matches KEEPOUT_GATE', setting.enabled === fwSetting.enabled, [setting.enabled, fwSetting.enabled]);
  const shipped = loadUI(FILE, undefined, null), other = fwSetting.head === 'A' ? 'B' : 'A';
  ok('HEAD matches RMR_HEAD, and both rows of HEADS match the firmware (#542)', misfits(shipped, configAdv()).length === 0, misfits(shipped, configAdv()));
  ok(`with Gripper-${other} in the firmware only, that comparison fails on HEAD`, misfits(shipped, withHead(configAdv(), other)).some(m => m.startsWith('HEAD and RMR_HEAD')), misfits(shipped, withHead(configAdv(), other)));
  for (const h of ['A', 'B']) { const ui = loadUI(FILE, undefined, h); ok(`page and firmware both for Gripper-${h}: all fits`, misfits(ui, withHead(configAdv(), h)).length === 0, misfits(ui, withHead(configAdv(), h))); }
  { const place = shipped.ev('SYRINGE').place === 'today' ? 'new' : 'today', bad = misfits(loadUI(FILE, undefined, null, place), configAdv());
    ok('a page with the syringe at the other place: the comparison fails on that alone', bad.length === 1 && bad[0].startsWith('SYRINGE.place'), bad); }

  console.log('\n3  keepoutGate() gives the reference answer for every vector');
  const gate = ev('keepoutGate');
  const pick = v => v.zones === null ? page[v.head] : v.zones.map(n => page[v.head].find(z => z[0] === n));
  const wrong = vectors.filter(v => gate(v.p0, v.p1, pick(v), v.homed) !== v.want).map(v => v.name);
  ok(`${vectors.length} vectors`, wrong.length === 0, wrong);

  // == 4: the mirror before sending ==
  console.log('\n4  with the mirror on, a move the firmware would refuse is not sent');
  const wire = ev('globalThis.__wire = []');
  const errs = ev('globalThis.__errs = []');
  const toasts = ev('globalThis.__toasts = []');
  ev('isConnected = true'); ev('useWS = false'); ev('ws = null');
  ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  ev(`{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }`);
  ev(`showToast = (m, k) => { globalThis.__toasts.push({ m: String(m), k }); }`);
  ev('confirm = () => true');
  const rx = line => ev('processLine')(line);
  const last = () => wire.at(-1);
  const within = p => ['X', 'Y', 'Z', 'B'].every((a, k) => p[k] >= setting.limits[a][0] && p[k] <= setting.limits[a][1]);
  // A refused and an allowed straight move of the whole Gripper-B table that the soft endstops do not clamp
  const usable = v => v.head === 'B' && v.homed && v.zones === null && within(v.p0) && within(v.p1);
  const bad = vectors.find(v => usable(v) && v.want && !/start inside/.test(v.want));
  const good = vectors.find(v => usable(v) && !v.want && v.p0.some((x, k) => x !== v.p1[k]));
  ok('found a refused and an allowed Gripper-B vector inside the soft limits', !!bad && !!good, [bad && bad.name, good && good.name]);
  if (!bad || !good) continue;
  const f = x => (+x).toFixed(4);
  const report114 = p => `X:${f(p[0])} Y:${f(p[1])} Z:${f(p[2])} A:0.00 B:${f(p[3])} C:0.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0`;
  const moveTo = p => `G1 X${f(p[0])} Y${f(p[1])} Z${f(p[2])} B${f(p[3])} F3000`;
  ev("KEEPOUT.head = 'B'");
  function fresh({ enabled = true, homed = true, at = bad.p0 } = {}) {
    wire.length = 0; errs.length = 0; toasts.length = 0;
    ev('isConnected = true'); ev('useWS = false'); ev('ws = null'); ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
    ev(`KEEPOUT.enabled = ${enabled}`);
    ev('seqSetHomed')(homed, 'test');
    ev('kpForget')(); rx('start'); ev('seqSetHomed')(homed, 'test');   // 'start' sets G90; it also clears the homed flag
    if (at) rx(report114(at));
  }
  fresh();
  ok('an M114 report sets the position model', JSON.stringify(Object.values(ev('kpPos'))) === JSON.stringify(bad.p0.map(x => +f(x))), ev('kpPos'));
  await ev('sendCmd')(moveTo(bad.p1)); await flush();
  ok(`"${bad.name}": nothing sent`, wire.length === 0, wire);
  ok('the refusal is logged as an error with the firmware\'s zone, and toasted', errs.some(e => e.startsWith('Keep-out: not sent') && e.includes(bad.want)) && toasts.some(t => t.k === 'error'), [errs, toasts]);
  ok('the homed flag stays set', ev('seqHomed') === true);

  fresh({ at: good.p0 });
  await ev('sendCmd')(moveTo(good.p1)); await flush();
  ok(`"${good.name}": sent`, last() === moveTo(good.p1) && errs.length === 0, [wire, errs]);
  ok('the model follows the sent move', JSON.stringify(Object.values(ev('kpPos'))) === JSON.stringify(good.p1.map(x => +f(x))), ev('kpPos'));

  // The same refused move as G91 relative words, in one write and in separate writes
  const d = bad.p1.map((x, k) => +f(x) - +f(bad.p0[k]));
  const rel = `G1 X${f(d[0])} Y${f(d[1])} Z${f(d[2])} B${f(d[3])}`;
  fresh();
  await ev('sendCmd')('G91\n' + rel + '\nG90'); await flush();
  ok('relative, one write with G91 and G90: nothing sent', wire.length === 0, wire);
  fresh();
  await ev('sendCmd')('G91'); await ev('sendCmd')(rel); await flush();
  ok('relative, after a separate G91: the move is not sent', JSON.stringify(wire) === JSON.stringify(['G91']), wire);
  await ev('sendCmd')('G90');

  for (const [what, setup] of [
    ['the mirror off (KEEPOUT.enabled false)', () => fresh({ enabled: false })],
    ['the position unknown (no M114 since the reset)', () => fresh({ at: null })],
    ['the axes not all homed', () => fresh({ homed: false })],
    ['G90/G91 unknown (a bridge connect)', () => { fresh(); ev('kpRel = null'); }],
    ['a G92 shifted the reported frame', async () => { fresh(); await ev('sendCmd')('G92 Z0'); wire.length = 0; }],
    ['a report that came while a move was still owed its ok', async () => {
      fresh({ at: null }); await ev('sendCmd')('G1 X5'); rx(report114(bad.p0)); wire.length = 0; }],
  ]) {
    await setup();
    await ev('sendCmd')(moveTo(bad.p1)); await flush();
    ok(`${what}: the move goes out, the firmware decides`, last() === moveTo(bad.p1), wire);
  }
  fresh();
  await ev('sendCmd')('G1 A5 C1'); await flush();
  ok('a move of only A or C is never checked', last() === 'G1 A5 C1', wire);
  fresh({ at: [10, 20, 30, 40] });
  await ev('sendCmd')('G28 Z'); rx('ok');
  ok('a G28 sets the named axes to 0 and leaves the others', JSON.stringify(ev('kpPos')) === JSON.stringify({ X: 10, Y: 20, Z: 0, B: 40 }), ev('kpPos'));
  fresh({ at: [10, 20, 30, 40] });
  await ev('sendCmd')('G28 O'); rx('ok');
  ok('G28 O (skips homed axes) makes the four unknown', Object.values(ev('kpPos')).every(v => v === null), ev('kpPos'));
  fresh();
  await ev('sendCmd')('G92 Z0'); await ev('sendCmd')('G92 C0');
  ok('G92 shifts only the axes it names', JSON.stringify([...ev('kpShift')]) === JSON.stringify(['Z']), [...ev('kpShift')]);
  await ev('sendCmd')('G28 Z'); rx(report114(bad.p0)); wire.length = 0;
  await ev('sendCmd')(moveTo(bad.p1)); await flush();
  ok('a G28 of the shifted axis clears the shift, and the mirror checks again', wire.length === 0 && ev('kpShift').size === 0, [wire, [...ev('kpShift')]]);
  fresh();
  await ev('sendCmd')('M211 S0'); wire.length = 0;
  await ev('sendCmd')(moveTo(bad.p1)); await flush();
  ok('M211 S0 (no soft endstops, no clamp): the move goes out, the firmware decides', last() === moveTo(bad.p1), wire);
  fresh();
  await ev('sendCmd')('M211 S1'); wire.length = 0;
  await ev('sendCmd')(moveTo(bad.p1)); await flush();
  ok('M211 S1: the mirror checks again', wire.length === 0, wire);
  fresh();
  await ev('sendCmd')('g1 x10'); await flush();
  ok('a lower-case move (the firmware does not read it as one) is sent and forgets the position', last() === 'g1 x10' && Object.values(ev('kpPos')).every(v => v === null), [wire, ev('kpPos')]);

  // Unawaited sends, as the jog buttons do (G91, G1, G90 fired together): each is checked after the one before
  {
    ev("KEEPOUT.head = 'A'");
    const gateA = (p0, p1) => ev('keepoutGate')(p0, p1, ev('KEEPOUT_ZONES').A, true);
    let start = null;
    for (const x of [600, 550, 650, 500, 700]) for (const y of [100, 50, 150]) {
      const p = [x, y, 0, 0];
      if (!start && !gateA(p, [x + 10, y, 0, 0]) && gateA(p, [10, y, 0, 0])) start = p;
    }
    ok('found a Gripper-A start where +10 X passes and the absolute move to X10 is refused', !!start, start);
    if (start) {
      fresh({ at: start });
      ev('sendCmd')('G91'); ev('sendCmd')('G1 X10 F3000'); ev('sendCmd')('G90');
      await flush(); await flush();
      ok('Web Serial: a relative jog fired without awaiting goes out in full', JSON.stringify(wire) === JSON.stringify(['G91', 'G1 X10 F3000', 'G90']), [wire, errs]);
      ok('and the model is at +10', ev('kpPos').X === start[0] + 10, ev('kpPos'));
      fresh({ at: start });
      ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); ev('globalThis.WebSocket = { OPEN: 1 }');
      ev('sendCmd')('G91'); ev('sendCmd')('G1 X10 F3000'); ev('sendCmd')('G90');
      await flush();
      ok('bridge: the same jog goes out in full before any echo', JSON.stringify(wire) === JSON.stringify(['G91', 'G1 X10 F3000', 'G90']), [wire, errs]);
      for (const c of ['G91', 'G1 X10 F3000', 'G90']) ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: c, source: 'ws' }));
      ok("bridge: this page's own echoes are not applied a second time", ev('kpPos').X === start[0] + 10, ev('kpPos'));
      ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'G1 X' + (start[0] - 5), source: 'ws' }));
      ok("bridge: another client's echoed move is applied", ev('kpPos').X === start[0] - 5, ev('kpPos'));
    }
    ev("KEEPOUT.head = 'B'");
  }

  // == 5: the firmware's line, and the page's own refusal, in a run ==
  console.log('\n5  a keep-out refusal fails a running sequencer step and halts the Program Runner, homed flags kept');
  const REFUSAL = 'echo:' + bad.want;
  fresh();
  ev('seqSetCHome')('homed', 'test');
  rx(REFUSAL); await flush();
  ok('with nothing running the firmware\'s line is shown as an error, with a toast', errs.some(e => e.startsWith('Keep-out: the firmware refused a move') && e.includes(bad.want.replace(/^Move refused: /, ''))) && toasts.some(t => t.k === 'error'), [errs, toasts]);
  ok('the full-home flag and the C state are kept', ev('seqHomed') === true && ev('seqCHome') === 'homed', [ev('seqHomed'), ev('seqCHome')]);
  ok('the position model is unknown again', Object.values(ev('kpPos')).every(v => v === null), ev('kpPos'));
  fresh();
  rx('echo:Move refused: keep-out not homed (G28)'); await flush();
  ok('the not-homed line says to home first', errs.some(e => /keep-out not homed.*home X, Y, Z and B first/.test(e)), errs);

  // a sequencer step: drive seqCmd inside a running sequence, as the blocks do
  for (const [what, cmd, inject] of [
    ["the firmware's line", 'G1 X1', () => { rx(REFUSAL); rx('ok'); }],
    ["the page's own refusal", moveTo(bad.p1), () => {}],
  ]) {
    fresh();
    ev('KEEPOUT.enabled = ' + (what.includes('own') ? 'true' : 'false'));
    ev('seqRunning = true'); ev('seqAbort = false'); ev('seqFaultReason = null');
    let err = null;
    const p = ev('seqCmd')(cmd).catch(e => { err = e; });
    await flush(); inject();
    await until(() => err !== null, 500);
    ok(`sequencer, ${what}: the step fails before any further command`, err && /keep-out/.test(err.message), err && err.message);
    ev('seqRunning = false'); ev('seqFaultReason = null');
    await p;
  }

  // Over the bridge a refusal faults only the run of the page that sent the refused command (owner, 2026-12-02)
  {
    fresh();
    ev('KEEPOUT.enabled = false');
    ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); ev('globalThis.WebSocket = { OPEN: 1 }');
    const echo = cmd => ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd, source: 'ws' }));
    ev('seqRunning = true'); ev('seqAbort = false'); ev('seqFaultReason = null');
    let err = null, done = false;
    const p = ev('seqCmd')('G1 X1').then(() => { done = true; }, e => { err = e; });
    await flush();
    echo('G1 X2');   // another client's move, written before this page's step
    echo('G1 X1');
    rx(REFUSAL); rx('ok'); await flush();   // the firmware refuses the other client's move
    ok("bridge, another client's move refused: this page's step is not failed", err === null && ev('seqRunning') === true && ev('seqFaultReason') === null, [err && err.message, ev('seqFaultReason')]);
    ok('it is logged and warned, not shown as an error', toasts.some(t => t.k === 'warn' && /Another client's move refused: keep-out/.test(t.m)) && !errs.some(e => /^Keep-out:/.test(e)), [toasts, errs]);
    rx('ok');
    await until(() => done || err !== null, 500);
    ok("its own step then completes on its own 'ok'", done && err === null, err && err.message);
    err = null;
    const p2 = ev('seqCmd')('G1 X3').catch(e => { err = e; });
    await flush();
    echo('G1 X3');
    rx(REFUSAL);
    await until(() => err !== null, 500);
    ok("bridge, this page's own move refused: the step fails", err && /keep-out/.test(err.message), err && err.message);
    ev('seqRunning = false'); ev('seqFaultReason = null');
    await p; await p2;
    ev('useWS = false'); ev('ws = null');
  }

  fresh();
  ev('KEEPOUT.enabled = false');
  el('progTextarea').value = ['G90', 'G1 X1 F3000', 'M42 P4 S1'].join('\n');
  el('progWaitOk').checked = true;
  ev('progRun')(); await flush();
  rx('ok'); await flush();
  ok('program line 2 (the move) sent', last() === 'G1 X1 F3000', last());
  rx(REFUSAL); await flush();
  ok('the program is halted on the refusal line', ev('progRunning') === false && errs.some(e => /^Program halted: .*keep-out/.test(e)), [ev('progRunning'), errs]);
  rx('ok'); await flush(); await sleep(80);
  ok("the refused line's ok does not send the next line", last() === 'G1 X1 F3000', wire);

  fresh();
  el('progTextarea').value = ['G90', moveTo(bad.p1), 'M42 P4 S1'].join('\n');
  ev('progRun')(); await flush();
  rx('ok'); await flush(); await sleep(20);
  ok("the page's own refusal halts the program with nothing more sent", ev('progRunning') === false && JSON.stringify(wire) === JSON.stringify(['G90']), [ev('progRunning'), wire]);
  ev("KEEPOUT.enabled = false"); ev('KEEPOUT.head = HEAD');
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
