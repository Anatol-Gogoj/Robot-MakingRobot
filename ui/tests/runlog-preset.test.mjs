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
  const { ctx, ev, el } = loadUI(FILE), log = ev('rmrLog'), R = ev('rmrPlan'), gcode = ev('globalThis.__gcode = []');
  ev('globalThis.__refreshed = 0; homeAllToggle = () => { globalThis.__refreshed++; }');       // the first thing that the page's refresh calls; the stub DOM lacks its element
  ev('showToast = () => {}'); ev('sendCmd = (c) => { globalThis.__gcode.push(c); }');
  const preset = more => R.freeze(Object.assign(JSON.parse(JSON.stringify(EXAMPLE)), { maskOrder: PPN, targetLayers: 7, electrodeLayers: 6 }, more));
  // Layer after layer with its electrode, as a run by hand gives them: the rows that the Run Log makes.
  const rows = polarity => polarity.map(p => { log.event('cycle.begin', { cycle: 1, cycles: 1, blocks: ['syringe'] }); log.event('dispense', { mL: 5, mm: 4 }); log.event('stamp.press', Object.assign({ side: 'L', holdS: 2, pressZ: 1 }, p ? { polarity: p } : {})); return log.device.rows.filter(r => r.kind === 'electrode').at(-1); });

  log.createDevice(old);
  const oldText = JSON.stringify(log.device);
  ok('a device of the old kind has no new field', !('preset' in log.device) && !('plan' in log.device), Object.keys(log.device));
  same('and the old order', [1, 2, 3, 4].map(k => log.polarityByRule(k)), ['N', 'P', 'N', 'P']);

  // ---- set up by hand
  el('seqSpinRPM').value = '777'; el('syrPosFeed').value = '1234';
  const run = { preset: preset(), devices: 8, masks: [{ design: 'demo-P', revision: 1, polarity: 'P', id: '20260105-001-0', slot: 'S1' }, { design: 'demo-N', revision: 1, polarity: 'N', id: null, slot: null }], missing: ['Mask demo-N r1 is not loaded.'] };
  const id = log.setUpRun(run), dev = log.device;
  ok('a new log opens, with the copy of the preset, the number of devices and the masks', !!id && dev.id === id && dev.preset.name === EXAMPLE.name && dev.plan.devices === 8 && dev.plan.masks.length === 2, dev.plan);
  ok('the old one is kept as it was', JSON.stringify(log.loadDevice ? log.loadDevice('OLD-1') : JSON.parse(ctx.localStorage.getItem('rmr.runlog.dev.OLD-1'))).includes('"firstElectrode":"N"') && oldText.includes('"id":"OLD-1"'));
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
  log.setUpRun(Object.assign({}, run, { preset: preset({ maskOrder: PPN.map(m => ({ design: m.design, revision: 1 })) }) }));
  same('a copy that does not say it: "?" and never the old rule', [1, 2, 3].map(k => log.polarityByRule(k)), ['?', '?', '?']);
  same('without an order, the first electrode of the copy counts', (log.setUpRun(Object.assign({}, run, { preset: preset({ maskOrder: null, firstElectrode: 'N' }) })), [1, 2, 3].map(k => log.polarityByRule(k))), ['N', 'P', 'N']);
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
