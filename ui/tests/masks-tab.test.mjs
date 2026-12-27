// The Masks tab (issue #564), in both pages: what it draws from the library's state, and what it sends. The states are
// written here in the form of pi-panel/README.md, with invented masks. The bridge's side has its own tests
// (pi-panel/test_mask_service.py).
//
//   node ui/tests/masks-tab.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const same = (n, a, b) => ok(n, JSON.stringify(a) === JSON.stringify(b), a);

// ---- a written state
const Damm = ['0317598642', '7092154863', '4206871359', '1750983426', '6123045978', '3674209581', '5869720134', '8945362017', '9438617205', '2581436790'];
const ID = n => { const d = '20260105' + String(n).padStart(3, '0'); return '20260105-' + d.slice(8) + '-' + [...d].reduce((k, c) => +Damm[k][+c], 0); };
const digits = id => id.replace(/-/g, '');
const Nowhere = 'The records do not know where it is.';       // the service's sentence for a mask without a place
const Sensor = 'The storage tower is not connected.';
const mask = (n, more) => Object.assign({ Id: ID(n), Design: 'Example-P', Revision: 1, Polarity: 'P', FrameName: 'example-frame', FrameVersion: '1', State: 'printed', Place: 'out', Slot: null, Stamps: 0, LastCleaned: null, SeenBy: null, SeenAt: null, Turned: false, Note: '', NotUsable: ['It is out of the machine.'] }, more);
function library(count, masks, more) {
  const Slots = Array.from({ length: count }, (_, i) => ({ Slot: 'S' + (i + 1), Rack: 'Group ' + (1 + Math.floor(i / 13)), Id: null, Holds: 'never looked at', Why: '', SeenBy: null, SeenAt: null }));
  for (const m of masks) if (m.Place === 'library') { m.NotUsable = m.NotUsable.filter(t => !/out of the machine/.test(t)); Object.assign(Slots.find(s => s.Slot === m.Slot), { Id: m.Id, Holds: 'mask', SeenBy: m.SeenBy, SeenAt: m.SeenAt }); }
  return Object.assign({ Change: 7, Designs: [{ Design: 'Example-P', Revision: 1, Polarity: 'P', Number: 1 }, { Design: 'Example-P', Revision: 2, Polarity: 'P', Number: 1 }, { Design: 'Fine-N', Revision: 1, Polarity: 'N', Number: 2 }],
    Masks: masks, Slots, InHand: [], Blocked: '', Relearn: null, Frames: [['example-frame', '1']], Machine: { StackSize: 40, StrokeMm: 20 }, Lacks: { Read: [Sensor], Run: [Sensor] } }, more);
}
const At = '2026-01-05T14:12:09-05:00';
const usual = () => library(39, [
  mask(1, { Place: 'library', Slot: 'S1', SeenBy: 'camera', SeenAt: At, Stamps: 12 }),
  mask(2, { Place: 'library', Slot: 'S2', SeenBy: 'hand', SeenAt: At, Design: 'Fine-N', Polarity: 'N' }),
  mask(3, { Place: 'library', Slot: 'S3', Turned: true, NotUsable: ['It lies turned in its slot.'] }),
  mask(4), mask(5, { State: 'designed', Place: null, NotUsable: ['It is not marked as printed.'] }), mask(6, { State: 'retired', NotUsable: ['It is retired.'] })]);
const text = h => h.replace(/<[^>]*>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/&[a-z]+;|&#\d+;/g, ' ').replace(/\s+/g, ' ');
const buttons = h => [...h.matchAll(/<button[^>]*data-pn="([^"]*)"[^>]*data-arg="([^"]*)"([^>]*)>([\s\S]*?)<\/button>/g)].map(m => ({ act: m[1], arg: m[2], off: /disabled/.test(m[3]), text: text(m[4]).trim() }));

for (const FILE of process.argv.slice(2)) {
  const { ctx, ev, el } = loadUI(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const P = ev('rmrPanels'), ui = P.ui;

  // ---- drawing, from a view alone
  const view = (state, more, u) => Object.assign({ link: 'on', offered: true, why: '', state, waiting: false, noList: false, closed: '', ui: Object.assign({ view: 'slots', slot: null, id: null, filter: '', placing: null, dialog: null, notice: null }, u) }, more);
  const page = (...a) => P.masksPage(view(...a)), said = (...a) => text(page(...a)), has = (n, h, ...t) => ok(n, t.every(x => h.includes(x)), h.slice(0, 900));
  for (const [name, more, words] of [
    ['USB', { link: 'usb' }, 'does not use the Pi bridge'], ['no connection', { link: 'off' }, 'Not connected to the Pi'],
    ['no greeting yet', { link: 'wait', offered: false }, 'Asking the Pi'], ['a bridge without a library', { offered: false, why: 'library.json is broken.' }, 'This bridge has no mask library. library.json is broken.'],
    ['a bridge that sends no list', { noList: true }, 'No answer from the Pi']]) {
    const h = page(null, more);
    ok(`${name}: one line says so, with no grid`, text(h).includes(words) && !h.includes('pn-slot'), text(h));
  }
  for (const n of [1, 24, 39, 80]) {
    const s = library(n, []), h = page(s), tiles = buttons(h).filter(b => b.act === 'slot');
    same(`${n} slots, in the state's order`, tiles.map(b => b.arg), s.Slots.map(r => r.Slot));
    same(`${n} slots: the groups of the state`, [...h.matchAll(/<div class="pn-h"><span>([^<]*)</g)].map(m => m[1]), [...new Set(s.Slots.map(r => r.Rack))]);
    has(`${n} slots: the count`, text(h), `0 of ${n} slots hold a known mask`);
  }
  let s = usual(), h = page(s);
  has('the line about what the machine lacks is the state\'s own', text(h), 'The machine cannot read its slots yet. ' + Sensor, 'by hand');
  has('without Lacks it says that this bridge moves no masks', said(Object.assign(usual(), { Lacks: undefined })), 'This bridge cannot move masks.');
  has('with nothing missing it still offers no reading', said(Object.assign(usual(), { Lacks: { Read: [], Run: [] } })), 'This page cannot start or pause a reading yet.');
  ok('Read all slots is there and off, in each case', [[Sensor], []].every(l => buttons(page(Object.assign(usual(), { Lacks: { Read: l } }))).find(b => b.text === 'Read all slots').off));
  ok('a tile says its state in words and signs, not by color alone', /aria-label="Slot S3: Example-P r1, not usable"/.test(h) && /class="pn-slot bad"[^>]*data-arg="S3"[\s\S]*?&#9888;/.test(h) && /pn-pol N">N</.test(h));
  h = said(s, {}, { slot: 'S1' });
  has('the card of a mask', h, 'S1: Example-P r1', ID(1), 'the camera, 5 Jan', '14:12', 'Stamps 12', 'Ready to use.', 'I took it out', 'Another mask is in', 'Read again', 'I cleaned it', 'Broken or worn');
  has('a mask entered by hand', said(s, {}, { slot: 'S2' }), 'Entered by hand: the camera checks it at its next pick');
  has('a mask that cannot be used, with the state\'s reason', said(s, {}, { slot: 'S3' }), 'The machine will not use it. It lies turned in its slot.');
  has('a mask outside', said(s, {}, { id: ID(4), view: 'all' }), 'out of the machine', 'Put it into a slot');
  has('a mask that is not printed', said(s, {}, { id: ID(5), view: 'all' }), 'It is printed', 'The print failed');
  ok('a retired mask has no buttons to load it', !said(s, {}, { id: ID(6), view: 'all' }).includes('Put it into a slot'));
  has('a slot that nobody has looked at', said(s, {}, { slot: 'S9' }), 'never looked at', 'I put a mask in', 'The slot is empty', 'Read this slot');
  Object.assign(s.Slots[9], { Holds: 'unknown', Why: 'The tag cannot be read.', SeenBy: 'camera', SeenAt: At });
  has('a slot with an unknown mask', said(s, {}, { slot: 'S10' }), 'unknown mask', 'The tag cannot be read. Seen by the camera', 'I know which mask it is');
  Object.assign(s.Slots[10], { Holds: 'empty', SeenBy: 'hand', SeenAt: At });
  ok('an empty slot is not offered as empty again', !said(s, {}, { slot: 'S11' }).includes('The slot is empty'));
  has('the list of all masks', said(s, {}, { view: 'all' }), ID(5), 'not printed yet', 'retired', 'slot S1', 'All designs');
  ok('a filter shows one design', !said(s, {}, { view: 'all', filter: 'Fine' }).includes(ID(1)) && said(s, {}, { view: 'all', filter: 'Fine' }).includes(ID(2)));
  has('an empty library', said(library(24, []), {}, { view: 'all' }), 'The library has no masks yet.');
  const nasty = library(1, [mask(7, { Place: 'library', Slot: 'S1', Note: '<img src=x onerror=1>' })]); nasty.Slots[0].Rack = '"><b>x';
  ok('text from the library is never read as HTML', !/<img|"><b>x/.test(page(nasty, {}, { slot: 'S1' })));

  // ---- a reading, from Relearn and its Report
  const scan = more => Object.assign({ State: 'running', Why: '', Started: At, Slots: s.Slots.map(r => r.Slot), All: true, Now: 'S4', Done: [{ Slot: 'S1' }, { Slot: 'S2' }, { Slot: 'S3' }],
    Report: { Empty: [], Unreadable: [], Turned: [], UnknownId: [], SeenTwice: [], Moved: [], New: [], Left: [], NotFound: null, Read: 3, Of: 39 } }, more);
  const reading = (more, u) => { const q = usual(); q.Relearn = scan(more); return page(q, {}, u); };
  h = reading();
  has('a reading: how far it is', text(h), 'Reading the masks', '3 of 39', 'Slot S4 is being read', 'In danger, press the E-STOP at the top: it works.', Sensor);
  ok('pause is there and off, outlined, and never says Stop', /<button[^>]*pn-btn pause wide"[^>]*disabled>/.test(h) && !/\bstop\b/i.test(text(h).replace(/E-STOP/g, '')), text(h));
  ok('while it reads, the list cannot be moved', buttons(reading({}, { slot: 'S1' })).filter(b => /took it out|Another mask/.test(b.text)).every(b => b.off));
  has('pausing', text(reading({ State: 'stopping' })), 'Pausing after this mask');
  has('stopped in between', text(reading({ State: 'stopped', Why: 'A person paused it.', Now: null })), 'A person paused it. 3 of 39 slots are read. The others keep their old records.', 'Go on', 'Close this list');
  ok('stopped by a fault: marked as one', /pn-say err"><b>The camera gave no picture\./.test(reading({ State: 'fault', Why: 'The camera gave no picture.', Now: null })));
  has('done, with nothing to look at', text(reading({ State: 'done', Now: null, Done: Array(39).fill({}) })), 'All slots read. Everything is as recorded.');
  h = text(reading({ State: 'done', Now: null, Done: Array(39).fill({}), Report: { Empty: [{ Slot: 'S5', Recorded: ID(1) }, { Slot: 'S12', Recorded: ID(4) }, { Slot: 'S13', Recorded: null }, { Slot: 'S18', Recorded: ID(5) }], Unreadable: [{ Slot: 'S14', Recorded: null }], Turned: [{ Slot: 'S3', Id: ID(3) }], UnknownId: [{ Slot: 'S15', Tag: '123', Recorded: ID(1) }],
    SeenTwice: [{ Id: ID(2), Slots: ['S16', 'S17'] }], Moved: [{ Id: ID(1), From: 'S5', Slot: 'S1' }], New: [{ Id: ID(2), Slot: 'S2' }], Left: [], NotFound: [{ Id: ID(4), Slot: 'S12' }], Read: 39, Of: 39 } }));
  has('done, with each kind of finding', h, 'to look at', 'S18 is empty', 'The tag in S14 cannot be read', 'The mask in S3 lies turned', 'The tag in S15 is no mask in the records', 'was read in slots S16 and S17', 'was found in S1 It was recorded in S5', 'was found in S2', 'was found nowhere', 'Close this list', '1 thing to look at');
  ok('an empty slot that was empty before is no finding, nor one whose mask has its own row', !/S13 is empty|S5 is empty|S12 is empty/.test(h), h);
  has('only corrected records: nothing is left to do', text(reading({ State: 'done', Now: null, Done: Array(39).fill({}), Report: { Empty: [{ Slot: 'S5', Recorded: ID(1) }], Moved: [{ Id: ID(1), From: 'S5', Slot: 'S1' }], NotFound: [] } })), 'All slots read. Nothing is left to do.', 'was found in S1');

  // ---- a mask in the hand when the machine stopped
  const lost = usual(); lost.Blocked = `Say first where mask ${ID(8)} is: it was on the fork, from slot S20, when the machine stopped.`; lost.InHand = [{ Id: ID(8), Place: 'fork', Slot: 'S20', Lost: true }];
  h = page(lost);
  ok('a mask on the fork after a restart: the banner stands above everything', h.startsWith('<div class="pn-say err">') && text(h).includes('It is back in slot S20') && text(h).includes('I took it out') && text(h).includes(lost.Blocked), text(h).slice(0, 400));

  // ---- the link
  const wire = [], gcode = ev('globalThis.__gcode = []'), toasts = ev('globalThis.__toasts = []'), timers = [];
  ev('sendCmd = (c) => { globalThis.__gcode.push(c); }'); ev('showToast = (m) => { globalThis.__toasts.push(String(m)); }');
  ev('globalThis.WebSocket = { OPEN: 1 }');
  if (/Touch/.test(FILE)) ctx.location.protocol = 'http:'; else el('transportSel').value = 'ws';      // the page came from the Pi
  const realTimeout = ctx.setTimeout;
  ctx.setTimeout = (f, ms, ...a) => (ms === 10000 ? (timers.push(f), timers.length) : realTimeout(f, ms, ...a));
  ctx.clearTimeout = id => { if (typeof id === 'number' && id <= timers.length) timers[id - 1] = null; else clearTimeout(id); };
  const noAnswer = () => { const f = timers.filter(Boolean).at(-1); f(); };      // the newest 10 s wait runs out
  const connect = () => { wire.length = 0; ctx.__wire2 = wire; ev('useWS = true; ws = { readyState: 1, send: s => { globalThis.__wire2.push(JSON.parse(s)); } }; isConnected = true'); ev('setConnected(true)'); };
  const rx = m => ev('handleWSMessage')(JSON.stringify(m)), lib = m => rx(Object.assign({ _rmr: 'library' }, m)), asked = () => wire.filter(m => m._rmr === 'library'), last = () => asked().at(-1);
  const Greeting = { _rmr: 'status', serial: 'open', port: 'none', caps: ['state', 'library', 'presets'] };
  const shown = () => text(el('pnMasks').innerHTML), box = () => text(el('pnDialog').innerHTML), Quiet = m => { const { req, change_id, ...rest } = m; return rest; };

  connect();
  rx({ _rmr: 'status', serial: 'open', port: 'none' });
  ok('an old bridge without caps gets no message', wire.length === 0, wire);
  ev('switchTab')('masks');
  has('and the tab says that it has no library', shown(), 'This bridge has no mask library.');
  ok('nothing is sent by opening the tab', wire.length === 0, wire);
  connect();
  rx(Object.assign({}, Greeting, { caps: ['state'], library_error: 'The settings file is wrong.' }));
  has('the greeting\'s library_error is shown', shown(), 'The settings file is wrong.');
  ok('and no get is sent', asked().length === 0, asked());

  connect(); rx(Greeting);
  same('after a greeting that offers the library, one get', asked().map(m => m.op), ['get']);
  has('while it waits', shown(), 'Asking the Pi for its list');
  lib({ op: 'get', req: last().req, ok: true, change: 7, state: usual() });
  has('then the list', shown(), '3 of 39 slots hold a known mask');
  // The USB drop: the bridge says so without caps. Before #564 both pages then forgot what the bridge offers.
  rx({ _rmr: 'status', serial: 'closed' });
  ok('the serial port is lost: the library stays', shown().includes('3 of 39 slots') && P.view().offered, shown());
  same('the page still knows what the bridge offers', ev('bridgeCaps'), Greeting.caps);
  wire.length = 0; ev('panelStateSync(true)');
  ok('and still tells it whether a run is open', wire.some(m => m._rmr === 'state'), wire);
  rx({ _rmr: 'status', serial: 'open', port: 'none' });
  ok('the port is back: still there, and no second get', shown().includes('3 of 39 slots') && asked().length === 0);
  wire.length = 0; connect();
  ok('a new connection starts empty', ev('bridgeCaps').length === 0 && P.state === null && wire.length === 0);
  rx(Greeting); lib({ op: 'get', req: last().req, ok: true, change: 7, state: usual() });
  lib({ op: 'state', change: 7, state: Object.assign(usual(), { Lacks: { Read: [], Run: [] } }) });
  has('a state with the same number is drawn too', shown(), 'This page cannot start or pause a reading yet.');
  lib({ op: 'state', change: 7, state: usual() });

  // ---- a change: nothing on the screen before the answer
  const act = P.act, clear = () => { wire.length = 0; };
  const state2 = f => { const q = usual(); q.Change = 8; f(q); return q; };
  clear(); act('slot', 'S1'); act('out', ID(1));
  same('I took it out: the message', Quiet(last()), { _rmr: 'library', op: 'remove', change: 7, id: ID(1) });
  ok('it has a req and a change_id', !!last().req && /^page-[0-9a-f]{24}$/.test(last().change_id), last());
  has('before the answer the list is as it was', shown(), 'S1: Example-P r1', 'Waiting for the Pi');
  act('empty', 'S9'); act('sure-retired', ID(1)); act('type-id', '');
  ok('and a second change must wait', asked().length === 1 && !ui.dialog);
  const gone = state2(q => { q.Slots[0].Id = null; q.Slots[0].Holds = 'empty'; Object.assign(q.Masks[0], { Place: 'out', Slot: null }); });
  lib({ op: 'state', change: 8, state: gone });
  lib({ op: 'remove', req: last().req, ok: true, change: 8, id: ID(1) });
  ok('after it, the new state', shown().includes('2 of 39 slots') && !shown().includes('Waiting for the Pi') && toasts.at(-1) === 'Recorded as taken out.', toasts);
  act('deselect');

  // confirm, with the service's own sentence, and the same message again
  clear(); act('pick', 'S2');
  has('which mask is in: the list, without the one that is there', box(), 'Which mask is in S2?', ID(1), ID(4));
  ok('no mask that is gone, and not the one in the slot', !box().includes(ID(6)) && !box().includes(ID(2)), box());
  act('put', ID(4));
  const first = last();
  same('the message', Quiet(first), { _rmr: 'library', op: 'add', change: 8, id: ID(4), slot: 'S2' });
  lib({ op: 'add', req: first.req, ok: false, confirm: `S2 holds mask ${ID(2)}. Is it out?` });
  has('confirm: the sentence, and both answers', box(), `S2 holds mask ${ID(2)}. Is it out?`, 'No, change nothing', 'Yes, it is in S2');
  lib({ op: 'state', change: 9, state: Object.assign(gone, { Change: 9 }) });
  has('a new state does not close the question', box(), 'Is it out?');
  act('yes');
  same('yes: the same message with confirm', (({ req, ...m }) => m)(last()), (({ req, ...m }) => Object.assign(m, { confirm: true }))(first));
  lib({ op: 'add', req: last().req, ok: false, stale: true, error: 'The library has changed since you looked.', state: Object.assign(usual(), { Change: 10 }) });
  has('stale: it says so', box(), 'The library has changed', 'The library has changed since you looked.');
  ok('and the new state is drawn', P.state.Change === 10 && shown().includes('3 of 39 slots'));
  act('notice-ok'); ok('tapped away, nothing is left open', !P.dialogOpen(), ui);
  clear(); act('pick', 'S2'); act('put', ID(4)); lib({ op: 'add', req: last().req, ok: false, confirm: 'Is it out?' }); act('close');
  ok('no: nothing more is sent', asked().length === 1 && !P.dialogOpen());

  // choose, error
  clear(); act('pick', 'S9'); act('put', ID(4));
  lib({ op: 'add', req: last().req, ok: false, choose: [{ Id: ID(4), Design: 'Example-P', Revision: 1, Polarity: 'P', State: 'printed', Place: 'out', Slot: null }, { Id: ID(1), Design: 'Example-P', Revision: 1, Polarity: 'P', State: 'printed', Place: 'library', Slot: 'S1' }] });
  has('choose: the list of the service', box(), 'Which mask?', ID(4), ID(1));
  const before = last(); act('chosen', ID(1));
  ok('the choice goes out with its ID, as a new change', last().id === ID(1) && last().slot === 'S9' && last().change_id !== before.change_id, last());
  lib({ op: 'add', req: last().req, ok: false, error: 'That mask is retired.' });
  has('error: the service\'s sentence, until it is tapped away', box(), 'Not recorded', 'That mask is retired.');
  act('notice-ok'); act('close');

  // no answer
  clear(); act('slot', 'S1'); act('out', ID(1));
  const silent = last(); noAnswer();
  has('no answer in 10 s', box(), 'No answer from the Pi. Look at the list before you try again.');
  same('then it asks for the list', asked().map(m => m.op), ['remove', 'get']);
  lib({ op: 'get', req: last().req, ok: true, change: 11, state: Object.assign(usual(), { Change: 11 }) });
  act('notice-ok'); act('out', ID(1));
  ok('a repeat has the same change_id, so it cannot count twice', last().change_id === silent.change_id && last().req !== silent.req && last().change === 11, last());
  noAnswer(); lib({ op: 'get', req: last().req, ok: true, change: 11, state: Object.assign(usual(), { Change: 11 }) }); act('notice-ok'); act('out', ID(1));
  ok('and so has the next repeat', last().change_id === silent.change_id);
  lib({ op: 'remove', req: last().req, ok: true, change: 11, already: true });
  ok('already recorded: it says so', /recorded before/.test(toasts.at(-1)), toasts.at(-1));
  // The change was recorded, its answer got lost, and somebody put the mask back. Now the same tap is a new change.
  act('out', ID(1)); const swallowed = last(); noAnswer();
  lib({ op: 'get', req: last().req, ok: true, change: 12, state: Object.assign(usual(), { Change: 12 }) }); lib({ op: 'state', change: 13, state: Object.assign(usual(), { Change: 13 }) });
  act('notice-ok'); act('out', ID(1));
  ok('after another change of the library a repeat is a new change', last().op === 'remove' && last().change_id !== swallowed.change_id && last().change === 13, last());
  // The get after it gets no answer either: the list is marked as old.
  noAnswer(); noAnswer(); act('notice-ok');
  has('no answer to the get, with a list on the screen: it may be old', shown(), 'This list may be old.', 'Ask again', '3 of 39 slots');
  act('ask-again'); lib({ op: 'get', req: last().req, ok: true, change: 11, state: Object.assign(usual(), { Change: 11 }) });
  ok('with an answer that line is gone', !shown().includes('may be old'));
  act('out', ID(1)); ok('and the next one has its own', last().change_id !== silent.change_id);
  ev('setConnected(false)');
  has('the link is lost before an answer', box(), 'The connection to the Pi was lost before it answered.');
  ok('the grid is gone with it', shown().includes('Not connected to the Pi'), shown());
  act('notice-ok');
  connect(); rx(Greeting); noAnswer();
  has('no answer to the get', shown(), 'No answer from the Pi. The list of the masks did not come.');
  clear(); act('ask-again'); lib({ op: 'get', req: last().req, ok: true, change: 7, state: usual() });
  has('ask again', shown(), '3 of 39 slots');

  // a question that comes while another tab is open waits there
  const home = /Touch/.test(FILE) ? 'jog' : 'manual';
  clear(); act('pick', 'S2'); act('put', ID(4)); ev('switchTab')(home);
  lib({ op: 'add', req: last().req, ok: false, confirm: 'Is it out?' });
  ok('a question under another tab: a message says that nothing is recorded', /Not recorded yet/.test(toasts.at(-1)) && !P.dialogOpen(), toasts.at(-1));
  ev('switchTab')('masks'); ok('and the question is there', P.dialogOpen() && box().includes('Is it out?'), box()); act('close');

  // final and unasked by the service: the page asks
  for (const [button, op, words] of [['sure-void', 'void', 'Did the print fail?'], ['sure-retired', 'retired', 'Retire this mask?']]) {
    clear(); act(button, ID(5));
    ok(`${op}: a question first, nothing sent`, asked().length === 0 && box().includes(words) && box().includes('cannot be undone'), box());
    act('close'); ok(`${op}: no`, asked().length === 0 && !P.dialogOpen());
    act(button, ID(5)); act('yes');
    same(`${op}: yes`, Quiet(last()), { _rmr: 'library', op, id: ID(5), change: 7 });
    lib({ op, req: last().req, ok: true, change: 7, id: ID(5) });
  }
  for (const [button, arg, want] of [['printed', ID(5), { op: 'printed', id: ID(5) }], ['cleaned', ID(1), { op: 'cleaned', id: ID(1) }], ['empty', 'S9', { op: 'remove', slot: 'S9' }]]) {
    clear(); act(button, arg); const { _rmr, change, ...got } = Quiet(last());
    same(`${button}: the message`, got, want);
    lib({ op: want.op, req: last().req, ok: true, change: 7 });
  }
  // a mask that is outside, put into the slot that is tapped
  clear(); act('place', ID(4)); has('put it into a slot: tap one', shown(), 'Tap the slot that you put it in.');
  act('slot', 'S30'); same('the tapped slot', Quiet(last()), { _rmr: 'library', op: 'add', change: 7, id: ID(4), slot: 'S30' });
  lib({ op: 'add', req: last().req, ok: true, change: 7, id: ID(4) }); ok('then the tap is done', ui.placing === null && ui.slot === 'S30');
  // after a restart with a mask on the fork
  lib({ op: 'state', change: 7, state: lost });
  clear(); act('back-in', 'S20'); same('it is back in its slot', Quiet(last()), { _rmr: 'library', op: 'put_back', change: 7, slot: 'S20' });
  lib({ op: 'put_back', req: last().req, ok: true, change: 7 });
  clear(); act('lost-out', 'S20'); same('I took it out', Quiet(last()), { _rmr: 'library', op: 'remove', change: 7, id: ID(8) });
  lib({ op: 'remove', req: last().req, ok: true, change: 7 });
  const bare = usual(); bare.Blocked = 'Say first where the mask is.'; bare.InHand = [{ Id: null, Place: 'fork', Slot: 'S20', Lost: true }]; lib({ op: 'state', change: 7, state: bare });
  clear(); act('lost-out', 'S20'); same('a mask that nobody identified: by its slot', Quiet(last()), { _rmr: 'library', op: 'remove', change: 7, slot: 'S20' });
  lib({ op: 'remove', req: last().req, ok: false, confirm: 'Is the fork empty?' }); has('the question names the mask, not only the slot', box(), 'Did you take the mask of slot S20 out?', 'Is the fork empty?'); act('close');
  bare.InHand[0].Slot = 'Z9'; lib({ op: 'state', change: 7, state: bare });
  ok('its slot is not in the settings any more: one way out is left', !shown().includes('I took it out') && shown().includes('It is back in slot Z9'));
  clear(); act('back-in', 'Z9'); same('and it names no slot, which the Pi would refuse', Quiet(last()), { _rmr: 'library', op: 'put_back', change: 7 });
  lib({ op: 'put_back', req: last().req, ok: true, change: 7 });
  lib({ op: 'state', change: 7, state: usual() });
  act('pick', 'S3'); ok('a turned mask can be put into its own slot again', box().includes(ID(3))); act('close');

  // ---- the ID, and a record for a mask that the library does not know
  const type = t => { act('key', 'C'); [...t].forEach(c => act('key', c)); };
  act('type-id', 'S9'); type(digits(ID(4)));
  has('a known ID', box(), ID(4), 'Example-P r1, out of the machine', 'This mask is in S9');
  type(digits(ID(4)).slice(0, 11) + (+digits(ID(4))[11] + 1) % 10);
  ok('a wrong check digit: said at once, no record offered, no button', box().includes('one of the digits is mistyped') && !box().includes('New record') && buttons(el('pnDialog').innerHTML).find(b => b.act === 'id-ok').off, box());
  const noDate = '20261399001'; type(noDate + [...noDate].reduce((k, c) => +Damm[k][+c], 0));
  ok('no date: no record', box().includes('not a date') && !box().includes('New record'), box());
  type('20260105000' + [...'20260105000'].reduce((k, c) => +Damm[k][+c], 0)); ok('counter 000: no record', box().includes('starts at 001') && !box().includes('New record'), box());
  const none = Object.assign(usual(), { Frames: [] }); lib({ op: 'state', change: 7, state: none }); type(digits(ID(9)));
  ok('the settings name no frame: said, no record', box().includes('name no frame') && !box().includes('New record'), box());
  lib({ op: 'state', change: 7, state: usual() });
  has('an unknown ID', box(), 'The library has no mask with this ID.', 'New record for this mask');

  clear(); act('new-start');
  has('which design', box(), 'Which design is it?', ID(9), 'in slot S9', 'Example-P', 'Fine-N', 'Another design');
  act('new-design', 'Fine-N'); has('a known design offers its revisions and the next', box(), 'Revision 1', 'Revision 2', 'A new one'); ok('and no more', !box().includes('Revision 3'));
  act('new-revision', '2');
  has('the frame is always asked, also when there is only one', box(), 'Which frame does this mask have?', 'example-frame', 'None of these');
  ok('nothing is chosen, and no button goes on without an answer', ui.dialog.frame === null && !buttons(el('pnDialog').innerHTML).some(b => b.act === 'new-make'));
  act('new-frame', '0');
  has('the last screen', box(), ID(9), 'Fine-N', 'Revision 2', 'N negative', 'example-frame, version 1', 'Slot S9', 'Compare this with the mask. It cannot be corrected later. If the mask generator made this mask, it cannot send its own record later.', 'Back', 'Make the record');
  act('new-back'); ok('back asks for the frame again, with nothing chosen', ui.dialog.step === 'frame' && ui.dialog.frame === null);
  act('new-frame', '0');
  ok('nothing was sent before the last button', asked().length === 0, asked());
  act('new-make');
  same('the record', Quiet(last()), { _rmr: 'library', op: 'new_mask', change: 7, id: ID(9), design: 'Fine-N', revision: 2, polarity: 'N', frame_name: 'example-frame', frame_version: '1', slot: 'S9' });
  const made = last(); lib({ op: 'new_mask', req: made.req, ok: false, confirm: 'S9 holds another mask. Is it out?' });
  has('the slot is not empty: the service asks', box(), 'Is it out?', 'Yes, it is in S9');
  act('yes'); ok('yes: the same record with confirm', last().confirm === true && last().change_id === made.change_id && last().id === ID(9));
  lib({ op: 'new_mask', req: last().req, ok: true, change: 7, id: ID(9), not_usable: [] });
  ok('made: the slot is shown', ui.slot === 'S9' && !P.dialogOpen());

  act('type-id', ''); type(digits(ID(9))); act('new-start'); act('new-other');
  const name = v => { ui.dialog.name = v; act('none'); return box(); }, next = () => buttons(el('pnDialog').innerHTML).find(b => b.act === 'new-named');
  ok('one text field, near the top', /<h3[^>]*>Name of the design<\/h3><div[^>]*><input type="text"/.test(el('pnDialog').innerHTML));
  ok('no name: no next', next().off);
  ok('without -P or -N another name is wanted', /must end in -P or -N/.test(name('Wide')) && next().off, box());
  ok('a space is refused', /Use only letters/.test(name('Wide 2-P')) && next().off);
  act('new-named'); ok('and next does nothing then', ui.dialog.step === 'name');
  ok('-P is positive, said large', /Positive/.test(name('Wide-P')) && el('pnDialog').innerHTML.includes('pn-bigpol') && !next().off);
  ok('-n2 is negative', /Negative/.test(name('Wide-n2')));
  ok('a name that the library has gets its design', /has this design/.test(name('fine-n')));
  act('new-named'); ok('written as the library writes it, and its revisions are asked', ui.dialog.name === 'Fine-N' && ui.dialog.step === 'revision'); act('new-back');
  name('Wide-N'); act('new-named'); ok('a new design is revision 1, without a question', ui.dialog.step === 'frame' && ui.dialog.revision === 1);
  clear(); act('new-frame', '0'); has('without a slot it says what that means', box(), 'does not know where it is'); act('new-make');
  same('a new design without a slot', Quiet(last()), { _rmr: 'library', op: 'new_mask', change: 7, id: ID(9), design: 'Wide-N', revision: 1, polarity: 'N', frame_name: 'example-frame', frame_version: '1' });
  lib({ op: 'new_mask', req: last().req, ok: false, stale: true, error: 'The library has changed since you looked.', state: Object.assign(usual(), { Change: 12 }) });
  act('notice-ok'); has('stale: the answers are still there', box(), 'Wide-N', 'Make the record');
  act('new-make'); ok('and the next try names the new state', last().change === 12);
  const added = Object.assign(usual(), { Change: 13 }); added.Masks.push(mask(9, { Design: 'Wide-N', Polarity: 'N', Place: null, NotUsable: [Nowhere] }));
  lib({ op: 'state', change: 13, state: added }); lib({ op: 'new_mask', req: last().req, ok: true, change: 13, id: ID(9), not_usable: [Nowhere] });
  has('made: the mask is shown, with why it cannot be used yet', shown(), 'Wide-N r1', 'The machine will not use it. ' + Nowhere, 'Put it into a slot');
  clear(); act('type-id', ''); type(digits(ID(10))); act('new-start'); act('new-design', 'Fine-N'); act('new-revision', '1'); act('new-noframe');
  ok('None of these: no record, and why', asked().length === 0 && box().includes('This frame does not fit the machine.'), box());
  act('notice-ok'); ok('and it is over', !P.dialogOpen());
  // Somebody else makes the same new revision while the last screen is open. The record cannot be corrected, so ask again.
  clear(); act('type-id', ''); type(digits(ID(10))); act('new-start'); act('new-design', 'Fine-N'); act('new-revision', '2'); act('new-frame', '0');
  const taken = usual(); taken.Change = 20; taken.Designs.push({ Design: 'Fine-N', Revision: 2, Polarity: 'N', Number: 2 }); lib({ op: 'state', change: 20, state: taken });
  ok('a new revision that somebody else made meanwhile: the page asks for the revision again', ui.dialog.step === 'revision' && box().includes('was made by somebody else') && box().includes('Revision 3') && ui.dialog.frame === null, box());
  act('new-revision', '2'); act('new-frame', '0'); lib({ op: 'state', change: 21, state: Object.assign(taken, { Change: 21 }) });
  ok('chosen as a known one it stays', ui.dialog.step === 'last');
  taken.Masks.push(mask(10)); lib({ op: 'state', change: 22, state: Object.assign(taken, { Change: 22 }) });
  ok('somebody else recorded the same mask: the form ends', ui.dialog === null && box().includes('has a record for ' + ID(10)), box());
  act('notice-ok'); lib({ op: 'state', change: 7, state: usual() });

  // ---- the page around it
  ev('switchTab')('masks'); act('type-id', ''); ok('a dialog is open', P.dialogOpen());
  ev('switchTab')(ev("typeof tabNames") === 'undefined' ? 'manual' : 'jog');
  ok('another tab closes it, and the sticky header with it', !P.dialogOpen() && el('pnDialog').innerHTML === '' && !ev('document.body').classList.contains('pn-open'));
  clear(); lib({ nonsense: true }); lib({ op: 'state', change: 14, state: { Change: 14 } }); ev('switchTab')('masks');
  has('a state without its lists is drawn as an empty one', shown(), '0 of 0 slots');
  // A state that cannot be drawn must not leave the rest of the page locked behind a dialog.
  const behind = { matches: () => false, inert: false }; ev('document').body.children.push(behind);
  lib({ op: 'state', change: 7, state: usual() }); act('type-id', ''); ok('the page behind a dialog is out of reach', behind.inert === true);
  const loud = console.error; console.error = () => {}; lib({ op: 'state', change: 15, state: { Change: 15, Slots: [null], Masks: [null] } }); console.error = loud;
  ok('a state that cannot be drawn: the dialog is gone, the page is free, and the tab says so', behind.inert === false && !P.dialogOpen() && el('pnDialog').innerHTML === '' && shown().includes('cannot show the list'), shown());
  ev('document').body.children.pop(); lib({ op: 'state', change: 7, state: usual() }); has('and a good state brings the list back', shown(), '3 of 39 slots');
  ev('processLine')('ok'); ok('the page still reads the machine', true);

  // ---- no G-code, from any button in any state
  ev('switchTab')('masks'); lib({ op: 'state', change: 7, state: lost }); wire.length = 0; gcode.length = 0;
  for (const name of P.acts) for (const arg of ['', 'S1', 'S20', ID(1), ID(5), '1', '0', 'all']) {
    for (const d of [null, { kind: 'pick', slot: 'S1' }, { kind: 'id', typed: digits(ID(4)), slot: 'S9' }, { kind: 'new', id: ID(9), slot: null, step: 'last', name: 'Wide-N', revision: 1, frame: ['f', '1'] }, { kind: 'sure', head: '', lines: [], yes: '', message: { _rmr: 'library', op: 'void', id: ID(5), change: 7 } }]) {
      ui.dialog = d && Object.assign({}, d); ui.notice = null;
      const quiet = console.error; console.error = () => {};
      try { act(name, arg); } catch (e) { /* a button that its dialog does not have; the tap handler catches it */ } finally { console.error = quiet; }
      const m = asked().at(-1); if (P.view().waiting) lib({ op: m.op, req: m.req, ok: true, change: 7 });
    }
  }
  ok('no button sends G-code', gcode.length === 0, gcode);
  ok('all that went out are library messages of the contract', wire.length > 20 && wire.every(m => m._rmr === 'library' && ['get', 'add', 'remove', 'put_back', 'printed', 'void', 'retired', 'cleaned', 'new_mask'].includes(m.op)), [...new Set(wire.map(m => m._rmr + ' ' + m.op))]);
  const host = ev('rmrPanelsHost'); wire.length = 0;
  ok('the host passes nothing else', !host.send({ _rmr: 'state' }) && !host.send('M112') && !host.send({ cmd: 'G28' }) && !host.send(null) && wire.length === 0, wire);
  ev('useWS = false'); ok('nor anything by USB', !host.send({ _rmr: 'library', op: 'get' }) && wire.length === 0);
  ev('useWS = false; ws = null; wsOwnPending = []'); ev('okLedgerReset')();
}

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
