// The Run Log of a device that was set up by hand from the Plan tab (issue #566), in both pages: its P and N order comes
// from the copy of the preset in it, everywhere, also in the first drawing after a page load. Every other device keeps the
// old rule. The presets are invented.
//
//   node ui/tests/runlog-preset.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const EXAMPLE = JSON.parse(readFileSync(join(here, 'run-plan-example.json'), 'utf8'));
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const same = (n, a, b) => ok(n, JSON.stringify(a) === JSON.stringify(b), a);
const PPN = [['demo-P', 'P'], ['wide-P', 'P'], ['demo-N', 'N']].map(([design, polarity]) => ({ design, revision: 1, polarity }));
const old = { id: 'OLD-1', material: 'test', thicknessUm: 70, targetLayers: 6, rpm: 1000, holdS: 50, cureS: 30, dispenseMl: 5, firstElectrode: 'N' };

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const { ctx, ev, el, els } = loadUI(FILE), log = ev('rmrLog'), R = ev('rmrPlan'), gcode = ev('globalThis.__gcode = []');
  ev('globalThis.__refreshed = 0; homeAllToggle = () => { globalThis.__refreshed++; }');       // the first thing that the page's refresh calls; the stub DOM lacks its element
  ev('showToast = () => {}'); ev('sendCmd = (c) => { globalThis.__gcode.push(c); }');
  const preset = more => R.freeze(Object.assign(JSON.parse(JSON.stringify(EXAMPLE)), { maskOrder: PPN, targetLayers: 7, electrodeLayers: 6 }, more));
  // Layer after layer with its electrode, as a run by hand gives them: the rows that the Run Log makes.
  const rows = polarity => polarity.map(p => { log.event('cycle.begin', { cycle: 1, cycles: 1, blocks: ['syringe'] }); log.event('dispense', { mL: 5, mm: 4 }); log.event('stamp.press', Object.assign({ side: 'L', holdS: 2, pressZ: 1 }, p ? { polarity: p } : {})); return log.device.rows.filter(r => r.kind === 'electrode').at(-1); });

  log.createDevice(old);
  const kept = () => ctx.localStorage.getItem('rmr.runlog.dev.OLD-1'), oldText = kept();
  ok('a device of the old kind has no new field', !('preset' in log.device) && !('plan' in log.device), Object.keys(log.device));
  same('and the old order', [1, 2, 3, 4].map(k => log.polarityByRule(k)), ['N', 'P', 'N', 'P']);

  // ---- set up by hand
  el('seqSpinRPM').value = '777'; el('syrPosFeed').value = '1234';
  const run = { preset: preset(), devices: 8, masks: [{ design: 'demo-P', revision: 1, polarity: 'P', id: '20260105-001-0', slot: 'S1' }, { design: 'demo-N', revision: 1, polarity: 'N', id: null, slot: null }], missing: ['Mask demo-N r1 is not loaded.'] };
  const id = log.setUpRun(run), dev = log.device;
  ok('a new log opens, with the copy of the preset, the number of devices and the masks', !!id && dev.id === id && dev.preset.name === EXAMPLE.name && dev.plan.devices === 8 && dev.plan.masks.length === 2, dev.plan);
  ok('the old one is kept as it was', kept() === oldText && oldText.includes('"id":"OLD-1"'));
  ok('the new one does not log until somebody starts it', dev.state.logging === 'off', dev.state);
  same('the settings of the preset are in the sequencer', [String(el('seqSpinRPM').value), String(el('syrVol').value), String(el('uvTime').value)], ['1000', '5', '480']);
  ok('and the page works its derived fields out again', ev('__refreshed') === 1, ev('__refreshed'));
  same('a setting that the preset does not have stays', String(el('syrPosFeed').value), '1234');
  const journal = dev.journal.map(j => j.text || j.msg || JSON.stringify(j)).join('\n');
  ok('the journal keeps the masks and what the plan missed', /demo-P r1 \(P\), 20260105-001-0 in slot S1/.test(journal) && /the plan still missed: Mask demo-N r1 is not loaded\./.test(journal), journal);
  same('P, P, N, and then again', [1, 2, 3, 4, 5, 6].map(k => log.polarityByRule(k)), ['P', 'P', 'N', 'P', 'P', 'N']);
  ok('nothing was sent to the machine', gcode.length === 0, gcode);
  const second = log.setUpRun(run);
  ok('a second one at the same moment gets an ID of its own', !!second && second !== id, [id, second]);
  same('an edit of what it was made from does not reach it', (() => { run.devices = 99; return log.device.plan.devices; })(), 8);

  // Two tabs of one browser: this one read the list before the other one made its log.
  { const a = loadUI(FILE), b = loadUI(FILE); for (const t of [a, b]) { t.ev('homeAllToggle = () => {}'); t.ev('showToast = () => {}'); }
    b.ctx.localStorage._m = a.ctx.localStorage._m; const la = a.ev('rmrLog'), lb = b.ev('rmrLog'), one = la.setUpRun(run); la.setLogging(true); la.event('dispense', { mL: 5, mm: 4 });
    const two = lb.setUpRun(run); ok('another tab has a log of this day: the new one gets another ID, and both stay', two !== one && JSON.parse(a.ctx.localStorage.getItem('rmr.runlog.dev.' + one)).rows.length === 1 && Object.keys(JSON.parse(a.ctx.localStorage.getItem('rmr.runlog.index')).devices).length === 2, [one, two]); }

  // ---- refused
  ev('seqRunning = true'); ok('refused during a run', log.setUpRun(run) === '' && log.device.id === second); ev('seqRunning = false');
  log.requestHold('hold', ''); ok('refused while a hold is open or asked for', !!(log.device.state.hold || log.device.state.holdReq) && log.setUpRun(run) === '' && log.device.id === second); log.resume();
  ok('refused without a preset', log.setUpRun(null) === '' && log.setUpRun({}) === '');

  // ---- every place that shows the order
  const xlsx = () => { const s = log.buildXlsx(), bytes = s instanceof Uint8Array ? s : new Uint8Array(s); return new TextDecoder().decode(bytes); };
  same('XLSX: the order of the copy', letters(xlsx(), 6), ['P', 'P', 'N', 'P', 'P', 'N']);
  log.setLogging(true);
  const e = rows([null, null, null, null]);
  same('the electrode rows', e.map(r => [r.layer, r.polarity]), [[1, 'P'], [2, 'P'], [3, 'N'], [4, 'P']]);
  ok('and none is flagged as a mismatch', e.every(r => !(r.flags || []).includes('polarity mismatch')), e.map(r => r.flags));
  same('the CSV has the same letters', log.buildCsv().split(/\r?\n/).filter(l => /electrode/.test(l)).map(l => (l.match(/,([PN]),/) || [])[1]), ['P', 'P', 'N', 'P']);
  // With the rule "the feeder side sets the polarity", the order of the copy is what the side is compared with.
  log.setUpRun(run); log.device.device.feederPolarity = true; log.device.device.feederLeft = 'P'; log.setLogging(true);
  const sides = ['L', 'R', 'R'].map((side, i) => { log.event('cycle.begin', { cycle: i + 1, cycles: 3, blocks: ['syringe'] }); log.event('dispense', { mL: 5, mm: 4 }); log.event('stamp.press', { side, holdS: 2, pressZ: 1 }); const r = log.device.rows.filter(r => r.kind === 'electrode').at(-1); return [r.polarity, (r.flags || []).includes('polarity mismatch')]; });
  same('the wrong feeder for layer 2 of P, P, N is flagged, the right one for layer 3 is not', sides, [['P', false], ['N', true], ['N', false]]);
  // What the strip says comes next, after the cure of a layer.
  const next = () => { const m = [...els.values()].map(e => String(e.innerHTML)).join(' ').match(/next: <b>([^<]*)/); return m && m[1]; };
  const cured = i => { log.event('cycle.begin', { cycle: i, cycles: 3, blocks: ['syringe', 'uv'] }); log.event('dispense', { mL: 5, mm: 4 }); const r = log.device.rows.filter(r => r.kind === 'layer').at(-1); r.spin.result = 'ok'; r.cure.offAt = r.dispense.at; log.render(); return next(); };
  log.setUpRun(Object.assign({}, run, { preset: preset({ electrodeLayers: 2 }) })); log.device.device.feederPolarity = true; log.device.device.feederLeft = 'P'; log.setLogging(true);
  const said = [1, 2, 3].map(i => { const t = cured(i); log.event('stamp.press', { side: 'L', holdS: 2, pressZ: 1 }); return t; });
  same('"next" names P for layer 2, with its feeder, and no electrode after the last one', said, ['P electrode (feeder L)', 'P electrode (feeder L)', 'layer 4 dispense']);
  // The preset does not say how many electrodes it has: one less than its layers, as in the plan.
  for (const [layers, want] of [[3, ['P', 'P', null]], [1, [null]], [null, ['P', 'P', 'N', 'P']]]) {
    const p = preset({ targetLayers: layers, electrodeLayers: null }); log.setUpRun(Object.assign({}, run, { preset: p })); log.setLogging(true);
    const got = want.map((w, i) => { const m = /^([PN?]) electrode/.exec(cured(i + 1)); log.event('stamp.press', { side: 'L', holdS: 2, pressZ: 1 }); return m && m[1]; });
    same(`electrode layers not set, ${layers || 'no number of'} layers: "next" asks for as many as the plan has`, got, want);
    if (layers) { log.setUpRun(Object.assign({}, run, { preset: p })); same('   and so does the XLSX', [letters(xlsx(), 9).length, R.plan(p, 2, null, {}, null).electrodeLayers], [layers - 1, layers - 1]); }
  }
  // "Save as preset" in the edit form would lose the mask order.
  const press = a => el('rlRoot').fire('click', { preventDefault() {}, target: { closest: () => ({ dataset: { act: a } }) } }), names = () => JSON.stringify(ev("localStorage.getItem('rmr.runlog.presets')"));
  { const before = names(); let asked = 0; ctx.prompt = () => { asked++; return 'Lost order'; }; press('edit-dev'); press('preset-save'); ok('its edit form saves no preset without the mask order', asked === 0 && names() === before, asked); press('cancel-form');
    log.openDevice('OLD-1'); log.render(); press('edit-dev'); press('preset-save'); ok('an old device still can be saved as a preset', asked === 1 && names().includes('Lost order'), asked); press('cancel-form'); }
  // Fewer electrodes than layers, and one on the last layer.
  log.setUpRun(Object.assign({}, run, { preset: preset({ electrodeLayers: 2 }) })); same('XLSX: no letter for an electrode that the preset does not have', letters(xlsx(), 9), ['P', 'P']);
  log.setUpRun(Object.assign({}, run, { preset: preset({ targetLayers: 3, electrodeLayers: 3 }) })); same('XLSX: the electrode on the last layer is there', letters(xlsx(), 9), ['P', 'P', 'N']);
  // The calculation is broken: the letters in the copy still count, and the Run Log stays alive.
  { const s = Object.fromEntries(ctx.localStorage._m), b = loadUI(FILE, s); b.ev('rmrPlan.electrode = () => { throw new Error("broken"); }'); same('without the calculation the copy still counts', [1, 2, 3, 4].map(k => b.ev('rmrLog').polarityByRule(k)), ['P', 'P', 'N', 'P']); }
  log.setUpRun(Object.assign({}, run, { preset: preset({ maskOrder: PPN.map(m => ({ design: m.design, revision: 1 })) }) }));
  same('a copy that does not say it: "?" and never the old rule', [1, 2, 3].map(k => log.polarityByRule(k)), ['?', '?', '?']);
  same('without an order, the first electrode of the copy counts', (log.setUpRun(Object.assign({}, run, { preset: preset({ maskOrder: null, firstElectrode: 'N' }) })), [1, 2, 3].map(k => log.polarityByRule(k))), ['N', 'P', 'N']);
  el('syrVol').value = '2'; log.setUpRun(Object.assign({}, run, { preset: preset({ sequencer: Object.assign({}, EXAMPLE.sequencer, { syrVol: '' }) }) })); same('an empty setting of the preset leaves the field as it is', String(el('syrVol').value), '2');
  const none = log.setUpRun(Object.assign({}, run, { preset: preset({ sequencer: null }) }));
  ok('a preset without settings: the sequencer stays, and the journal says so', !!none && log.device.sequencer === null && /no Process Sequencer settings/.test(JSON.stringify(log.device.journal)), log.device.sequencer);

  // ---- a page that loads with such a device open, and with an old one
  log.setUpRun(Object.assign({}, run, { devices: 8 }));
  const stored = Object.fromEntries(ctx.localStorage._m), again = loadUI(FILE, stored), log2 = again.ev('rmrLog');
  const drawnHtml = o => [...o.els.values()].map(e => e.innerHTML).filter(h => typeof h === 'string').join('\n');
  ok('the first drawing after a load shows the order of the copy', log2.device.id === log.device.id && /electrodes P, P, N, then again/.test(drawnHtml(again)) && !/electrodes P\/N/.test(drawnHtml(again)), drawnHtml(again).match(/electrodes [^<]{0,40}/g));
  stored['rmr.runlog.index'] = JSON.stringify(Object.assign(JSON.parse(stored['rmr.runlog.index']), { active: 'OLD-1' }));
  const o = loadUI(FILE, stored), log3 = o.ev('rmrLog');
  ok('an old device is drawn as before', log3.device.id === 'OLD-1' && /electrodes N\/P/.test(drawnHtml(o)) && !/then again/.test(drawnHtml(o)), drawnHtml(o).match(/electrodes [^<]{0,40}/g));
  same('XLSX of an old device: the old order', letters(new TextDecoder().decode(log3.buildXlsx()), 5), ['N', 'P', 'N', 'P', 'N']);
}
// The electrode letters of the Template sheet by layer, from the first one: the sheet has the last layer at the top.
function letters(zip, n) { return [...zip.matchAll(/<c r="B(\d+)"[^>]*>(?:<is><t[^>]*>|<v>)([PN?])</g)].map(m => m[2]).reverse().slice(0, n); }

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
