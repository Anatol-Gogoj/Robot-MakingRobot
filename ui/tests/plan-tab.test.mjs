// The Plan tab (issue #566), in both pages: what it draws from the plan of rmrPlan, what it sends to the Pi, and what it
// hands to the sequencer and the Run Log. Presets, designs and masks are invented. The calculation has its own test
// (run-plan.test.mjs), and so has the bridge's side (pi-panel/test_preset_service.py).
//
//   node ui/tests/plan-tab.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const EXAMPLE = JSON.parse(readFileSync(join(here, 'run-plan-example.json'), 'utf8'));
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const same = (n, a, b) => ok(n, JSON.stringify(a) === JSON.stringify(b), a);
const copy = o => JSON.parse(JSON.stringify(o));

const Tower = 'The storage tower is not connected.', At = '2026-01-05T14:12:09-05:00';
const mask = (n, design, slot, more) => Object.assign({ Id: `20260105-00${n}-0`, Design: design, Revision: 1, Polarity: design.slice(-1), FrameName: 'example-frame', FrameVersion: '1', State: 'printed', Place: slot ? 'library' : 'out', Slot: slot, Stamps: 0, NotUsable: [], Turned: false }, more);
const design = (name, revision) => ({ Design: name, Revision: revision || 1, Polarity: name.slice(-1), Number: 1 });
function library(masks, more) {
  return Object.assign({ Change: 7, Designs: [design('demo-P'), design('demo-N'), design('wide-P'), design('wide-P', 2)], Masks: masks, InHand: [], Blocked: '', Relearn: null, Frames: [['example-frame', '1']],
    Slots: ['S1', 'S2', 'S3'].map(k => { const m = masks.find(x => x.Slot === k); return { Slot: k, Rack: 'Group 1', Id: m ? m.Id : null, Holds: m ? 'mask' : 'empty', Why: '', SeenBy: 'hand', SeenAt: At }; }),
    Machine: { StackSize: 41, StrokeMm: 120 }, Lacks: { Read: [Tower], Run: [Tower, 'The head has no stamp motor.'] } }, more);
}
const both = () => library([mask(1, 'demo-P', 'S1'), mask(2, 'demo-N', 'S2')]);
const row = (preset, more) => Object.assign({ Name: preset.name, Revision: preset.revision, Saved: At, Hidden: false, Preset: preset }, more);
const presets = (rows, change) => ({ Change: change || 3, Presets: rows });
const text = h => h.replace(/<[^>]*>/g, ' ').replace(/&#39;/g, "'").replace(/&middot;/g, '-').replace(/&minus;/g, '-').replace(/&deg;/g, 'deg').replace(/&amp;/g, '&').replace(/&[a-z]+;|&#\d+;/g, ' ').replace(/\s+/g, ' ').replace(/ ([.,])/g, '$1');
const buttons = h => [...h.matchAll(/<button[^>]*data-pn="([^"]*)"[^>]*data-arg="([^"]*)"([^>]*)>([\s\S]*?)<\/button>/g)].map(m => ({ act: m[1], arg: m[2], off: /disabled/.test(m[0].slice(0, m[0].indexOf('>'))), text: text(m[4]).trim() }));

for (const FILE of process.argv.slice(2)) {
  const { ctx, ev, el } = loadUI(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const P = ev('rmrPanels'), R = ev('rmrPlan'), log = ev('rmrLog'), pu = P.planUi, touch = /Touch/.test(FILE);
  const preset = more => R.load(Object.assign(copy(EXAMPLE), more));
  const bare = { filter: Object.assign({}, EXAMPLE.filter, { spares: 0 }), margin: { elastomerPct: 0 }, purge: { each: 'start', primeMl: 0 }, sequencer: Object.assign({}, EXAMPLE.sequencer, { syrPurgeVol: 0 }) };
  const PPN = [['demo-P', 'P'], ['wide-P', 'P'], ['demo-N', 'N']].map(([d, polarity]) => ({ design: d, revision: 1, polarity }));

  // ---- drawing, from a view alone
  const has = (n, h, ...t) => ok(n, t.every(x => h.includes(x)), [t.filter(x => !h.includes(x)), h.slice(0, 1500)]);
  const view = (rows, lib, more, u) => Object.assign({ link: 'on', offered: true, why: '', state: rows && presets(rows), waiting: false, noList: false, library: lib, hasLibrary: !!lib, browser: {},
    ui: Object.assign({ from: 'pi', name: EXAMPLE.name, devices: 8, conf: null, notes: true, editing: null, dialog: null, notice: null }, u) }, more);
  const page = (...a) => P.planPage(view(...a)), said = (...a) => text(page(...a)), one = (h, name) => buttons(h).find(b => b.text === name);

  let h = page([row(preset(bare))], both());
  has('the 8 devices of the hand calculation: filters and refills', text(h), '1 substrate, 8 devices', '4 stamps per electrode layer', '31 dielectric layers and 30 electrode layers', '120 filters', 'After electrode layer 10 Refill the cartridge stack', 'After electrode layer 20 Refill the cartridge stack');
  has('and the second syringe, with the 155 mL', text(h), '155 mL of elastomer', 'After dielectric layer 30 Change the syringe: 2 of 2');
  ok('nothing else is on that list', (text(h).match(/After (electrode|dielectric) layer/g) || []).length === 3);
  has('with the spares and the extra: 126 filters', said([row(preset())], both()), '126 filters', '120 and 6 spares', '241 mL of elastomer');
  const spots = [[0, 0, 30], [45, 42, 0], [45, 42, 60], [45, 42, 120], [45, 42, 180], [45, 42, 240], [45, 42, 300]].map(q => R.spot(...q));
  h = page([row(preset(Object.assign({}, bare, { spots })))], both(), {}, { devices: 14 });
  has('7 turned spots: 14 devices, 210 filters', text(h), '14 devices', '7 stamps per electrode layer', '210 filters', 'The sequencer cannot turn the chuck or change the press place between stamps. Do this by hand.');
  same('refills after 5, 10, 15, 20 and 25', [...text(h).matchAll(/After electrode layer (\d+) Refill/g)].map(m => +m[1]), [5, 10, 15, 20, 25]);
  same('the drawing: each spot where rmrPlan puts it, the rear at the top', [...h.matchAll(/<circle cx="([^"]*)" cy="([^"]*)"/g)].map(m => [+m[1], +m[2]]), spots.map(q => [q.x, -q.y]));
  ok('the substrate in it is 8 in', h.includes('r="101.6"'));

  // Start the run
  for (const [name, lib] of [['the bridge\'s own reasons', both()], ['nothing missing', library(both().Masks, { Lacks: { Read: [], Run: [] } })], ['no word about it', library(both().Masks, { Lacks: undefined })], ['no library', null]]) {
    for (const conf of [null, { key: JSON.stringify(preset()), filters: 126, elastomerMl: 241, masks: true }]) ok(`Start the run is off: ${name}${conf ? ', all confirmed' : ''}`, one(page([row(preset())], lib, {}, { conf }), 'Start the run').off);
  }
  has('with the bridge\'s own reasons beside it', said([row(preset())], both()), Tower + ' The head has no stamp motor.');
  const yes = { key: JSON.stringify(preset()), filters: 126, elastomerMl: 241 };
  has('all confirmed: ready, but the machine cannot run it', said([row(preset())], both(), {}, { conf: yes }), 'Everything is ready, but the machine cannot run this yet');
  has('an answer for 8 devices does not cover 12', said([row(preset())], both(), {}, { conf: yes, devices: 12 }), 'You said that 126 are ready. This plan needs more.');
  h = page([row(preset({ holdS: 40 }))], both(), {}, { conf: yes });
  ok('answers for another preset do not count, and the page says so', text(h).includes('The preset has changed.') && !!one(h, 'They are ready') && !!one(h, 'It is ready'));

  // The masks
  const noN = library([mask(1, 'demo-P', 'S1'), mask(2, 'demo-N', null)]);
  h = page([row(preset())], noN, {}, { conf: yes });
  has('a mask that was taken out is named', text(h), 'Cannot start yet', 'One thing is missing', 'Mask demo-N r1', 'out of the machine');
  ok('with a way to the Masks tab, and the way by hand stays open', buttons(h).some(b => b.act === 'p-masks' && b.arg === 'demo-N') && !one(h, 'Set up a run by hand').off);
  h = page([row(preset())], null, { hasLibrary: false }, {});
  has('without the library the masks are not checked, never "missing"', text(h), 'Check the masks by hand', 'Not checked');
  ok('and there is no way to a list that is not here', !buttons(h).some(b => b.act === 'p-masks'));

  h = said([row(preset({ filter: Object.assign({}, EXAMPLE.filter, { spares: 0 }), spots: Array.from({ length: 8 }, (_, i) => ({ x: i, y: 0 })) }))], library(both().Masks, { Machine: { StackSize: 5, StrokeMm: 120 } }), {}, { devices: 16 });
  ok('refills inside a layer stand before the one after that layer', h.indexOf('After stamp 5 of electrode layer 1 Refill') > 0 && [...h.matchAll(/After (?:stamp (\d+) of )?electrode layer (\d+) Refill/g)].every((m, i, all) => !i || +m[2] > +all[i - 1][2] || (+m[2] === +all[i - 1][2] && !!all[i - 1][1] && (!m[1] || +m[1] > +all[i - 1][1]))), [...h.matchAll(/After [^A]*?Refill/g)].slice(0, 12).map(m => m[0]));

  // What the preset does not say
  h = page([row(preset({ spots: null, filter: null, purge: null, maskOrder: null, margin: null, firstElectrode: null }))], both());
  has('a preset with gaps: said, and not guessed', text(h), 'does not say where to stamp', 'The preset does not name them.', 'names no masks, and it does not say whether the first electrode is P or N');
  ok('it can be filled in from there, and not set up', !!one(h, 'Fill in the preset') && one(h, 'Set up a run by hand').off);
  ok('no library and no polarity in the preset: not by hand, never a guess', one(page([row(preset({ maskOrder: [{ design: 'odd', revision: 1 }] }))], null), 'Set up a run by hand').off);

  // The link
  const { format, formatVersion, name: gone, revision, ...form } = copy(EXAMPLE), mine = { browser: { 'My device': form } };      // as the Run Log saves its form
  for (const [name, more, words] of [['USB', { link: 'usb', offered: false }, 'This page does not use the Pi bridge.'], ['no connection', { link: 'off', offered: false }, 'Not connected to the Pi.'],
    ['no greeting yet', { link: 'wait', offered: false }, 'Asking the Pi for its presets.'], ['a bridge without presets', { offered: false, why: 'The folder is not there.' }, 'This bridge has no device presets. The folder is not there.'], ['no answer', { noList: true }, 'No answer from the Pi.']]) {
    const v = [null, null, Object.assign({}, more, mine), { from: 'browser', name: 'My device' }];
    has(`${name}: it says so, and a preset of this browser can still be planned with`, said(...v), words, '126 filters', 'in this browser only');
    ok('   but not changed', !buttons(page(...v)).some(b => ['p-edit', 'p-send'].includes(b.act)));
  }
  h = said([], both(), {}, { name: '' }); has('nothing chosen', h, 'Choose a device first.', 'Choose a device');
  has('a chosen preset that is gone', said([], both()), `The preset ${EXAMPLE.name} is not here now.`);
  const evil = preset({ description: '<img src=x onerror=alert(1)>', material: '"><script>' });
  ok('texts of a preset are not markup', !/<img|<script/.test(page([row(evil)], both())) && !/<img|<script/.test(P.planPage(view([row(evil)], both(), {}, { editing: { base: evil, draft: copy(evil) } }))));
  ok('no number of the machine\'s first plan stands in the page without a preset', !/\d{2,}/.test(said([], both(), {}, { name: '' }).replace(Tower, '')), said([], both(), {}, { name: '' }));

  // ---- the link, with messages
  const wire = [], gcode = ev('globalThis.__gcode = []'), toasts = ev('globalThis.__toasts = []'), timers = [];
  ev('sendCmd = (c) => { globalThis.__gcode.push(c); }'); ev('showToast = (m) => { globalThis.__toasts.push(String(m)); }'); ev('homeAllToggle = () => {}');
  ev('globalThis.WebSocket = { OPEN: 1 }');
  if (touch) ctx.location.protocol = 'http:'; else el('transportSel').value = 'ws';
  const realTimeout = ctx.setTimeout;
  ctx.setTimeout = (f, ms, ...a) => (ms === 10000 ? (timers.push(f), timers.length) : realTimeout(f, ms, ...a));
  ctx.clearTimeout = id => { if (typeof id === 'number' && id <= timers.length) timers[id - 1] = null; else clearTimeout(id); };
  const noAnswer = () => { const i = timers.findLastIndex(Boolean), f = timers[i]; timers[i] = null; f(); };
  const connect = () => { wire.length = 0; ctx.__wire2 = wire; ev('useWS = true; ws = { readyState: 1, send: s => { globalThis.__wire2.push(JSON.parse(s)); } }; isConnected = true'); ev('setConnected(true)'); };
  const rx = m => ev('handleWSMessage')(JSON.stringify(m)), of = kind => wire.filter(m => m._rmr === kind), last = () => of('presets').at(-1);
  const Greeting = { _rmr: 'status', serial: 'open', port: 'none', caps: ['state', 'library', 'presets'] };
  const shown = () => text(el('pnPlan').innerHTML), box = () => text(el('pnDialog').innerHTML), act = (a, b) => P.act(a, b), tab = () => (touch ? ev('tabNames[currentTabIndex]') : ev('openTab'));
  // A small Pi: it keeps the presets, answers each message, and refuses what the bridge refuses.
  const pi = { change: 3, rows: [row(preset()), row(preset({ name: 'Old one' }), { Hidden: true })], lib: both(), quiet: false };
  const state = () => presets(copy(pi.rows), pi.change), push = () => rx({ _rmr: 'presets', op: 'state', change: pi.change, state: state() });
  const answerAll = () => { while (of('presets').length || of('library').length) for (const m of wire.splice(0)) {
    if (m._rmr === 'library') { rx({ _rmr: 'library', op: m.op, req: m.req, ok: true, change: pi.lib.Change, state: pi.lib }); continue; }
    if (m._rmr !== 'presets') continue;
    if (m.op === 'get') { rx({ _rmr: 'presets', op: 'get', req: m.req, ok: true, change: pi.change, state: state() }); continue; }
    const reply = { _rmr: 'presets', op: m.op, req: m.req, ok: true }, at = pi.rows.findIndex(r => r.Name.toLowerCase() === String(m.op === 'save' ? m.preset.name : m.name).toLowerCase());
    if (m.op !== 'save' && at < 0) { rx(Object.assign(reply, { ok: false, error: 'The Pi has no such preset.', change: pi.change })); continue; }
    if (m.op === 'save') { const r = row(m.preset, { Hidden: at >= 0 && pi.rows[at].Hidden }); if (at >= 0) pi.rows[at] = r; else pi.rows.push(r); if (r.Hidden) reply.hidden = true; } else pi.rows[at].Hidden = m.op === 'hide';
    pi.change++; rx(Object.assign(reply, { change: pi.change })); push();
  } wire.length = 0; };

  connect(); rx(Greeting); gcode.length = 0;       // the page's own questions to the board after a connect
  same('a greeting that offers both: one get for each', [of('presets').map(m => m.op), of('library').map(m => m.op)], [['get'], ['get']]);
  ev('switchTab')('plan'); has('while it waits', shown(), 'Asking the Pi for its presets.');
  answerAll(); has('then it asks for a device', shown(), 'Choose a device first.');
  ok('the tab is open, and nothing went out by opening it', tab() === 'plan' && wire.length === 0 && gcode.length === 0);
  act('p-choose'); has('the list, with the hidden one apart', box(), 'On the Pi', EXAMPLE.name, 'revision 1, 5 Jan', 'Off the list', 'Old one', 'In this browser');
  ok('a dialog is open', P.dialogOpen()); act('p-take-pi', EXAMPLE.name); ok('and closed again', !P.dialogOpen());
  for (let i = 0; i < 7; i++) act('p-dev', '1');
  has('8 devices by the buttons', shown(), '1 substrate, 8 devices', '126 filters');
  act('p-dev', '-10'); ok('never below 1', pu.devices === 1); act('p-dev', '1000'); act('p-dev', '10'); ok('never above the most', pu.devices === R.MAX_DEVICES); act('p-dev', '-10'); while (pu.devices > 8) act('p-dev', String(8 - pu.devices));
  act('p-confirm', 'filters'); act('p-confirm', 'elastomerMl'); has('confirmed', shown(), 'Everything is ready, but the machine cannot run this yet');
  act('p-undo', 'filters'); has('and undone', shown(), 'One thing is missing'); act('p-confirm', 'filters');

  // ---- set up by hand
  ev('seqRunning = true'); act('p-hand'); has('refused during a run', box(), 'Not now'); act('p-notice-ok'); ev('seqRunning = false');
  pi.lib = Object.assign(noN, { Change: 8 }); rx({ _rmr: 'library', op: 'state', change: 8, state: pi.lib });
  has('the mask is taken out on another screen: the plan names it at once', shown(), 'Cannot start yet', 'Mask demo-N r1');
  el('syrVol').value = '9'; act('p-hand'); has('the question names it too', box(), '8 devices of ' + EXAMPLE.name, 'The plan still misses:', 'demo-N r1', 'Nothing moves until you press a Run button yourself.');
  const before = log.device;
  act('p-close'); ok('No changes nothing', log.device === before && el('syrVol').value === '9' && tab() === 'plan');
  act('p-hand'); pi.lib = library([mask(1, 'demo-P', null), mask(2, 'demo-N', null)], { Change: 9 }); rx({ _rmr: 'library', op: 'state', change: 9, state: pi.lib });
  act('p-hand-yes'); has('the plan changed since the question: it asks again', box(), 'The plan has changed since the question.', 'demo-P r1'); ok('   and nothing was set up', log.device === before);
  act('p-hand-yes');
  ok('Yes: a new log with the preset, the settings copied, the sequencer open', log.device && log.device.preset.name === EXAMPLE.name && log.device.plan.devices === 8 && String(el('syrVol').value) === '5' && tab() === (touch ? 'recipe' : 'sequencer'), [tab(), log.device && log.device.plan]);
  ok('   the masks that the plan missed are in it', /still missed: .*demo-P r1/.test(log.device.journal.map(j => j.text).join('\n')));
  ok('   and nothing went to the machine', gcode.length === 0, gcode);
  ev('switchTab')('plan'); ok('what was confirmed belongs to that run: the next one asks again', pu.conf === null && !shown().includes('You said'), pu.conf);
  pi.rows[0] = row(preset({ maskOrder: PPN.map(m => ({ design: m.design, revision: 1 })) })); pi.change++; ev('switchTab')('plan'); push();
  // A preset without a thickness: the run can be set up, but the question and the journal say what is lost.
  { const kept = pi.rows[0], NoHeight = 'The layer thickness is not set, so the Run Log cannot work out heights.'; act('p-hand'); ok('with a thickness, the question does not speak of it', !box().includes('layer thickness'), box()); act('p-close');
    pi.rows[0] = row(preset({ thicknessUm: null })); pi.change++; push(); const off = buttons(el('pnPlan').innerHTML).find(b => b.act === 'p-hand').off;
    act('p-hand'); has('no thickness: the question says it', box(), NoHeight, 'The new one records nothing until you press Start logging there.'); act('p-hand-yes');
    ok('   and so does the journal, and the run is set up', !off && log.device.device.thicknessUm === 0 && log.device.journal.some(j => j.text.includes(NoHeight)), log.device.journal.map(j => j.text)); ev('switchTab')('plan'); pi.rows[0] = kept; pi.change++; push(); }
  act('p-hand'); act('p-hand-yes'); same('P, P, N in the Run Log, also when only the library knows it', [1, 2, 3, 4].map(k => log.polarityByRule(k)), ['P', 'P', 'N', 'P']);
  const logged = JSON.stringify(log.device.preset);

  // ---- a new preset, with the buttons; only the four texts are typed
  ev('switchTab')('plan'); act('p-choose'); act('p-new');
  const type = (k, value) => { el('pnPlan').querySelector = () => null; P.typed({ target: { dataset: { live: 'p-' + k }, value } }); };
  ok('empty: it cannot be saved', buttons(P.planPage(P.planView())).find(b => b.act === 'p-save').off);
  type('name', '  Made here '); type('description', 'Seven turned spots'); type('filter.cntBlend', 'Example blend'); type('filter.concentration', '1 in 1000');
  type('material', ' Example elastomer '); const tap = (k, ...by) => by.forEach(n => act('p-num', k + ' ' + n));
  tap('electrodeLayers', 1, -1); ok('electrode layers: one tap below 1 is "not set", never 0', pu.editing.draft.electrodeLayers === null, pu.editing.draft.electrodeLayers);
  has('the thickness and the material can be entered', shown(), 'Material', 'Layer thickness'); tap('thicknessUm', 10, 10, 10, 10, 10, 10, 10, 1, -1);
  tap('targetLayers', 10, 10, 10, 1); tap('electrodeLayers', 10, 10, 10); tap('devicesPerMask', 1, 1); tap('filter.volumeMl', 5, 5); tap('filter.spares', 1, 1); tap('purge.primeMl', 1); tap('margin.elastomerPct', 10); act('p-purge', 'layer');
  for (const [i, name] of ['1 demo-P', '1 wide-P', '1 demo-N'].entries()) { act('p-mask', String(i)); act('p-design', name); }
  act('p-spot', '0'); act('p-spot-by', 'chuckTurn 10'); act('p-spot-by', 'chuckTurn 10'); act('p-spot-by', 'chuckTurn 10'); act('p-spot-ok');
  act('p-spot', '1'); for (const n of [10, 10, 10, 10, 1, 1, 1, 1, 1]) act('p-spot-by', 'pressX ' + n); for (const n of [10, 10, 10, 10, 1, 1]) act('p-spot-by', 'pressY ' + n); for (const n of [10, 10, 10]) act('p-spot-by', 'chuckTurn -' + n); act('p-spot-ok');
  for (let i = 2; i < 7; i++) { act('p-spot', String(i)); for (let k = 0; k < 6; k++) act('p-spot-by', 'chuckTurn 10'); act('p-spot-ok'); }
  el('syrVol').value = '5'; act('p-capture'); act('p-save');
  const sent = last();
  same('one save goes out, with the revision that the page showed', [of('presets').length, sent.op, sent.preset.revision, sent.preset.name, sent.change], [1, 'save', 1, 'Made here', pi.change]);
  same('the seven spots', sent.preset.spots, spots);
  same('the masks, with what the library says of them', sent.preset.maskOrder, PPN);
  same('the numbers and the texts', [sent.preset.targetLayers, sent.preset.electrodeLayers, sent.preset.devicesPerMask, sent.preset.filter, sent.preset.purge, sent.preset.margin, sent.preset.firstElectrode, sent.preset.description, sent.preset.thicknessUm, sent.preset.material],
    [31, 30, 2, { cntBlend: 'Example blend', concentration: '1 in 1000', volumeMl: 10, spares: 2 }, { primeMl: 1, each: 'layer' }, { elastomerPct: 10 }, 'P', 'Seven turned spots', 70, 'Example elastomer']);
  same('it passes the check', R.check(sent.preset), []);
  ok('nothing on the screen changes before the answer', shown().includes('Waiting for the Pi') && !!pu.editing);
  act('p-num', 'targetLayers 1'); ok('and nothing can be changed while it waits', pu.editing.draft.targetLayers === 31);
  answerAll(); ok('the answer closes the editor and chooses it', !pu.editing && pu.name === 'Made here' && shown().includes('Made here revision 1'), shown().slice(0, 300));
  act('p-edit'); same('it opens again just as it was saved', JSON.parse(JSON.stringify(R.load(pu.editing.base))), JSON.parse(JSON.stringify(R.load(sent.preset))));
  has('and shows it', shown(), 'Made here, revision 1', 'Nothing changed', 'pressed at 45, 42 with the chuck turned by 300 degrees');
  act('p-spot', '1'); act('p-spot-ok'); act('p-num', 'filter.spares 1'); act('p-num', 'filter.spares -1'); has('looking at a spot, and a number there and back, are no change', shown(), 'Nothing changed');
  act('p-spot', '1'); act('p-spot-by', 'pressX 10'); act('p-spot-by', 'pressX 10'); act('p-spot-by', 'pressX 10'); act('p-spot-by', 'pressX 10'); act('p-spot-by', 'pressX 10'); has('a spot beyond the edge is said in the dialog', box(), 'The substrate ends at 101.6 mm'); act('p-spot-ok');
  ok('and it cannot be saved', shown().includes('This cannot be saved yet.') && buttons(el('pnPlan').innerHTML).find(b => b.act === 'p-save').off); act('p-save'); ok('   nothing went out', !of('presets').length);
  act('p-leave'); has('leaving asks', box(), 'Leave without saving?'); act('p-yes'); ok('and then it is as before', !pu.editing && shown().includes('Made here'));

  // ---- two screens
  const other = (name, more) => { const i = pi.rows.findIndex(r => r.Name === name), p = Object.assign(copy(pi.rows[i].Preset), more); p.revision++; pi.rows[i] = row(R.load(p)); pi.change++; push(); };
  act('p-edit'); act('p-num', 'filter.spares 1'); other('Made here', { description: 'From the other screen' });
  has('somebody else saves the same preset: said, with both ways', shown(), 'Somebody else saved revision 2 of this preset.', 'Open revision 2', 'Keep mine as the next one'); act('p-save'); ok('   a save is not possible before that', !of('presets').length);
  act('p-mine'); act('p-save'); same('mine becomes revision 3', [last().preset.revision, last().preset.filter.spares], [3, 3]); answerAll();
  act('p-edit'); act('p-num', 'filter.spares 1'); act('p-save');
  rx({ _rmr: 'presets', op: 'save', req: last().req, ok: false, stale: true, error: 'Somebody saved it first.', change: pi.change + 1, state: presets(copy(pi.rows), ++pi.change) }); wire.length = 0;
  has('a refused save: the Pi\'s own words', box(), 'The presets have changed', 'Somebody saved it first.'); ok('   the draft is still there', !!pu.editing && pu.editing.draft.filter.spares === 4); act('p-notice-ok');
  act('p-save'); const lostSave = last(); noAnswer(); has('no answer in 10 s', box(), 'No answer from the Pi. Look at the presets before you try again.');
  wire.splice(0); { const i = pi.rows.findIndex(r => r.Name === 'Made here'); pi.rows[i] = row(lostSave.preset); pi.change++; push(); }
  ok('it had landed: the page sees that by the content', !pu.editing && /revision 4 is saved/.test(toasts.at(-1)), [toasts.at(-1), box()]);
  act('p-edit'); act('p-num', 'filter.spares 1'); ev('setConnected(false)'); has('the link goes: the draft stays', shown(), 'Not connected to the Pi.', 'Your changes stay on this page.'); ok('   and cannot be saved', buttons(el('pnPlan').innerHTML).find(b => b.act === 'p-save').off);
  connect(); rx(Greeting); answerAll(); act('p-notice-ok'); act('p-save'); same('back again: it goes out', last() && [last().op, last().preset.revision], ['save', 5]); answerAll();

  // ---- answers that come late, or never
  const landed = m => { const i = pi.rows.findIndex(r => r.Name.toLowerCase() === m.preset.name.toLowerCase()), r = row(copy(m.preset)); if (i < 0) pi.rows.push(r); else pi.rows[i] = r; pi.change++; };
  const again = () => { for (const m of wire.splice(0)) if (m.op === 'get') rx({ _rmr: m._rmr, op: 'get', req: m.req, ok: true, change: m._rmr === 'library' ? pi.lib.Change : pi.change, state: m._rmr === 'library' ? pi.lib : state() }); };
  act('p-edit'); act('p-hide'); act('p-yes'); noAnswer(); toasts.length = 0; again();
  ok('taking it off the list gets no answer: that stays said, and nothing claims to be saved', box().includes('No answer from the Pi') && !!pu.editing && !toasts.some(t => /saved/.test(t)), [box(), toasts]); act('p-notice-ok');
  act('p-num', 'filter.spares 1'); act('p-save'); landed(last()); push(); ok('the Pi shows my own save before it answers: nobody else is named', !shown().includes('Somebody else') && shown().includes('Waiting for the Pi'), shown().slice(0, 300));
  noAnswer(); again(); ok('no answer, but it landed: the editor closes', !pu.editing);
  act('p-edit'); act('p-mask', '0'); push(); ok('   once: the next one that is opened stays open', !!pu.editing && P.dialogOpen()); act('p-close'); act('p-leave');
  act('p-choose'); act('p-new'); type('name', 'Lost answer'); act('p-num', 'targetLayers 10'); act('p-num', 'devicesPerMask 1'); act('p-save'); landed(last()); ev('setConnected(false)'); act('p-notice-ok'); act('p-num', 'devicesPerMask 1');
  connect(); rx(Greeting); again(); ok('a new preset that landed, and was changed after that: it goes on as its revision 2', !!pu.editing && !!pu.editing.base && buttons(el('pnPlan').innerHTML).find(b => b.act === 'p-save').text === 'Save as revision 2' && !shown().includes('with this name already'), shown().slice(0, 300));
  act('p-save'); const slow = last(); noAnswer(); again(); act('p-notice-ok'); act('p-leave'); act('p-yes'); act('p-choose'); act('p-take-pi', EXAMPLE.name); act('p-confirm', 'elastomerMl');
  landed(slow); rx({ _rmr: 'presets', op: 'save', req: slow.req, ok: true, change: pi.change, state: state() }); ok('a very late answer does not choose another device', pu.name === EXAMPLE.name && !shown().includes('The preset has changed'), pu.name);
  act('p-choose'); act('p-take-pi', 'Made here'); again();

  act('p-edit'); toasts.length = 0; act('p-num', 'filter.spares 1'); act('p-save'); noAnswer(); again(); act('p-notice-ok'); act('p-num', 'filter.spares -1'); push();
  ok('a save that did not land, stepped back by hand: nothing claims to be saved', !!pu.editing && !toasts.some(t => /saved/.test(t)), toasts); act('p-leave');

  // ---- the editor's own traps
  { const bare = preset({ name: 'Bare' }); delete bare.material; delete bare.thicknessUm; delete bare.description; pi.rows.push(row(bare)); pi.change++; push(); act('p-choose'); act('p-take-pi', 'Bare'); act('p-edit');
    for (const k of ['material', 'description']) { type(k, 'x'); type(k, ''); } act('p-num', 'thicknessUm 1'); ok('a thickness is a change', shown().includes('Save as revision')); act('p-num', 'thicknessUm -1');
    has('typed and taken back, in fields that the preset does not have: no change', shown(), 'Nothing changed'); act('p-leave'); }
  pi.rows.push(row(preset({ name: 'Wrong side', maskOrder: [{ design: 'demo-P', revision: 1, polarity: 'N' }, { design: 'demo-N', revision: 1, polarity: 'N' }], firstElectrode: 'P' }))); pi.change++; push();
  act('p-choose'); act('p-take-pi', 'Wrong side'); act('p-edit'); has('P or N against the library: said in the editor', shown(), 'The preset says N', 'Use P'); act('p-pol-0', 'P'); ok('   and one tap corrects it', pu.editing.draft.maskOrder[0].polarity === 'P' && !shown().includes('The preset says'));
  act('p-mask-del', '0'); act('p-mask-del', '0'); ok('all masks removed: the first electrode is that of the preset again', pu.editing.draft.firstElectrode === 'P', pu.editing.draft.firstElectrode);
  el('syrVol').value = ''; act('p-capture'); ok('an empty field of the Recipe tab is "not set", not an empty text', pu.editing.draft.sequencer.syrVol === null, pu.editing.draft.sequencer.syrVol); el('syrVol').value = '5';
  act('p-leave'); act('p-yes');
  rx({ _rmr: 'library', op: 'state', change: 20, state: Object.assign(copy(pi.lib), { Frames: undefined, Change: 20 }) }); act('p-choose'); act('p-take-pi', EXAMPLE.name); act('p-confirm', 'masks'); has('checked by hand', shown(), 'Masks checked by hand');
  rx({ _rmr: 'library', op: 'state', change: 21, state: Object.assign(copy(pi.lib), { Change: 21 }) }); rx({ _rmr: 'library', op: 'state', change: 22, state: Object.assign(copy(pi.lib), { Frames: undefined, Change: 22 }) });
  ok('the library could tell in between: the masks must be checked again', shown().includes('Check the masks by hand') && !shown().includes('Masks checked by hand'));
  rx({ _rmr: 'library', op: 'state', change: 23, state: Object.assign(pi.lib, { Change: 23 }) }); act('p-choose'); act('p-take-pi', 'Made here'); wire.length = 0;

  // ---- the list
  act('p-edit'); act('p-hide'); has('off the list asks first', box(), 'Take Made here off the list?', 'It is not deleted'); act('p-yes'); same('hide', [last().op, last().name], ['hide', 'Made here']); answerAll();
  act('p-choose'); ok('it is under "Off the list"', box().indexOf('Made here') > box().indexOf('Off the list')); act('p-show', 'Made here'); same('and can come back', [last().op, last().name], ['show', 'Made here']); answerAll(); act('p-close');
  { const { format, formatVersion, name, revision, ...f } = copy(EXAMPLE); log.presets['My device'] = f; } act('p-choose'); has('a preset of this browser', box(), 'My device', 'on this screen only', 'Send to the Pi'); act('p-send', 'My device');
  same('sent as revision 1, under its name', [last().op, last().preset.name, last().preset.revision], ['save', 'My device', 1]); answerAll(); act('p-choose'); has('and then the Pi has the name', box(), 'The Pi has this name'); act('p-close');
  same('the Run Log that was set up before has the old copy still', JSON.stringify(log.device.preset), logged);

  ok('no G-code in all of this, except the page\'s own three questions after the reconnect', gcode.filter(c => !['M756', 'M211', 'M757'].includes(c)).length === 0, gcode);

  // ---- the way out of the page
  wire.length = gcode.length = 0;
  const Texts = ['', '1', '-1', 'filters', 'masks', 'elastomerMl', 'filter.spares 1', 'targetLayers 10', 'chuckTurn 10', 'pressX -10', '1 demo-P', 'layer', 'P', 'demo-P', 'Made here', 'My device'];
  const Dialogs = [null, { kind: 'devices' }, { kind: 'design', at: 0 }, { kind: 'spot', at: 0, touched: false, now: R.spot(0, 0, 0) }, { kind: 'hand', lines: [], missing: [], sign: '' }, { kind: 'sure', head: '', lines: [], yes: '', message: { _rmr: 'presets', op: 'hide', name: 'Old one' } }];
  const quiet = console.error; console.error = () => {};
  const out = [];
  for (const name of P.planActs.concat('p-pol-0')) for (const arg of Texts) for (const d of Dialogs) for (const edit of [false, true]) {
    ev('switchTab')('plan'); pu.dialog = d && copy(d); pu.notice = null; pu.editing = edit ? { base: preset(), draft: preset() } : null; pu.from = 'pi'; pu.name = EXAMPLE.name;
    try { act(name, arg); } catch (e) { /* a button that its dialog does not have; the tap handler catches it */ }
    out.push(...wire); answerAll();
  }
  console.error = quiet;
  ok('no button sends G-code, in any dialog', gcode.length === 0, gcode.slice(0, 5));
  ok('all that went out are messages of the two contracts', out.length > 20 && out.every(m => (m._rmr === 'presets' && ['get', 'save', 'hide', 'show'].includes(m.op)) || (m._rmr === 'library' && m.op === 'get') || m._rmr === 'state'), [...new Set(out.map(m => m._rmr + ' ' + m.op))]);
  const host = ev('rmrPanelsHost'); wire.length = 0;
  ok('the host passes nothing else', !host.send({ _rmr: 'state' }) && !host.send('M112') && !host.send({ _rmr: 'panel', action: 'start' }) && !host.send(null) && wire.length === 0, wire);
  connect(); rx(Object.assign({}, Greeting, { caps: ['state', 'library'], presets_error: 'The folder of the presets cannot be read.' })); wire.length = 0;
  ok('nor a preset to a bridge without presets', !host.send({ _rmr: 'presets', op: 'get' }) && wire.length === 0);
  pu.editing = pu.dialog = null; ev('switchTab')('plan'); has('which is said with the bridge\'s own words', shown(), 'This bridge has no device presets. The folder of the presets cannot be read.');

  // ---- a state that cannot be drawn, and a page without its calculation
  connect(); rx(Greeting); answerAll(); act('p-choose'); console.error = () => {}; rx({ _rmr: 'presets', op: 'state', change: 99, state: { Change: 99, Presets: [null] } }); console.error = quiet;
  ok('a broken state: said, and the page is not locked behind a dialog', shown().includes('cannot show the plan') && !P.dialogOpen(), shown());
  pi.change = 100; push(); ok('a good one brings it back', !shown().includes('cannot show'), shown().slice(0, 200));
  ev('processLine')('ok'); ok('the page still reads the machine', true);
  ev('useWS = false; ws = null; wsOwnPending = []'); ev('okLedgerReset')();
}

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
