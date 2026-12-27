// Drives ui/src/run_plan.js (issue #566): the preset format, its check and the run plan. The expected
// numbers are worked out by hand; a slow count, dose by dose and stamp by stamp, checks the rest.
//
//   node run-plan.test.mjs <run_plan.js> <RMR_Controller.html> <RMR_Touch.html>
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import vm from 'vm';
import { loadUI } from './harness.mjs';

const [MODULE, ...PAGES] = process.argv.slice(2);
const here = dirname(fileURLToPath(import.meta.url));
const source = readFileSync(MODULE, 'utf8');
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const js = JSON.stringify;
const eq = (n, got, want) => ok(n, js(got) === js(want), got);

// 1 -- a plain script that can be pasted into a page
{
  const code = source.split(/\r?\n/).filter(l => !/^\s*\/\//.test(l)).join('\n');
  ok('ASCII only, and no closing script tag', !/[^\x00-\x7f]/.test(source) && !/<\/script/i.test(source) && !source.includes('<!--'));
  ok('no import, export, DOM, storage or command', !/^\s*(import|export)\b|\b(document|window|localStorage|require|fetch|sendCmd|seqCmd)\b/m.test(code));
}
const box = vm.createContext({});     // nothing in it: the module may use the language only
vm.runInContext(source + '\n;globalThis.rmrPlan = rmrPlan;', box);
const R = box.rmrPlan;

const EXAMPLE = JSON.parse(readFileSync(join(here, 'run-plan-example.json'), 'utf8'));
const copy = o => JSON.parse(js(o));
// the example with some fields changed; `sequencer`, `filter`, `purge` and `margin` are merged
function preset(changes) {
  const p = copy(EXAMPLE);
  Object.entries(changes || {}).forEach(([k, v]) => { p[k] = v && typeof v === 'object' && !Array.isArray(v) && p[k] ? Object.assign(p[k], v) : v; });
  return p;
}
const FRAMES = [['example-frame', '2']];
const MACHINE = { stackSize: 41, strokeMm: 120, frames: FRAMES };
// An invented library in the agreed format (the record of tools/mask_generator, #565, with the fields of #564)
const design = (Design, Revision, Polarity) => ({ EntryId: 'e-' + Design + Revision, Design, Number: 1, Revision, Polarity, Outlines: null, Marks: [], Contacts: [], Shift: null,
  MadeWith: [], Drawing: null, Dxf: null, DxfSha256: null, Preview: null, ToolVersion: '1', Created: '2026-11-01T10:00:00-05:00', SentToPi: null });
const mask = (Id, Design, Polarity, Slot, more) => Object.assign({ EntryId: 'e-' + Id, Id, Design, Revision: 1, Polarity, FrameName: 'example-frame', FrameVersion: '2', State: 'printed',
  Place: Slot ? 'library' : null, Slot, Note: '', CarrierId: null, InsertId: null, ToolVersion: '1', Created: '2026-11-01T10:00:00-05:00', SentToPi: null, Turned: false, Stamps: 0 }, more);
const P1 = '20261101-001-0', P2 = '20261101-002-9', P3 = '20261101-003-2', N1 = '20261101-004-1', N2 = '20261101-005-5';
const library = (masks, designs) => ({ Format: 'rmr-mask-library', FormatVersion: 1, Change: 7, Designs: designs || [design('demo-P', 1, 'P'), design('demo-N', 1, 'N')], Masks: masks, Slots: [] });
const GOOD = library([mask(P1, 'demo-P', 'P', 'B3'), mask(N1, 'demo-N', 'N', 'B4')]);
const YES = { elastomerMl: 1000, filters: 1000 };
const plan = (changes, devices, lib, machine, yes) => R.plan(preset(changes), devices === undefined ? 8 : devices, lib === undefined ? GOOD : lib, Object.assign({}, MACHINE, machine), yes === undefined ? YES : yes);
const codes = r => r.reasons.map(x => x.code);
const why = (r, code) => r.reasons.filter(x => x.code === code).map(x => x.text).join(' ');
const layersOf = list => list.map(c => c.layer);

// 2 -- the 8-device example of #566, and its variations
console.log('\n=== hand calculation ===');
{
  const none = { filter: { spares: 0 }, margin: { elastomerPct: 0 } };
  const r = plan(none);
  eq('8 devices: 1 substrate, 4 stamps per layer', [r.stamps.substrates, r.stamps.stampsPerLayer, r.stamps.extraDevices, r.stamps.emptySpots], [1, [4], 0, 0]);
  eq('120 filters without spares', [r.filters.used, r.filters.total], [120, 120]);
  eq('126 filters with 6 spares, 1260 mL of suspension', [plan().filters.total, plan().filters.cntMl], [126, 1260]);
  for (const [stack, want] of [[41, [10, 20]], [40, [10, 20]], [32, [8, 16, 24]], [120, []], [119, [29]]]) {
    eq(`stack of ${stack}: refill after ${want.join(', ') || 'no layer'}`, layersOf(plan(none, 8, GOOD, { stackSize: stack }).filters.refills), want);
  }
  const bare = plan(Object.assign({}, none, { purge: { each: 'start', primeMl: 0 }, sequencer: { syrPurgeVol: 0 } })).elastomer.ways[0];
  eq('31 x 5 mL: 155 mL, a second syringe after layer 30', [bare.ml, bare.changes], [155, [{ substrate: 1, layer: 30 }]]);
  ok('which is 123.35 mm of travel', Math.abs(bare.mm - 123.349) < 1e-6, bare.mm);
  const start = plan(Object.assign({}, none, { purge: { each: 'start' } })).elastomer.ways[0];
  eq('prime 1 and purge 2 per syringe: 161 mL, change after layer 29', [start.ml, layersOf(start.changes)], [161, [29]]);
  const each = plan(none).elastomer.ways[0];
  eq('and 2 mL before every other dose: 219 mL, change after layer 21', [each.ml, layersOf(each.changes), each.syringes.map(s => s.ml)], [219, [21], [148, 71]]);
  eq('the 10 % margin is prepared, not pushed', [plan().elastomer.ways[0].ml, plan().prepareMl], [219, 240.9]);
  const seven = plan(none, 7);
  eq('7 devices: 4 stamps per layer, 1 device more', [seven.stamps.stampsPerLayerTotal, seven.stamps.extraDevices, seven.stamps.emptySpots], [4, 1, 0]);
  const nine = plan(none, 9);
  eq('9 devices: 2 substrates, 5 stamps per layer, 150 filters', [nine.stamps.substrates, nine.stamps.stampsPerLayer, nine.stamps.stampsPerLayerTotal, nine.filters.used], [2, [4, 1], 5, 150]);
  eq('   1 device more, 3 spots empty', [nine.stamps.extraDevices, nine.stamps.emptySpots], [1, 3]);
  eq('   the stack that made layers 21 to 30 still holds 1; it is refilled once in 30 single stamps', nine.filters.refills,
    [{ substrate: 1, layer: 10, afterStamp: null }, { substrate: 1, layer: 20, afterStamp: null }, { substrate: 2, layer: 1, afterStamp: null }]);
  ok('   the elastomer follows the substrates, not the devices', plan(none, 5).prepareMl === plan(none, 8).prepareMl && nine.elastomer.doses === 62, nine.elastomer.doses);
  eq('a refill between two substrates is named after the last layer of the first', plan(none, 16, GOOD, { stackSize: 120 }).filters.refills, [{ substrate: 1, layer: 30, afterStamp: null }]);
}

// 3 -- against a slow count
console.log('\n=== against a count, stamp by stamp and dose by dose ===');
{
  let seed = 566, bad = null, inside = 0, compared = 0;
  const rnd = n => { seed = (seed * 1103515245 + 12345) % 2147483648; return Math.floor(seed / 65536) % n; };
  for (let t = 0; compared < 1500 && !bad; t++) {
    const layers = 2 + rnd(40), perMask = 1 + rnd(3), spots = 1 + rnd(6), devices = 1 + rnd(40), stack = 1 + rnd(45);
    const dose = 1 + rnd(12) / 2, purge = rnd(5) / 2, prime = rnd(4) / 2, way = rnd(2) ? 'layer' : 'start', stroke = 20 + rnd(110);
    if (way === 'layer' && !purge) continue;
    compared++;
    const p = preset({ targetLayers: layers, electrodeLayers: null, devicesPerMask: perMask, spots: Array.from({ length: spots }, (_, i) => ({ x: i, y: 0 })), dispenseMl: dose,
      purge: { each: way, primeMl: prime }, sequencer: { syrVol: dose, syrPurgeVol: purge, syrMaxDose: 0, syrStroke: 0 } });
    const r = R.plan(p, devices, GOOD, { stackSize: stack, strokeMm: stroke, frames: FRAMES }, YES);
    // stamps: hand out one mask of devices at a time
    const per = []; let left = devices;
    while (left > 0) { let n = 0; while (n < spots && left > 0) { n++; left -= perMask; } per.push(n); }
    // refills: before a layer that the rest of the stack cannot finish; inside a layer only when a full stack cannot
    const refills = []; let have = stack, last = null;
    per.forEach((n, s) => { for (let k = 1; k < layers; k++) {
      if (n <= stack && have < n) { refills.push([last[0], last[1], null]); have = stack; }
      for (let i = 0; i < n; i++) { if (!have) { refills.push(i ? [s + 1, k, i] : [last[0], last[1], null]); have = stack; if (i) inside++; } have--; }
      last = [s + 1, k];
    } });
    // elastomer: push dose after dose, new syringe when the next one does not fit
    const changes = []; let ml = 0, inSyringe = null;
    for (let s = 1; s <= per.length; s++) for (let k = 1; k <= layers; k++) {
      let next = dose + (way === 'layer' ? purge : 0);
      if (inSyringe === null || (inSyringe + next) * 0.7958 > stroke - 0.02) {
        if (inSyringe !== null) changes.push(k > 1 ? [s, k - 1] : [s - 1, layers]);
        inSyringe = 0; next = prime + purge + dose;
      }
      inSyringe += next; ml += next;
    }
    const w = r.elastomer.ways[0];
    if (js(r.stamps.stampsPerLayer) !== js(per) || r.filters.used !== per.reduce((a, b) => a + b, 0) * (layers - 1) ||
        js(r.filters.refills.map(c => [c.substrate, c.layer, c.afterStamp])) !== js(refills) || js(w.changes.map(c => [c.substrate, c.layer])) !== js(changes) || Math.abs(w.ml - ml) > 1e-6) {
      bad = { t, layers, perMask, spots, devices, stack, dose, purge, prime, way, stroke, got: [r.stamps.stampsPerLayer, r.filters.refills, w], want: [per, refills, changes, ml] };
    }
  }
  ok('1500 random runs agree', !bad && compared === 1500, bad);
  ok('   and refills inside a layer were among them', inside > 100, inside);
}
{
  const r = plan({}, 8, GOOD, { stackSize: 3 });
  ok('one layer larger than the stack: said, and refilled inside the layer', r.notices.some(n => /needs 4 filters, more than a full stack of 3/.test(n)) && r.filters.refills[0].afterStamp === 3, r.filters.refills[0]);
}

// 4 -- purge, prime and stroke
console.log('\n=== purge, prime and stroke ===');
{
  const r = plan({ purge: { each: null }, margin: { elastomerPct: 0 } });
  eq('purge not set: both volumes, no choice made', [r.elastomer.each, r.elastomer.ways.map(w => [w.each, w.ml])], [null, [['start', 161], ['layer', 219]]]);
  ok('   the plan says so, and names both in its sentences', r.notSet.includes('When to purge') && r.lines.some(l => /once per syringe: prepare 161 mL/.test(l)) && r.lines.some(l => /before every dose: prepare 219 mL/.test(l)), r.lines);
  ok('   the smaller volume does not confirm it, the larger one does', codes(plan({ purge: { each: null }, margin: { elastomerPct: 0 } }, 8, GOOD, {}, { elastomerMl: 218, filters: 126 })).includes('elastomer') &&
    plan({ purge: { each: null }, margin: { elastomerPct: 0 } }, 8, GOOD, {}, { elastomerMl: 219, filters: 126 }).canStart);
  ok('"start" with a cure longer than the idle limit is pointed out', plan({ purge: { each: 'start' } }).notices.some(n => /530 s.*300 s/.test(n)) && !plan().notices.some(n => /idle limit/.test(n)));
  const press = plan({ purge: { each: 'start', primeMl: null }, margin: { elastomerPct: 0 } });
  ok('no prime volume: one press is counted, and said', press.elastomer.primeMl === 0.5 && press.notices.some(n => /0.5 mL per syringe, one press/.test(n)) && press.notSet.includes('The volume to prime one syringe'), press.notices);
  eq('the shorter of the two strokes counts', [plan({}, 8, GOOD, { strokeMm: 100 }).elastomer.strokeMm, plan({}, 8, GOOD, { strokeMm: 200 }).elastomer.strokeMm, plan({}, 8, GOOD, { strokeMm: undefined }).elastomer.strokeMm], [100, 120, 120]);
  const open = plan({ sequencer: { syrStroke: 0 } }, 8, GOOD, { strokeMm: undefined });
  ok('no stroke at all: not checked, never "fits"', open.notices.some(n => /not checked: the barrel stroke is not set/.test(n)) && open.lines.some(l => /number of syringes is not known/.test(l)) && !open.lines.some(l => /One syringe is enough/.test(l)), open.lines);
  ok('the machine\'s stroke not known: said', plan({}, 8, GOOD, { strokeMm: undefined }).notices.some(n => /machine's own stroke is not known/.test(n)) && !plan().notices.some(n => /own stroke/.test(n)));
  ok('no dispense volume in the sequencer settings: said', plan({ sequencer: { syrVol: null } }).notices.some(n => /have no dispense volume/.test(n)));
  ok('no prime volume anywhere: counted as 0, and said', plan({ purge: { primeMl: null }, sequencer: { syrPrimeVol: null } }).notices.some(n => /prime is counted as 0 mL, because/.test(n)));
  ok('the retract is mentioned only when there is one', plan().notices.some(n => /retract/.test(n)) && !plan({ sequencer: { syrPull: 0 } }).notices.some(n => /retract/.test(n)));
  eq('speed, spin time and cure that differ from the sequencer are pointed out', plan({ rpm: 900, holdS: 40, cureS: 400 }).notices.filter(n => /sequencer settings say/.test(n)).length, 3);
  ok('an unknown stack size is pointed out', plan({}, 8, GOOD, { stackSize: undefined }).notices.some(n => /size is not known/.test(n)));
  // two doses that would end exactly at the end of the stroke: the page's rounded reading could refuse the second one
  eq('nothing is planned to the last hundredth of the stroke', plan({ targetLayers: 2, electrodeLayers: 1, purge: { each: 'start', primeMl: 0 }, sequencer: { calMm: 1, syrPurgeVol: 0, syrMaxDose: 0 } }, 1, GOOD, { strokeMm: 10 }).elastomer.ways[0].changes.length, 1);
  ok('the sequencer\'s dose counts, and a different spec is pointed out', plan({ dispenseMl: 4 }).elastomer.doseMl === 5 && plan({ dispenseMl: 4 }).notices.some(n => /dose is 4 mL.*say 5 mL/.test(n)));
  ok('a calibration over several mL is divided out', plan({ sequencer: { calMm: 7.958, calMl: 10 } }).prepareMl === 240.9 && Math.abs(plan({ sequencer: { calMm: 7.958, calMl: 10 } }).elastomer.mmPerMl - 0.7958) < 1e-12);
  ok('no purge volume: counted as 0, and said', plan({ purge: { each: 'start' }, sequencer: { syrPurgeVol: null } }).notices.some(n => /purge is counted as 0 mL/.test(n)) && !plan().notices.some(n => /counted as 0 mL/.test(n)));
  ok('no spots: the elastomer is for one substrate, and said', plan({ spots: null }).elastomer.doses === 31 && plan({ spots: null }).notices.some(n => /for one substrate/.test(n)));
  ok('input values that are text are read as numbers', plan({ sequencer: { syrVol: '5', calMm: '0.7958', calMl: '1' } }).prepareMl === 240.9);
}

// 5 -- masks
console.log('\n=== masks ===');
{
  const status = (lib, machine, changes) => { const m = plan(changes, 8, lib, machine).masks[0]; return [m.status, m.id, m.slot]; };
  eq('loaded, with its slot', plan().masks.map(m => [m.design, m.status, m.id, m.slot, m.stamps]), [['demo-P', 'loaded', P1, 'B3', 60], ['demo-N', 'loaded', N1, 'B4', 60]]);
  const n = mask(N1, 'demo-N', 'N', 'B4');
  // a retired mask still lies in a slot
  const retired = library([mask(P1, 'demo-P', 'P', 'B3', { State: 'retired' }), mask(P2, 'demo-P', 'P', 'A1', { Stamps: 90 }), n]);
  eq('a retired mask in slot B3 does not count, the good one in A1 does', status(retired), ['loaded', P2, 'A1']);
  ok('   and the run can start', plan({}, 8, retired).canStart, plan({}, 8, retired).reasons);
  const only = plan({}, 8, library([mask(P1, 'demo-P', 'P', 'B3', { State: 'retired' }), n]));
  ok('only the retired one: not usable, with the reason', only.masks[0].status === 'notUsable' && /It is retired/.test(why(only, 'mask')) && !only.canStart, only.reasons);
  const two = plan({}, 8, library([mask(P1, 'demo-P', 'P', 'B3', { Stamps: 50 }), mask(P2, 'demo-P', 'P', 'A1', { Stamps: 20 }), n])).masks[0];
  eq('two good ones: fewer stamps first, the other is the spare', [two.id, two.spares.map(s => s.id)], [P2, [P1]]);
  ok('   and its sentence names the spare', /mask 20261101-002-9 in slot A1\. Spare: 20261101-001-0 in slot B3/.test(two.text), two.text);
  for (const [name, more, want, text] of [
    ['not printed yet', { State: 'designed' }, 'notUsable', /not marked as printed/], ['void', { State: 'void' }, 'notUsable', /print failed/],
    ['a state that is not known', { State: 'lost' }, 'notUsable', /state is not known/],
    ['turned', { Turned: true }, 'notUsable', /turned/], ['another frame version', { FrameVersion: '1' }, 'notUsable', /version 1\) does not fit/],
    ['another frame', { FrameName: 'other' }, 'notUsable', /does not fit/],
    ['refused by the library\'s service', { NotUsable: ['Its slot, B3, is not in the machine\'s settings.'] }, 'notUsable', /not in the machine/],
    ['refused in one sentence instead of a list', { NotUsable: 'Not there.' }, 'notUsable', /Not there/],
    ['without an ID', { Id: null }, 'notUsable', /no ID/], ['with another polarity than its design', { Polarity: 'N' }, 'notUsable', /says N, but the design is P/],
    ['on the fork', { Place: 'fork', Slot: null }, 'notLoaded', /on the fork/], ['on the head', { Place: 'head', Slot: null }, 'notLoaded', /on the head/],
    ['out of the machine', { Place: 'out', Slot: null }, 'notLoaded', /out of the machine/], ['nowhere in the records', { Place: null, Slot: null }, 'notLoaded', /do not say where/],
    ['in the library without a slot', { Slot: null }, 'notLoaded', /slot is not recorded/]]) {
    const r = plan({}, 8, library([mask(P1, 'demo-P', 'P', 'B3', more), n]));
    ok(`${name}: ${want}, and the run is refused`, r.masks[0].status === want && text.test(why(r, 'mask')) && js(codes(r)) === '["mask"]', [r.masks[0].status, r.reasons]);
  }
  const gone = plan({}, 8, library([n]));
  ok('taken out of the library: not made yet, named, refused', gone.masks[0].status === 'notMade' && /demo-P r1: not made yet\. The design is in the library/.test(why(gone, 'mask')) && !gone.canStart, gone.reasons);
  ok('an unknown design says so', /does not know this design/.test(why(plan({}, 8, library([n], [design('demo-N', 1, 'N')])), 'mask')));
  ok('both missing: both named', plan({}, 8, library([])).reasons.filter(x => x.code === 'mask').length === 2);
  const newer = library([mask(P1, 'demo-P', 'P', 'B3', { Revision: 2 }), n], [design('demo-P', 1, 'P'), design('demo-P', 2, 'P'), design('demo-N', 1, 'N')]);
  ok('a mask of a newer revision does not count, and the notice names it', plan({}, 8, newer).masks[0].status === 'notMade' && plan({}, 8, newer).notices.some(t => /demo-P has a newer revision, r2/.test(t)), plan({}, 8, newer).notices);
  const clash = plan({}, 8, library([mask(P1, 'demo-P', 'P', 'B3'), mask(P3, 'demo-P2', 'P', 'b3', { State: 'retired' }), n]));
  ok('two masks recorded in one slot: neither is trusted', clash.masks[0].status === 'notUsable' && /more than one mask in slot B3/.test(why(clash, 'mask')), clash.reasons);
  const twin = plan({}, 8, library([mask(P1, 'demo-P', 'P', 'B3'), mask(P1, 'demo-P', 'P', 'C1'), n]));
  ok('one ID recorded twice is not its own spare', twin.masks[0].status === 'notUsable' && /more than once/.test(why(twin, 'mask')), twin.reasons);
  eq('names that differ in case are the same design', status(library([mask(P1, 'Demo-P', 'P', 'B3'), n])), ['loaded', P1, 'B3']);
  const wrong = plan({ maskOrder: [{ design: 'demo-P', revision: 1, polarity: 'N' }, { design: 'demo-N', revision: 1 }] });
  ok('the preset has the polarity wrong: refused', js(codes(wrong)) === '["polarity"]' && wrong.electrodes[0].polarity === 'P', wrong.reasons);

  const none = plan({}, 8, null);
  ok('no library: "not checked", never "missing"', none.masks.every(m => m.status === 'notChecked' && /not checked/.test(m.text)) && !/not made|missing|not loaded/.test(js(none)), none.masks);
  eq('   the run waits until the operator confirms the masks', [codes(none), plan({}, 8, null, {}, Object.assign({ masks: true }, YES)).canStart], [['masksNotChecked'], true]);
  ok('a library that cannot be read, or of another version, is not checked either', [{}, [], 'x', Object.assign(copy(GOOD), { FormatVersion: 2 }), Object.assign(copy(GOOD), { Format: 'other' })].every(l => plan({}, 8, l).masks[0].status === 'notChecked' && !plan({}, 8, l).canStart));
  const state = copy(GOOD); delete state.Format; delete state.FormatVersion;
  ok('the state that the library\'s service sends has no format line and is read', plan({}, 8, state).canStart);
  ok('frames that fit not known: the operator confirms', js(codes(plan({}, 8, GOOD, { frames: undefined }))) === '["masksNotChecked"]' && plan({}, 8, GOOD, { frames: undefined }, Object.assign({ masks: true }, YES)).canStart);
  ok('   unless the library\'s service sends its own list', plan({}, 8, Object.assign(copy(GOOD), { Frames: FRAMES }), { frames: undefined }).canStart && plan({}, 8, Object.assign(copy(GOOD), { Frames: [] }), { frames: undefined }).masks[0].status === 'notUsable');
  ok('no frame fits: nothing is loaded', plan({}, 8, GOOD, { frames: [] }).masks.every(m => m.status === 'notUsable'));
}

// 6 -- the electrode order
console.log('\n=== electrode order ===');
{
  const four = { maskOrder: [['a-P', 'P'], ['a-N', 'N'], ['b-P2', 'P'], ['b-N2', 'N']].map(([d, polarity]) => ({ design: d, revision: 3, polarity })) };
  const r = plan(four, 8, null);
  eq('four designs repeat over 30 layers', [r.electrodes.length, r.electrodes.slice(3, 6).map(e => e.design), r.masks.map(m => m.layers)], [30, ['b-N2', 'a-P', 'a-N'], [8, 8, 7, 7]]);
  eq('without an order: today\'s rule', [1, 2, 3].map(k => R.electrode({}, k).polarity).concat([1, 2].map(k => R.electrode({ firstElectrode: 'N' }, k).polarity)), ['P', 'N', 'P', 'N', 'P']);
  eq('the polarity comes from the library, else from the preset, else it stays open', [
    R.electrode({ maskOrder: [{ design: 'demo-N', revision: 1 }] }, 1, GOOD).polarity, R.electrode({ maskOrder: [{ design: 'x', revision: 1, polarity: 'N' }] }, 1, null).polarity,
    R.electrode({ maskOrder: [{ design: 'demo-N', revision: 1 }] }, 1, null).polarity], ['N', 'N', null]);
  ok('   and the plan says that it is open', plan({ maskOrder: [{ design: 'demo-P', revision: 1 }] }, 8, null).notSet.includes('The polarity of demo-P r1'));
  eq('without a design record, the mask\'s own record tells it', R.electrode({ maskOrder: [{ design: 'demo-N', revision: 1 }] }, 1, library([mask(N1, 'demo-N', 'N', 'B4')], [])).polarity, 'N');
  eq('a layer that cannot be, or no preset: null', [R.electrode(EXAMPLE, 0), R.electrode(EXAMPLE, null), R.electrode(EXAMPLE, 1.5), R.electrode(null, 1)], [null, null, null, null]);
  ok('two of the same polarity in a row are pointed out', plan({ maskOrder: [{ design: 'demo-P', revision: 1 }] }).notices.some(t => /1 and 2 are both P/.test(t)));
  const stamping = (order, side) => plan({ maskOrder: order.map(design => ({ design, revision: 1 })), sequencer: { 'enable.stamp': true, stampSide: side } }).notices.some(t => /alternates left and right/.test(t));
  ok('a Stamp block that alternates, with an order that does not, is pointed out', stamping(['demo-P'], 'alt') && !stamping(['demo-P'], 'left') && !stamping(['demo-P', 'demo-N'], 'alt'));
  ok('an order that starts against firstElectrode is pointed out', plan({ firstElectrode: 'N' }).notices.some(t => /starts with P.*first electrode is N/.test(t)));
  const shortRun = plan({ targetLayers: 2, electrodeLayers: 1 });
  ok('a design that no layer uses is not asked for', shortRun.masks.length === 1 && shortRun.notices.some(t => /2 entries, but there are only 1 electrode layer\b/.test(t)), shortRun.notices);
  eq('electrode layers default to one less than the dielectric layers', plan({ electrodeLayers: null }).electrodeLayers, 30);
}

// 6b -- a spot is a press place and a chuck turn (the values are those of a calculated layout for an invented stencil)
console.log('\n=== stamp spots by press place and chuck turn ===');
const SEVEN = [[0, 0, 30, 0, 0], [45, 42, 0, 45, 42], [45, 42, 60, 58.87, -17.97], [45, 42, 120, 13.87, -59.97], [45, 42, 180, -45, -42], [45, 42, 240, -58.87, 17.97], [45, 42, 300, -13.87, 59.97]];
{
  SEVEN.forEach(([px, py, turn, x, y], i) => eq(`spot ${i + 1}: ${px}, ${py} turned by ${turn}`, R.spot(px, py, turn), { x, y, pressX: px, pressY: py, chuckTurn: turn }));
  ok('no place is -0', [R.spot(0, 0, 180), R.spot(0, 5, 180), R.spot(5, 0, 90)].every(q => !Object.is(q.x, -0) && !Object.is(q.y, -0)));
  const spots = SEVEN.map(q => R.spot(q[0], q[1], q[2])), many = { spots, filter: { spares: 0 } }, turned = /cannot turn the chuck or change the press place/;
  eq('such spots pass the check', R.check(preset(many)), []);
  const r = plan(many, 14);
  eq('7 stamps make 14 devices, on one substrate', [r.stamps.stampsPerLayer, r.stamps.devicesMade, r.stamps.extraDevices, r.stamps.emptySpots], [[7], 14, 0, 0]);
  eq('30 electrode layers: 210 filters, refills after 5, 10, 15, 20 and 25', [r.filters.total, layersOf(r.filters.refills)], [210, [5, 10, 15, 20, 25]]);
  ok('the plan says that the sequencer cannot turn the chuck, and stops nothing', r.notices.filter(n => turned.test(n)).length === 1 && r.canStart, r.notices);
  ok('one press place without a turn: no such notice', !plan({ spots: [R.spot(10, 0, 0)] }, 2).notices.some(n => turned.test(n)) && !plan({ spots: [{ x: 10, y: 0 }] }, 2).notices.some(n => turned.test(n)));
  ok('a turn alone, or a second press place alone, is enough for it', plan({ spots: [R.spot(10, 0, 90)] }, 2).notices.some(n => turned.test(n)) && plan({ spots: [R.spot(10, 0, 0), R.spot(-10, 0, 0)] }, 4).notices.some(n => turned.test(n)));
  const fault = q => R.check(preset({ spots: [q] })).join(' ');
  for (const [name, q, text] of [
    ['one of the three fields missing', { x: 10, y: 0, pressX: 10, pressY: 0 }, /all three of pressX, pressY and chuckTurn/], ['one of them null', { x: 10, y: 0, pressX: 10, pressY: 0, chuckTurn: null }, /all three/],
    ['a press place as text', { x: 10, y: 0, pressX: '10', pressY: 0, chuckTurn: 0 }, /press place in mm/], ['a turn of 360', Object.assign(R.spot(10, 0, 0), { chuckTurn: 360 }), /from 0 to below 360 degrees, not 360/],
    ['a turn below 0', Object.assign(R.spot(10, 0, 0), { chuckTurn: -1 }), /below 360/], ['x and y that do not fit', { x: 10, y: 0.06, pressX: 10, pressY: 0, chuckTurn: 0 }, /give 10, 0\./],
    ['a center outside the substrate', { x: 0, y: 101.7 }, /101\.7 mm from the center\. The substrate ends at 101\.6 mm/], ['the same, by press place', R.spot(80, 70, 45), /The substrate ends/]]) ok(`${name}: refused`, text.test(fault(q)), fault(q));
  eq('within 0.05 it fits, and so does a center on the edge', [fault({ x: 10, y: 0.05, pressX: 10, pressY: 0, chuckTurn: 0 }), fault({ x: 101.6, y: 0 })], ['', '']);
  ok('the largest substrate is 8 in', R.SUBSTRATE_MAX_MM === 203.2);
  eq('a preset with x and y only gives the plan that it gave before', [plan().stamps.stampsPerLayer, plan().filters.total, plan().prepareMl, R.check(EXAMPLE)], [[4], 126, 240.9, []]);
}

// 7 -- may the run start
console.log('\n=== start ===');
{
  const all = plan();
  ok('everything there and confirmed: it can start', all.canStart && all.reasons.length === 0 && all.notSet.length === 0, [all.reasons, all.notSet]);
  eq('nothing confirmed: elastomer and filters', codes(plan({}, 8, GOOD, {}, null)), ['filters', 'elastomer']);
  eq('the exact amounts are enough', plan({}, 8, GOOD, {}, { elastomerMl: 240.9, filters: 126 }).canStart, true);
  eq('too few filters alone, and too little elastomer alone', [codes(plan({}, 8, GOOD, {}, { elastomerMl: 240.9, filters: 125 })), codes(plan({}, 8, GOOD, {}, { elastomerMl: 240.8, filters: 126 }))], [['filters'], ['elastomer']]);
  eq('an answer for 8 devices does not cover 9', codes(plan({}, 9, GOOD, {}, { elastomerMl: 240.9, filters: 126 })), ['filters', 'elastomer']);
  eq('"true" is no amount', codes(plan({}, 8, GOOD, {}, { elastomerMl: true, filters: true })), ['filters', 'elastomer']);
  ok('the confirmation names the amounts', /126 filters are ready/.test(why(plan({}, 8, GOOD, {}, null), 'filters')) && /240.9 mL/.test(why(plan({}, 8, GOOD, {}, null), 'elastomer')));
  for (const d of [0, -1, 2.5, 'x', '', null, NaN, Infinity, 1001]) ok(`${js(d)} (${String(d)}) devices: refused`, codes(plan({}, d))[0] === 'devices');
  ok('the number as text from an input is fine', plan({}, '8').canStart);
  const big = plan({ dispenseMl: 200, sequencer: { syrVol: 200, syrMaxDose: 0 } });
  ok('a dose larger than the syringe: refused', js(codes(big)) === '["syringe"]' && big.prepareMl === null, big.reasons);
  eq('a failed check alone, a wrong number of devices alone', [codes(plan({ revision: 0 })), codes(plan({}, 0))], [['check'], ['devices']]);
  eq('no layer count, no dose: refused, each on its own', [codes(plan({ targetLayers: 0 })), codes(plan({ dispenseMl: 0, sequencer: { syrVol: null } }))], [['layers'], ['dose']]);
  // the masks are checked also when the layers are not known
  for (const lib of [null, library([])]) ok('   and the masks of a preset without a layer count are still checked', plan({ targetLayers: null, electrodeLayers: null }, 8, lib).masks.length === 2 &&
    codes(plan({ targetLayers: null, electrodeLayers: null }, 8, lib)).includes(lib ? 'mask' : 'masksNotChecked'));
  ok('no devices per mask: one filter per electrode layer and the spares are the least', js(codes(plan({ devicesPerMask: null }, 8, GOOD, {}, { elastomerMl: 1000, filters: 35 }))) === '["filters"]' &&
    plan({ devicesPerMask: null }, 8, GOOD, {}, { elastomerMl: 1000, filters: 36 }).canStart && /at least 36/.test(why(plan({ devicesPerMask: null }, 8, GOOD, {}, null), 'filters')));
  const spotless = plan({ spots: null }, 100, GOOD, {}, null);
  ok('no spots: the filters are still counted, and the elastomer is asked for every substrate', spotless.filters.total === 1506 && spotless.filters.refills === null && /for every substrate/.test(why(spotless, 'elastomer')), spotless.reasons);
  for (const [name, more] of [['a move is blocked', { Blocked: 'Say first where mask x is.' }], ['a relearn is running', { Relearn: { State: 'running' } }], ['a relearn is stopping', { Relearn: { State: 'stopping' } }]]) {
    eq(`${name} in the library's service: refused`, codes(plan({}, 8, Object.assign(copy(GOOD), more))), ['library']);
  }
  ok('   a finished relearn and no block do not hinder', plan({}, 8, Object.assign(copy(GOOD), { Blocked: '', Relearn: { State: 'done' } })).canStart);
  const failed = plan({ devicesPerMask: 0 });
  ok('a preset that fails its check: refused, and no number is made up', codes(failed).includes('check') && failed.stamps === null && failed.filters === null, failed.reasons);
  ok('three faults at once: three reasons', js(codes(plan({ devicesPerMask: 0 }, 'x', library([mask(N1, 'demo-N', 'N', 'B4')])))) === '["check","devices","mask"]');
  ok('no preset at all is refused, not a crash', [null, undefined, 5, 'x', []].every(p => !R.plan(p, 8, GOOD, MACHINE, YES).canStart) && !R.plan(preset(), 8).canStart);
}

// what the operator reads, word for word
console.log('\n=== sentences ===');
eq('the example', plan().lines, ['1 substrate, 4 stamps per electrode layer.', 'Mask demo-P r1: loaded, mask 20261101-001-0 in slot B3.', 'Mask demo-N r1: loaded, mask 20261101-004-1 in slot B4.',
  'Filters: 126 (120 and 6 spares). CNT suspension: 1260 mL.', 'Refill the cartridge stack after electrode layer 10, electrode layer 20.', 'Elastomer: prepare 240.9 mL. 2 syringes, change after layer 21.']);
eq('9 devices, 2 layers, no spare count, no library', plan({ targetLayers: 2, electrodeLayers: 1, filter: { spares: null, volumeMl: null } }, 9, null, { stackSize: 3 }).lines, ['2 substrates, 5 stamps per electrode layer over all of them.',
  '1 device more than asked for.', '3 stamp spots stay empty.', 'Mask demo-P r1: not checked. There is no mask library here.', 'Filters: 5.',
  'Refill the cartridge stack after stamp 3 of electrode layer 1 of substrate 1.', 'Elastomer: prepare 31.9 mL. One syringe is enough.', 'The volume per filter: not set.', 'The number of spare filters: not set.']);

// 8 -- the check
console.log('\n=== check ===');
{
  eq('the example preset is fine', R.check(EXAMPLE), []);
  const bad = R.check(preset({ name: ' ', revision: 0, targetLayers: 2.5, devicesPerMask: 'two', firstElectrode: 'X', maskOrder: [{ design: '', revision: '1' }, 5], spots: [{ x: 1, y: 2 }, { x: 1, y: 2 }, { x: '3', y: 1 }],
    purge: { each: 'always' }, filter: { spares: -1 }, margin: { elastomerPct: -5 }, sequencer: { calMm: 0 } }));
  ok('every problem is listed, not only the first', bad.length === 14, bad);
  for (const [name, change, want] of [
    ['more electrodes than layers', { electrodeLayers: 32 }, /32 electrode layers but only 31/], ['a purge before every dose of 0 mL', { sequencer: { syrPurgeVol: 0 } }, /purge volume is 0/],
    ['a purge before every dose without a volume', { sequencer: { syrPurgeVol: null } }, /purge volume is not set/],
    ['a sequencer that doses 0', { sequencer: { syrVol: 0 } }, /syrVol\) must be a number above 0/], ['a retract above the sequencer\'s limit', { sequencer: { syrPull: 3, syrMaxRetract: 2 } }, /2.39 mm of plunger.*more than 2 mm/],
    ['one design as P and as N', { maskOrder: [{ design: 'a', revision: 1, polarity: 'P' }, { design: 'A', revision: 1, polarity: 'N' }] }, /another polarity/],
    ['a dose above the sequencer\'s limit', { sequencer: { syrVol: 6 } }, /4.77 mm of plunger.*4.18/], ['a list where a group belongs', { filter: [1] }, /filter must be a group/],
    ['a polarity that is not P or N', { maskOrder: [{ design: 'a', revision: 1, polarity: 'p' }] }, /must be P or N/], ['an order that is no list', { maskOrder: 'demo-P' }, /must be a list/],
    ['spots that are no list', { spots: 4 }, /spots must be a list/], ['a yes where a number belongs', { devicesPerMask: true }, /devices per mask must be a whole number/]]) {
    const c = R.check(preset(change));
    ok(name, c.length === 1 && want.test(c[0]), c);
  }
  ok('a later format, another format and no preset are refused', /version 2/.test(R.check(preset({ formatVersion: 2 }))[0]) && /not a device preset/.test(R.check(preset({ format: 'x' }))[0]) && /not a device preset/.test(R.check(null)[0]));
}

// 9 -- revisions and the copy a run keeps
console.log('\n=== revisions ===');
{
  const p = preset(), f = R.freeze(p);
  p.spots[0].x = 99; p.sequencer.syrVol = 1;
  ok('the run\'s copy does not follow a later edit', f.spots[0].x === 40 && f.sequencer.syrVol === 5);
  let threw = false;
  try { vm.runInContext('"use strict"; (o => { o.spots[0].x = 1; })', box)(f); } catch (e) { threw = true; }
  ok('   and cannot be changed itself', threw && f.spots[0].x === 40);
  ok('   it still gives a plan', R.plan(f, 8, GOOD, MACHINE, YES).canStart);
  const next = R.revise(f, { targetLayers: 21 });
  eq('a changed preset is the next revision, the old one stays', [next.revision, next.targetLayers, f.revision, f.targetLayers], [2, 21, 1, 31]);
  eq('a save without a change keeps the revision, whatever the order of its fields', R.revise(f, { purge: { primeMl: 1, each: 'layer' } }).revision, 1);
  eq('no preset: no revision', R.revise(null, {}), null);
  eq('unknown fields are kept', R.load(Object.assign(preset(), { later: { a: 1 } })).later, { a: 1 });
}

// 10 -- the presets that are in the pages today
for (const page of PAGES) {
  console.log(`\n=== today's presets: ${page.split(/[\\/]/).pop()} ===`);
  const { ev } = loadUI(page);
  const old = JSON.parse(ev("localStorage.getItem('rmr.runlog.presets')"));
  const names = Object.keys(old || {});
  eq('there are two', names.length, 2);
  for (const name of names) {
    const p = R.load(old[name], name), r = R.plan(p, 1, null, { stackSize: 41 }, { elastomerMl: 1000, filters: 30 });
    ok(`${JSON.stringify(name)}: every field keeps its value`, Object.keys(old[name]).every(k => js(p[k]) === js(old[name][k])) && p.name === name && p.revision === 1 && p.maskOrder === null);
    eq('   passes the check, loaded or as it is stored', [R.check(p), R.check(old[name])], [[], []]);
    ok('   the plan says "not set" for masks, devices and spots, and makes up no number', ['The masks', 'The number of devices per mask', 'The stamp spots', 'When to purge'].every(t => r.notSet.includes(t)) && r.lines.includes('The masks: not set.') && r.stamps === null && r.filters === null && r.masks.length === 0, r.notSet);
    ok('   P and N alternate as today', r.electrodes.length === 30 && r.electrodes[0].polarity === 'P' && r.electrodes[1].polarity === 'N');
    ok('   it can start once elastomer and filters are confirmed, and not before', r.canStart && js(codes(R.plan(p, 1, null, {}, null))) === '["filters","elastomer"]', r.reasons);
  }
  // 31 x 5 mL, one press of 0.5 mL and a purge of 2 mL per syringe: 29 doses in the first one, 155 + 2 x 2.5 mL
  const big = R.plan(R.load(old[names.find(n => /150 mL/.test(n))]), 1, null, {}, null).elastomer.ways;
  eq('the 150 mL preset: 160 mL and a change after layer 29, or 218 mL and after 21', big.map(w => [w.ml, layersOf(w.changes)]), [[160, [29]], [218, [21]]]);
  // the sequencer ids that the module reads are inputs of the page
  const ids = [...source.matchAll(/seq\(p\)\.(\w+)/g)].map(m => m[1]), html = readFileSync(page, 'utf8'), input = id => html.includes(`id="${id}"`) || html.includes(`type="radio" name="${id}"`);
  ok('every sequencer id the module reads is an input of the page', ids.length > 10 && ids.every(input), ids.filter(id => !input(id)));
  ok('the page has no other rmrPlan', !/\b(const|let|var|function)\s+rmrPlan\b/.test(html) || html.includes('RMR-RUNPLAN:BEGIN'));
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
