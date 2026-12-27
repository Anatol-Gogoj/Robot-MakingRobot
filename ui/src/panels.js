// The panels that both control pages share: the Masks tab (issue #564) and the Plan tab (issue #566). tools/sync_panels.py
// pastes this file and panels.css into RMR_Controller.html and RMR_Touch.html. Edit them here, never in a page.
//
// The Masks tab shows the mask library that the Pi keeps, and sends a person's corrections to it. The Plan tab shows what
// a run of N devices needs, as rmrPlan (run_plan.js) works it out, keeps the device presets on the Pi, and sets up the
// Process Sequencer and a Run Log for a run by hand. The messages are described in pi-panel/README.md, "The mask library"
// and "The device presets". Rules that must stay true:
//   - No G-code. The only way out is host.send(), which passes library and preset messages to a bridge that offered them.
//   - Escape is the E-STOP. This file never handles that key and never stops it.
//   - Nothing on the screen changes before the Pi has answered.
//   - Slots, racks, frames, the machine's numbers and what it lacks come from the state. This file names none of them.
//   - The Plan tab works out nothing itself: every number in it comes from rmrPlan.
//
// The page gives it window.rmrPanelsHost:
//   link()          'usb' (no bridge), 'off' (bridge not connected), 'wait' (no greeting yet) or 'on'
//   caps()          what the bridge's greeting offered
//   why(kind)       why the bridge has no 'library' or no 'presets', or ''
//   send(message)   true when it went out
//   busy()          a run, a program or a hold is open in this page
//   openTab(name)   'masks' or 'recipe', the page's own tab with that content
//   browserPresets()  the Run Log's presets of this browser, by name
//   recipe()        the settings of the Process Sequencer now, or null
//   setUp(run)      rmrLog.setUpRun: the new Run Log's ID, or '' when it was refused
//   toast(text, kind), log(text)
const rmrPanels = (() => {
  'use strict';
  const WaitMs = 10000;            // how long to wait for an answer
  const RepeatMs = 600000;         // how long a request without an answer keeps its change_id
  const ClosedKey = 'rmr.panels.readingClosed';

  // ---------------------------------------------------------------- small helpers
  const esc = v => String(v === null || v === undefined ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const list = v => (Array.isArray(v) ? v : []);
  const base = name => String(name).replace(/-[PN]\d*$/i, '');
  const short = m => m.Design + ' r' + m.Revision;
  const title = m => m.Id + ' (' + short(m) + ')';
  const gone = m => m.State === 'void' || m.State === 'retired';

  // The time as the Pi wrote it, in the Pi's own time zone: 2026-12-22T14:12:09-05:00 is "22 Dec, 14:12".
  function when(text) {
    const t = /^(\d{4})-(\d\d)-(\d\d)T(\d\d:\d\d)/.exec(text || '');
    if (!t) return text ? String(text) : '';
    const month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][t[2] - 1] || t[2];
    return +t[3] + ' ' + month + (+t[1] === new Date().getFullYear() ? '' : ' ' + t[1]) + ', ' + t[4];
  }

  // Not crypto.randomUUID: a page served over plain http does not have it.
  function newId() {
    const b = new Uint8Array(12);
    if (typeof crypto !== 'undefined' && crypto.getRandomValues) crypto.getRandomValues(b);
    else for (let i = 0; i < b.length; i++) b[i] = Math.floor(Math.random() * 256);
    return 'page-' + Array.from(b, x => x.toString(16).padStart(2, '0')).join('');
  }

  // The check digit of a label's ID (Damm). Only to say at once that a digit is mistyped; the Pi checks every ID itself.
  const Damm = ['0317598642', '7092154863', '4206871359', '1750983426', '6123045978', '3674209581', '5869720134', '8945362017', '9438617205', '2581436790'];
  const mistyped = digits => [...digits].reduce((d, c) => +Damm[d][+c], 0) !== 0;
  // The first eight digits are the day the ID was made.
  function noDay(t) { const d = new Date(Date.UTC(+t.slice(0, 4), t.slice(4, 6) - 1, +t.slice(6, 8))); return d.getUTCFullYear() !== +t.slice(0, 4) || d.getUTCMonth() !== t.slice(4, 6) - 1; }
  const asId = t => t.slice(0, 8) + (t.length > 8 ? '-' + t.slice(8, 11) : '') + (t.length > 11 ? '-' + t.slice(11) : '');

  // ---------------------------------------------------------------- what is known, and what the operator is doing
  let host = null;
  let counter = 0;
  let open = null;                 // the open tab of this file ('masks' or 'plan'), or null
  let closed = '';                 // the reading whose list was closed on this screen
  const ui = { view: 'slots', slot: null, id: null, filter: '', placing: null, dialog: null, notice: null };
  // The Plan tab. from: 'pi' or 'browser'. conf: what the operator said is ready, for the preset in its key. editing: { base
  // (the preset as the Pi had it, or null for a new one), draft }.
  const pu = { from: '', name: '', devices: 1, conf: null, notes: true, editing: null, dialog: null, notice: null };

  const maskById = (s, id) => list(s.Masks).find(m => m.Id === id) || null;
  const rowOf = (s, slot) => list(s.Slots).find(r => r.Slot === slot) || null;
  const lostIn = s => list(s.InHand).filter(c => c.Lost);
  const scanKey = c => [c.Started, c.State, list(c.Done).length].join('|');
  const isReading = s => !!s.Relearn && (s.Relearn.State === 'running' || s.Relearn.State === 'stopping');

  // Why the machine cannot read its slots, in the bridge's own words, or null when it can.
  function cannotRead(s) {
    if (!s.Lacks || !Array.isArray(s.Lacks.Read)) return ['This bridge cannot move masks.', ''];
    return s.Lacks.Read.length ? ['The machine cannot read its slots yet.', s.Lacks.Read.join(' ')] : null;
  }
  const NoStart = 'This page cannot start or pause a reading yet.';
  // The one place that decides about the buttons of a reading. No message for them exists yet, so all of them are off.
  const reader = s => ({ off: true, why: (cannotRead(s) || [NoStart]).join(' ').trim() });

  // ---------------------------------------------------------------- drawing: text from a view, no DOM
  // view: { link, offered, why, state, ui, waiting, noList, closed }
  const button = (text, act, arg, cls, off) => '<button type="button" class="pn-btn ' + (cls || '') + '" data-pn="' + act + '" data-arg="' + esc(arg) + '"' + (off ? ' disabled' : '') + '>' + text + '</button>';
  const say = (kind, head, text, more) => '<div class="pn-say ' + kind + '"><b>' + esc(head) + '</b> ' + esc(text) + (more || '') + '</div>';
  const sign = m => (m.Polarity === 'N' ? '<span class="pn-pol N">N</span>' : '<span class="pn-pol P">P</span>');

  function masksPage(v) {
    if (v.link === 'usb') return say('no', 'No mask library here.', 'This page does not use the Pi bridge. The library is kept on the Pi. Open the page from the Pi to see and change it.');
    if (v.link === 'off') return say('no', 'Not connected to the Pi.', 'The library is kept on the Pi. It shows here as soon as the page is connected.');
    if (v.link === 'on' && !v.offered) return say('no', 'This bridge has no mask library.', v.why);
    if (!v.state) return v.noList ? say('no', 'No answer from the Pi.', 'The list of the masks did not come.', '<div class="pn-bar">' + button('Ask again', 'ask-again', '') + '</div>')
      : say('', 'Asking the Pi for its list of the masks.', '');
    const s = v.state, u = v.ui, reading = isReading(s), cannot = cannotRead(s), slots = list(s.Slots);
    let h = '';
    if (v.noList) h += say('no', 'This list may be old.', 'The Pi did not answer when the page asked for it.', '<div class="pn-bar">' + button('Ask again', 'ask-again', '') + '</div>');
    if (s.Blocked) {
      h += say('err', 'The machine stopped with a mask on the ' + [...new Set(lostIn(s).map(c => c.Place))].join(' and on the ') + '.', s.Blocked + ' Until then it moves no mask.', lostIn(s).map(c =>
        '<div class="pn-bar">' + button('It is back in slot ' + esc(c.Slot), 'back-in', c.Slot, '', v.waiting) +
        (c.Id || rowOf(s, c.Slot) ? button('I took it out', 'lost-out', c.Slot, 'quiet', v.waiting) : '') +
        '<span class="pn-dim">' + (c.Id ? 'Mask ' + esc(c.Id) : 'A mask that nobody has identified') + ', on the ' + esc(c.Place) + '</span></div>').join(''));
    }
    const placing = u.placing && maskById(s, u.placing);
    if (placing) h += say('ok', 'Tap the slot that you put it in.', 'Mask ' + title(placing) + '.', '<div class="pn-bar">' + button('Cancel', 'place-cancel', '', 'quiet') + '</div>');
    if (cannot) h += say('', cannot[0], (cannot[1] ? cannot[1] + ' ' : '') + 'You can keep the list by hand.');
    h += '<div class="pn-bar"><div class="pn-seg" role="group" aria-label="View">' +
      [['slots', 'Slots'], ['all', 'All masks']].map(k => '<button type="button" aria-pressed="' + (u.view === k[0]) + '" data-pn="view" data-arg="' + k[0] + '">' + k[1] + '</button>').join('') + '</div>' +
      '<span class="grow pn-dim">' + slots.filter(r => r.Holds === 'mask').length + ' of ' + slots.length + ' slots hold a known mask' + '<span class="pn-wait" role="status">' + (v.waiting ? 'Waiting for the Pi' : '') + '</span></span>' +
      button('Enter an ID', 'type-id', '', 'quiet', v.waiting) + button('Read all slots', 'none', '', '', reader(s).off) + '</div>';
    if (!cannot && reader(s).off) h += '<p class="pn-dim pn-gap">' + esc(reader(s).why) + '</p>';
    h += '<div class="pn-cols"><div>' + (u.view === 'all' ? allMasks(s, u) : slotGroups(s, u)) + '</div><div class="pn-side" data-keep="side" tabindex="-1">' + side(v) + '</div></div>';
    return h;
  }

  function slotGroups(s, u) {
    const racks = [];
    list(s.Slots).forEach(r => { let g = racks.find(k => k.name === r.Rack); if (!g) racks.push(g = { name: r.Rack, rows: [] }); g.rows.push(r); });
    return racks.map(g => '<div class="pn-h"><span>' + esc(g.name) + '</span><small>' + g.rows.length + (g.rows.length === 1 ? ' slot' : ' slots') + '</small></div><div class="pn-slots">' + g.rows.map(r => tile(s, u, r)).join('') + '</div>').join('') +
      '<div class="pn-key"><span><i class="pn-pol P">P</i> positive</span><span><i class="pn-pol N">N</i> negative</span><span><i class="pn-mark">&#9888;</i> not usable</span><span><i class="pn-mark">?</i> unknown mask</span><span>dashed: no mask</span></div>';
  }

  function tile(s, u, r) {
    const m = r.Id ? maskById(s, r.Id) : null, scan = s.Relearn, reading = isReading(s);
    let cls = 'pn-slot', what, mark = '', label;
    if (r.Holds === 'mask' && m) {
      const bad = list(m.NotUsable).length > 0;
      what = (bad ? '<i class="pn-mark">&#9888;</i> ' : '') + esc(base(m.Design)) + ' r' + esc(m.Revision);
      label = short(m) + (bad ? ', not usable' : ''); mark = sign(m); if (bad) cls += ' bad';
    } else if (r.Holds === 'away') { what = 'taken out'; label = r.Why; mark = '<i class="pn-mark">&#8593;</i>'; cls += ' empty'; }
    else if (r.Holds === 'unknown') { what = 'unknown'; label = 'unknown mask'; mark = '<i class="pn-mark">?</i>'; cls += ' bad'; }
    else { cls += ' empty'; what = r.Holds === 'empty' ? 'empty' : 'not read'; label = r.Holds === 'empty' ? 'empty' : 'never looked at'; }
    if (u.slot === r.Slot) cls += ' sel';
    if (reading && scan.Now === r.Slot) cls += ' now';
    if (reading && !list(scan.Slots).includes(r.Slot)) cls += ' dim';
    const done = scan && scan.State !== 'done' && list(scan.Done).some(d => d.Slot === r.Slot) ? ' <i class="pn-mark ok">&#10003;</i>' : '';
    return '<button type="button" class="' + cls + '" data-pn="slot" data-arg="' + esc(r.Slot) + '" aria-pressed="' + (u.slot === r.Slot) + '" aria-label="Slot ' + esc(r.Slot) + ': ' + esc(label) + '"><span class="top"><span class="name">' + esc(r.Slot) + done + '</span>' + mark + '</span><span class="what">' + what + '</span></button>';
  }

  const placeOf = m => (m.State === 'void' ? 'the print failed' : m.State === 'retired' ? 'retired' : '');
  const whereIs = m => (m.Place === 'library' ? 'slot ' + m.Slot : m.Place === 'fork' ? 'on the fork' : m.Place === 'head' ? 'on the head' : m.Place === 'out' ? 'out of the machine' : 'place not known');
  function maskRow(m, act, off) {
    const facts = [m.State === 'designed' ? 'not printed yet' : placeOf(m), m.State === 'designed' && !m.Place ? '' : whereIs(m), (m.Stamps || 0) + ' stamps'].filter(Boolean);
    return '<button type="button" class="pn-row" data-pn="' + act + '" data-arg="' + esc(m.Id) + '"' + (off ? ' disabled' : '') + '>' + sign(m) + '<span class="pn-main">' + esc(short(m)) + '<small><span class="pn-mono">' + esc(m.Id) + '</span> &middot; ' + facts.map(esc).join(' &middot; ') + '</small></span>' +
      (m.Place === 'library' && list(m.NotUsable).length ? '<i class="pn-mark" title="not usable">&#9888;</i>' : '') + '</button>';
  }
  function chips(s, u) {
    const names = [...new Set(list(s.Masks).map(m => base(m.Design)))].sort();
    return names.length < 2 ? '' : '<div class="pn-bar">' + [''].concat(names).map(d => '<button type="button" class="pn-btn ' + (u.filter === d ? '' : 'quiet') + '" aria-pressed="' + (u.filter === d) + '" data-pn="filter" data-arg="' + esc(d) + '">' + (d ? esc(d) : 'All designs') + '</button>').join('') + '</div>';
  }
  const fits = (u, m) => !u.filter || base(m.Design) === u.filter;
  const byName = (a, b) => (a.Design < b.Design ? -1 : a.Design > b.Design ? 1 : a.Revision - b.Revision || (a.Id < b.Id ? -1 : 1));
  const NoMasks = '<p class="pn-dim">The library has no masks yet.</p>';
  const allMasks = (s, u) => (list(s.Masks).length ? chips(s, u) + '<div class="pn-rows">' + list(s.Masks).filter(m => fits(u, m)).sort(byName).map(m => maskRow(m, 'mask')).join('') + '</div>' : NoMasks);

  const by = who => ({ camera: 'the camera', hand: 'a person', machine: 'the machine' }[who] || '');
  function side(v) {
    const s = v.state, u = v.ui, scan = s.Relearn, row = u.slot === null ? null : rowOf(s, u.slot);
    const m = u.id ? maskById(s, u.id) : row && row.Id ? maskById(s, row.Id) : null;
    const showScan = scan && (isReading(s) || scanKey(scan) !== v.closed);
    const back = showScan ? button('Back to the reading', 'deselect', '', 'quiet wide') : '';
    if (m) return maskCard(v, m) + back;
    if (row) return slotCard(v, row) + back;
    if (showScan) return scanCard(s, scan);
    return '<div class="pn-panel"><div class="pn-title">' + (u.view === 'all' ? 'Tap a mask' : 'Tap a slot') + '</div><p class="pn-dim pn-gap">You see what lies where, and you can say that you took a mask out or put one in.</p>' +
      '<p class="pn-dim"><b>Read all slots</b>: the machine takes out every mask, reads its tag with the camera and puts it back.</p>' +
      (scan ? '<div class="pn-gap"></div>' + button('Show the last reading', 'scan-show', '', 'quiet wide') : '') + '</div>';
  }

  function maskCard(v, m) {
    const s = v.state, bad = list(m.NotUsable), inSlot = m.Place === 'library', held = m.Place === 'fork' || m.Place === 'head', off = v.waiting || isReading(s);
    const facts = [['ID', '<span class="pn-mono">' + esc(m.Id) + '</span>'], ['Where', esc(whereIs(m))], ['Known from', m.SeenBy ? esc(by(m.SeenBy) + ', ' + when(m.SeenAt)) : 'never seen'], ['Stamps', esc(m.Stamps || 0)], ['Cleaned', m.LastCleaned ? esc(when(m.LastCleaned)) : 'never']];
    if (m.Note) facts.push(['Note', esc(m.Note)]);
    const acts = [];
    if (inSlot) acts.push(button('I took it out', 'out', m.Id, '', off), rowOf(s, m.Slot) ? button('Another mask is in', 'pick', m.Slot, '', off) : '', button('Read again', 'none', '', 'quiet', reader(s).off));
    else if (!held && !gone(m)) acts.push(button('Put it into a slot', 'place', m.Id, 'full', off));
    if (m.State === 'designed') acts.push(button('It is printed', 'printed', m.Id, '', v.waiting), button('The print failed', 'sure-void', m.Id, 'quiet', v.waiting));
    if (m.State === 'printed') acts.push(button('I cleaned it', 'cleaned', m.Id, 'quiet', v.waiting), button('Broken or worn', 'sure-retired', m.Id, 'quiet' + (inSlot ? ' full' : ''), v.waiting));
    return '<div class="pn-panel"><div class="pn-title">' + sign(m) + '<span>' + (inSlot ? esc(m.Slot) + ': ' : '') + esc(short(m)) + '</span></div><dl class="pn-facts">' + facts.map(f => '<dt>' + f[0] + '</dt><dd>' + f[1] + '</dd>').join('') + '</dl>' +
      (bad.length ? say('no', 'The machine will not use it.', bad.join(' ')) : say('ok', 'Ready to use.', '')) +
      (inSlot && m.SeenBy === 'hand' ? '<p class="pn-dim pn-gap">Entered by hand: the camera checks it at its next pick, before the head touches it.</p>' : '') + '<div class="pn-acts">' + acts.join('') + '</div></div>';
  }

  function slotCard(v, r) {
    const off = v.waiting || isReading(v.state), unknown = r.Holds === 'unknown', empty = r.Holds === 'empty', away = r.Holds === 'away';
    const seen = r.SeenBy ? ' ' + (r.SeenBy === 'hand' ? 'Entered by a person, ' : 'Seen by ' + by(r.SeenBy) + ', ') + when(r.SeenAt) + '.' : '';
    return '<div class="pn-panel"><div class="pn-title"><span>' + esc(r.Slot) + ': ' + (unknown ? 'unknown mask' : empty ? 'empty' : away ? 'its mask is taken out' : 'never looked at') + '</span></div><p class="pn-dim pn-gap">' + esc((r.Why || (empty || away ? '' : 'Nobody has said what is in this slot.')) + seen) + '</p>' +
      (unknown ? say('no', 'The machine will not use it.', 'It also puts no other mask into this slot.') : '') +
      (away ? '' : '<div class="pn-acts">' + button(unknown ? 'I know which mask it is' : 'I put a mask in', 'pick', r.Slot, 'full', off) + (empty ? '' : button('The slot is empty', 'empty', r.Slot, 'quiet', off)) + button('Read this slot', 'none', '', 'quiet', reader(v.state).off) + '</div>') + '</div>';
  }

  // The list of a reading, from its Report. Each row: { icon, text, more, slot or id, solved, info }. info: only told, nothing to do.
  function findings(s, scan) {
    const r = scan.Report || {}, out = [], name = id => { const m = maskById(s, id); return m ? title(m) : 'mask ' + id; };
    const had = id => (id ? 'The records had ' + name(id) + ' here. ' : ''), holds = slot => (rowOf(s, slot) || {}).Holds;
    list(r.SeenTwice).forEach(f => out.push({ icon: '2', text: 'The ID ' + f.Id + ' was read ' + (list(f.Slots).length > 1 ? 'in slots ' + f.Slots.join(' and ') : 'twice, once in slot ' + list(f.Slots)[0]), more: 'Two masks cannot have the same ID. The machine uses neither.', slot: list(f.Slots)[0], solved: list(f.Slots).every(k => holds(k) !== 'unknown') }));
    list(r.Unreadable).forEach(f => out.push({ icon: '?', text: 'The tag in ' + f.Slot + ' cannot be read', more: had(f.Recorded) + 'Clean or replace the tag, or say which mask it is.', slot: f.Slot, solved: holds(f.Slot) !== 'unknown' }));
    list(r.UnknownId).forEach(f => out.push({ icon: '?', text: 'The tag in ' + f.Slot + ' is no mask in the records', more: had(f.Recorded) + 'It says ' + f.Tag + '.', slot: f.Slot, solved: holds(f.Slot) !== 'unknown' }));
    list(r.Turned).forEach(f => { const m = maskById(s, f.Id); out.push({ icon: '\u21bb', text: 'The mask in ' + f.Slot + ' lies turned', more: 'Take it out and load it with the label ear to the front.', slot: f.Slot, solved: !(m && m.Turned && m.Slot === f.Slot) }); });
    // A complete reading knows which masks are nowhere. Before that, a mask that left its slot may still turn up.
    const missing = Array.isArray(r.NotFound) ? r.NotFound : null;
    list(missing || r.Left).forEach(f => { const m = maskById(s, f.Id); out.push({ icon: '!', text: (m ? short(m) : 'A mask') + (missing ? ' was found nowhere' : ' is not in its slot'), more: 'Mask ' + f.Id + (f.Slot ? ', recorded in ' + f.Slot : '') + '.' + (missing ? '' : ' It may still turn up in another slot.'), id: f.Id, solved: !!(m && m.Place) }); });
    list(r.Moved).forEach(f => { const m = maskById(s, f.Id); out.push({ icon: '\u2192', text: (m ? short(m) : 'Mask ' + f.Id) + ' was found in ' + f.Slot, more: 'It was recorded in ' + f.From + '. The records are corrected.', slot: f.Slot, info: true }); });
    list(r.New).forEach(f => { const m = maskById(s, f.Id); out.push({ icon: '+', text: (m ? short(m) : 'Mask ' + f.Id) + ' was found in ' + f.Slot, more: 'The records did not have it in the machine. They are corrected.', slot: f.Slot, info: true }); });
    const told = list(r.Moved).concat(list(r.Left), list(missing)).map(f => f.Id);       // those rows name the slot already
    list(r.Empty).filter(f => f.Recorded && !told.includes(f.Recorded)).forEach(f => out.push({ icon: '0', text: f.Slot + ' is empty', more: had(f.Recorded) + 'The records are corrected.', slot: f.Slot, info: true }));
    return out;
  }

  function scanCard(s, c) {
    const done = list(c.Done).length, of = list(c.Slots).length, all = findings(s, c), todo = all.filter(f => !f.solved && !f.info).length;
    const rows = !all.length ? '' : '<div class="pn-h pn-gap"><span>' + (c.State !== 'done' ? 'Found so far' : todo ? 'Look at these' : 'What it found') + '</span><small>' + all.length + '</small></div><div class="pn-rows">' + all.map(f =>
      '<button type="button" class="pn-row" data-pn="' + (f.slot ? 'show-slot' : 'mask') + '" data-arg="' + esc(f.slot || f.id) + '"><span class="pn-tick' + (f.solved || f.info ? '' : ' no') + '" aria-hidden="true">' + (f.solved ? '&#10003;' : f.icon) + '</span><span class="pn-main">' + esc(f.text) + '<small>' + (f.solved ? 'Settled since then. ' : '') + esc(f.more) + '</small></span></button>').join('') + '</div>';
    const count = done + ' of ' + of;
    if (isReading(s)) {
      const pct = of ? Math.round(100 * done / of) : 0, stopping = c.State === 'stopping';
      return '<div class="pn-panel"><div class="pn-dim">' + (stopping ? 'Pausing after this mask' : 'Reading the masks') + '</div><div class="pn-big">' + count + '</div><div class="pn-prog" role="progressbar" aria-label="Slots read" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '"><i style="width:' + pct + '%"></i></div>' +
        '<p class="pn-gap">' + (c.Now ? 'Slot <b>' + esc(c.Now) + '</b> is being read.' : 'Going to the next slot.') + '</p>' +
        button(stopping ? 'Putting the mask back' : '<span aria-hidden="true">&#10074;&#10074;</span> Pause after this mask', 'none', '', 'pause wide', reader(s).off) +
        '<p class="pn-dim pn-gap">Pause lets the machine finish the mask that it holds. ' + esc(reader(s).why) + ' In danger, press the E-STOP at the top: it works. Nothing can be moved in the list until the reading ends.</p>' + rows + '</div>';
    }
    const close = button('Close this list', 'scan-close', '', 'quiet wide');
    if (c.State === 'done') return '<div class="pn-panel">' + say(todo ? 'no' : 'ok', (c.All ? 'All slots read.' : count + ' slots read.') + (todo ? ' ' + todo + (todo === 1 ? ' thing' : ' things') + ' to look at.' : ''), !all.length ? 'Everything is as recorded.' : todo ? '' : 'Nothing is left to do.') + rows + '<div class="pn-gap"></div>' + close + '</div>';
    return '<div class="pn-panel">' + say(c.State === 'fault' ? 'err' : 'no', c.Why || 'The reading stopped.', count + ' slots are read. The others keep their old records.') +
      '<div class="pn-acts">' + button('Go on', 'none', '', '', reader(s).off) + button('Close this list', 'scan-close', '', 'quiet') + '</div><p class="pn-dim pn-gap">' + esc(reader(s).why) + '</p>' + rows + '</div>';
  }

  // ---------------------------------------------------------------- a new record, for a mask that the library does not know
  // The dialog: { kind: 'new', id, slot, step, name, revision, frame }. Steps: design, name, revision, frame, last.
  // Nothing is filled in for the operator, because a record cannot be corrected later and the machine trusts its frame.
  const NameRule = /^[A-Za-z0-9][A-Za-z0-9_-]{0,23}$/;          // as mask_library.py has it
  const revisionsOf = (s, name) => list(s && s.Designs).filter(d => String(d.Design).toLowerCase() === String(name).toLowerCase()).sort((a, b) => a.Revision - b.Revision);
  function polarityOf(s, name) { const known = revisionsOf(s, name)[0], end = /-([PN])[0-9]*$/i.exec(name); return known ? known.Polarity : end && NameRule.test(name) ? end[1].toUpperCase() : ''; }
  function nameLine(s, name) {
    const pol = polarityOf(s, name), known = revisionsOf(s, name)[0];
    if (pol) return '<span class="pn-bigpol">' + sign({ Polarity: pol }) + '<b>' + (pol === 'P' ? 'Positive' : 'Negative') + '</b></span>' + (known ? '<p>The library has this design. The next step asks for the revision.</p>' : '<p>A new design. It starts at revision 1.</p>');
    return '<p>' + (!name ? 'The name must end in -P for a positive or -N for a negative mask, as in Example-P.' : !NameRule.test(name) ? 'Use only letters, digits, hyphens and underscores, up to 24. The first one is a letter or a digit.' : 'The name must end in -P or -N. Without that, the library does not take it.') + '</p>';
  }
  function newRecord(v) {
    const s = v.state, d = v.ui.dialog, off = v.waiting || !s, back = button('Back', 'new-back', '', 'quiet', v.waiting), cancel = button('Cancel', 'close', '', 'quiet', v.waiting);
    const idLine = '<p class="pn-dim">New record for the mask <span class="pn-mono">' + esc(d.id) + '</span>' + (d.slot ? ' in slot ' + esc(d.slot) : '') + '</p>';
    const row = (act, arg, mark, text, small) => '<button type="button" class="pn-row" data-pn="' + act + '" data-arg="' + esc(arg) + '"' + (off ? ' disabled' : '') + '>' + mark + '<span class="pn-main">' + esc(text) + (small ? '<small>' + esc(small) + '</small>' : '') + '</span></button>';
    if (d.step === 'design') {
      const names = [...new Set(list(s && s.Designs).map(k => k.Design))].sort();
      return dialogBox('Which design is it?', idLine + '<div class="pn-rows">' + names.map(n => row('new-design', n, sign(revisionsOf(s, n)[0]), n)).join('') + row('new-other', '', '', 'Another design', names.length ? 'It is not in this list' : 'The library has no designs yet') + '</div>', cancel, 'new-design');
    }
    // The field stands first, so that an on-screen keyboard does not cover it.
    if (d.step === 'name') return dialogBox('Name of the design', '<input type="text" class="pn-field" id="pnName" data-live="name" maxlength="24" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Name of the design" value="' + esc(d.name) + '"><div data-part="name" aria-live="polite">' + nameLine(s, d.name) + '</div>' + idLine, back + button('Next', 'new-named', '', '', off || !polarityOf(s, d.name)), 'new-name');
    if (d.step === 'revision') {
      const known = revisionsOf(s, d.name), next = known.length + 1;
      return dialogBox('Which revision of ' + d.name + '?', (d.note ? say('no', 'The library has changed.', d.note) : '') + idLine + '<div class="pn-rows">' + known.map(k => row('new-revision', k.Revision, '', 'Revision ' + k.Revision)).join('') + row('new-revision', next, '', 'Revision ' + next, 'A new one, which the library does not have yet') + '</div>', back, 'new-revision');
    }
    if (d.step === 'frame') return dialogBox('Which frame does this mask have?', idLine + '<div class="pn-rows">' + list(s && s.Frames).map((f, i) => row('new-frame', i, '', f[0], 'Version ' + f[1])).join('') + row('new-noframe', '', '', 'None of these') + '</div>', back, 'new-frame');
    const pol = polarityOf(s, d.name), facts = [['ID', '<span class="pn-mono">' + esc(d.id) + '</span>'], ['Design', esc(d.name)], ['Revision', esc(d.revision)], ['P or N', pol ? sign({ Polarity: pol }) + (pol === 'P' ? ' positive' : ' negative') : ''], ['Frame', esc(d.frame[0]) + ', version ' + esc(d.frame[1])], ['Slot', d.slot ? esc(d.slot) : 'none, so the library does not know where it is']];
    return dialogBox('Is everything right?', '<dl class="pn-facts big">' + facts.map(f => '<dt>' + f[0] + '</dt><dd>' + f[1] + '</dd>').join('') + '</dl><p>Compare this with the mask. It cannot be corrected later. If the mask generator made this mask, it cannot send its own record later.</p>' +
      (v.waiting ? '<p class="pn-dim" role="status">Waiting for the Pi</p>' : !s ? '<p class="pn-dim" role="status">Not connected to the Pi</p>' : ''), back + button('Make the record', 'new-make', '', '', off), 'new-last');
  }

  // ---------------------------------------------------------------- dialogs
  function dialogBox(head, body, foot, keep) {
    return '<div class="pn-over"><div class="pn-dialog" role="dialog" aria-labelledby="pnHead" tabindex="-1"><h3 id="pnHead">' + esc(head) + '</h3><div class="body" data-keep="' + keep + '" tabindex="-1">' + body + '</div><div class="foot">' + foot + '</div></div></div>';
  }
  const lines = texts => texts.map(t => '<p>' + esc(t) + '</p>').join('');
  function dialog(v) {
    const u = v.ui, d = u.dialog, s = v.state, off = v.waiting || !s;
    if (u.notice) return dialogBox(u.notice.head, lines([u.notice.text]), button('OK', 'notice-ok', ''), 'notice');
    if (!d) return '';
    const cancel = text => button(text, 'close', '', 'quiet', v.waiting), wait = v.waiting ? '<p class="pn-dim" role="status">Waiting for the Pi</p>' : !s ? '<p class="pn-dim" role="status">Not connected to the Pi</p>' : '';
    if (d.kind === 'ask' || d.kind === 'sure') return dialogBox(d.head, lines(d.lines) + wait, cancel('No, change nothing') + button(esc(d.yes), 'yes', '', '', off), d.kind);
    if (d.kind === 'choose') return dialogBox('Which mask?', '<p>The name fits more than one mask.</p><div class="pn-rows">' + d.list.map(m => maskRow(Object.assign({}, s && maskById(s, m.Id), m, { NotUsable: [] }), 'chosen', off)).join('') + '</div>' + wait, cancel('Cancel'), 'choose');
    if (d.kind === 'pick') {
      const some = s ? list(s.Masks).filter(m => fits(u, m) && !gone(m) && !(m.Place === 'library' && m.Slot === d.slot && !m.Turned)).sort((a, b) => (a.Place === 'library') - (b.Place === 'library') || byName(a, b)) : [];
      return dialogBox('Which mask is in ' + d.slot + '?', (s ? chips(s, u) + (some.length ? '<div class="pn-rows">' + some.map(m => maskRow(m, 'put', off)).join('') + '</div>' : list(s.Masks).length ? '<p class="pn-dim">No other mask fits.</p>' : NoMasks) : '') + wait, cancel('Cancel') + button('Type its ID', 'type-id', d.slot, '', off), 'pick');
    }
    if (d.kind === 'id') {
      const t = d.typed, full = t.length === 12, m = full && s ? maskById(s, asId(t)) : null;
      const fresh = full && s && !m && !mistyped(t) && !noDay(t) && t.slice(8, 11) !== '000', frames = fresh && list(s.Frames).length > 0;
      const text = !full ? 'Twelve digits, as on the label.' : mistyped(t) ? 'The check digit does not fit: one of the digits is mistyped.' : noDay(t) ? 'The first eight digits are not a date.' : t.slice(8, 11) === '000' ? 'The counter in the middle starts at 001.' : m ? short(m) + ', ' + whereIs(m) : s ? 'The library has no mask with this ID.' + (frames ? '' : ' It cannot get a record: the settings on the Pi name no frame.') : '';
      return dialogBox(d.slot ? 'ID of the mask in ' + d.slot : 'Enter a mask ID', '<div class="pn-id" aria-live="polite">' + (asId(t) || '&nbsp;') + '</div><p class="pn-idline' + (full && !m ? ' bad' : '') + '" role="status">' + (full && !m ? '<i class="pn-mark">&#9888;</i> ' : '') + esc(text) + '</p><div class="pn-pad">' +
        [...'123456789'].map(k => button(k, 'key', k, 'quiet', v.waiting)).join('') + button('Clear', 'key', 'C', 'quiet', v.waiting) + button('0', 'key', '0', 'quiet', v.waiting) + button('<span aria-label="Delete the last digit">&#9003;</span>', 'key', 'B', 'quiet', v.waiting) + '</div>' + wait,
        cancel('Cancel') + (frames ? button('New record for this mask', 'new-start', '', '', off) : button(d.slot ? 'This mask is in ' + esc(d.slot) : 'Show it', 'id-ok', '', '', off || !m)), 'id');
    }
    if (d.kind === 'new') return newRecord(v);
    return '';
  }

  // ---------------------------------------------------------------- the Plan tab: what is chosen, and what rmrPlan says about it
  // view: { link, offered, why, state (the presets), ui, waiting, sent (the preset of a save that waits), noList, library, hasLibrary, browser }
  const canPlan = () => { try { return !!rmrPlan; } catch (e) { return false; } };
  const same = (a, b) => String(a).trim().toLowerCase() === String(b).trim().toLowerCase();
  const onPi = (s, name) => list(s && s.Presets).find(p => same(p.Name, name)) || null;
  const titleOf = m => m.design + ' r' + m.revision;
  const copyOf = v => JSON.parse(JSON.stringify(v));
  const isSet = v => v !== null && v !== undefined && v !== '';
  const many = (n, one, more) => n + ' ' + (n === 1 ? one : more || one + 's');

  function chosenOf(v) {           // { from, name, preset, hidden }, or null
    const u = v.ui;
    if (!u.name) return null;
    const raw = u.from === 'browser' ? (Object.prototype.hasOwnProperty.call(v.browser, u.name) ? v.browser[u.name] : null) : (onPi(v.state, u.name) || {}).Preset;
    const preset = raw ? rmrPlan.load(raw, u.name.trim()) : null;
    return preset && { from: u.from, name: preset.name, preset, hidden: u.from === 'pi' && !!onPi(v.state, u.name).Hidden };
  }
  // The plan of what is chosen. The answers of the operator count only for the preset that they were given for.
  function planOf(v) {
    const c = chosenOf(v), s = v.library, m = (s && s.Machine) || {};
    if (!c) return null;
    const key = JSON.stringify(c.preset), given = v.ui.conf, conf = given && given.key === key ? given : {};
    const machine = { stackSize: m.StackSize, strokeMm: m.StrokeMm, frames: s ? s.Frames : undefined };
    const work = yes => rmrPlan.plan(c.preset, v.ui.devices, s || null, machine, yes);
    return { c, key, conf, old: !!given && given.key !== key, r: work(conf), bare: work({}) };      // bare: without any answer, for the rows that ask
  }
  // Why the machine cannot run a plan, in the bridge's own words. Empty: nothing is missing.
  function lacksToRun(v) {
    const s = v.library;
    if (!s) return ['Without the mask library of the Pi, this page does not know what the machine can do.'];
    return s.Lacks && Array.isArray(s.Lacks.Run) ? s.Lacks.Run : ['This bridge cannot move masks.'];
  }
  // The one place that decides about "Start the run". No message for it exists yet, so it is always off.
  const runner = v => { const why = lacksToRun(v); return { off: true, why: why.length ? why : ['This page cannot start a run yet.'] }; };

  // Why "Set up a run by hand" is off, or ''. What the plan still misses does not stop it: the question names that.
  function noHand(w) {
    const bad = rmrPlan.check(w.c.preset), blank = w.r.masks.filter(m => !m.polarity).map(titleOf);
    if (bad.length) return 'The preset has a problem: ' + bad.join(' ');
    if (!w.r.devices) return 'The number of devices is not valid.';
    if (blank.length) return 'Neither the preset nor the mask library says whether ' + blank.join(' and ') + (blank.length === 1 ? ' is' : ' are') + ' P or N.';
    if (!w.r.masks.length && w.r.electrodeLayers !== 0 && !['P', 'N'].includes(w.c.preset.firstElectrode)) return 'The preset names no masks, and it does not say whether the first electrode is P or N.';
    return '';
  }
  // What the Run Log gets: a frozen copy of the preset. It has no library, so P and N are written into the mask order here.
  // What a run by hand still misses. The thickness stops nothing, but without it every height in the Run Log is 0.
  const missingByHand = w => w.r.reasons.map(x => x.text).concat(numberAt(w.c.preset, 'thicknessUm') > 0 ? [] : ['The layer thickness is not set, so the Run Log cannot work out heights.']);
  function handRun(v, w) {
    const p = copyOf(w.c.preset);
    if (Array.isArray(p.maskOrder)) p.maskOrder.forEach((m, i) => { const e = rmrPlan.electrode(p, i + 1, v.library); if (e && e.polarity) m.polarity = e.polarity; });
    return { preset: rmrPlan.freeze(p), devices: w.r.devices, missing: missingByHand(w),
             masks: w.r.masks.map(m => ({ design: m.design, revision: m.revision, polarity: m.polarity, id: m.status === 'loaded' ? m.id : null, slot: m.status === 'loaded' ? m.slot : null })) };
  }

  // ---------------------------------------------------------------- the Plan tab: the page
  const tick = kind => '<span class="pn-tick' + (kind === 'ok' ? '' : ' no') + '" aria-hidden="true">' + (kind === 'ok' ? '&#10003;' : kind === 'ask' ? '?' : '!') + '</span>';
  const still = (kind, head, text, acts) => '<div class="pn-row still">' + tick(kind) + '<span class="pn-main">' + esc(head) + (text ? '<small>' + esc(text) + '</small>' : '') + '</span>' + (acts || '') + '</div>';
  const panel = (head, body) => '<div class="pn-panel"><div class="pn-h"><span>' + esc(head) + '</span></div>' + body + '</div>';
  const seg = (label, act, options, now, off) => '<div class="pn-seg" role="group" aria-label="' + esc(label) + '">' + options.map(o => '<button type="button" aria-pressed="' + (now === o[0]) + '" data-pn="' + act + '" data-arg="' + esc(o[0]) + '"' + (off ? ' disabled' : '') + '>' + esc(o[1]) + '</button>').join('') + '</div>';

  // Why only the presets of this browser are here, or ''.
  function noPresets(v) {
    const here = 'You can plan with the presets of this browser, but not change them here.';
    if (v.link === 'usb') return say('no', 'No connection to the Pi.', 'This page does not use the Pi bridge. ' + here + ' The masks cannot be checked.');
    if (v.link === 'off') return say('no', 'Not connected to the Pi.', here + ' The presets of the Pi show as soon as the page is connected.');
    if (v.link === 'on' && !v.offered) return say('no', 'This bridge has no device presets.', (v.why ? v.why + ' ' : '') + here);
    if (v.noList) return say('no', v.state ? 'These presets may be old.' : 'No answer from the Pi.', v.state ? 'The Pi did not answer when the page asked for them.' : 'Its presets did not come.', '<div class="pn-bar">' + button('Ask again', 'p-ask-again', '') + '</div>');
    return v.state ? '' : say('', 'Asking the Pi for its presets.', '');
  }
  // The way to fill in what the preset does not say. Only a preset on the Pi can be changed.
  function fillIn(v, c, wide) {
    if (c.from === 'pi') return button('Fill in the preset', 'p-edit', '', 'quiet' + (wide || ''), !v.state);
    return v.state && !onPi(v.state, c.name) ? button('Send to the Pi to change it', 'p-send', c.name, 'quiet' + (wide || ''), v.waiting) : '';
  }

  function planPage(v) {
    const u = v.ui;
    if (!canPlan()) return say('err', 'This page cannot plan.', 'A part of the page is missing (run_plan.js). The rest of the page works.');
    if (u.editing) return presetPage(v);
    const w = planOf(v), run = runner(v), lacks = '<span>' + esc(run.why.join(' ')) + '</span>', start = button('Start the run', 'none', '', 'go', run.off);
    const top = (kind, head, text) => '<div class="pn-verdict ' + kind + '">' + tick(kind) + '<div class="txt" role="status"><b>' + esc(head) + '</b>' + (text ? '<span>' + esc(text) + '</span> ' : '') + lacks + '</div>' + start + '</div>';
    const waiting = v.waiting ? '<p class="pn-dim pn-gap" role="status"><b>Waiting for the Pi</b></p>' : '';
    if (!w) {
      const lost = u.name ? 'The preset ' + u.name + ' is not here now.' : '';
      return noPresets(v) + top('no', 'Cannot start yet', (lost ? lost + ' ' : '') + 'Choose a device first.') + waiting + '<div class="pn-two"><div>' + panel('Device', (lost ? '<p class="pn-gap">' + esc(lost) + '</p>' : '') + button('Choose a device', 'p-choose', '', 'wide', v.waiting)) + '</div><div>' +
        panel('Before you start', '<p class="pn-dim">The list of masks, filters and elastomer shows here for the device and the number that you choose.</p>') + '</div></div>';
    }
    const r = w.r, c = w.c, p = c.preset, n = r.reasons.length, no = noHand(w);
    let h = noPresets(v) + (r.canStart ? top('ok', run.off ? 'Everything is ready, but the machine cannot run this yet' : 'Can start', '') : top('no', 'Cannot start yet', (n === 1 ? 'One thing is' : n + ' things are') + ' missing, marked below.')) + waiting;
    h += '<div class="pn-bar"><span class="grow pn-dim">' + (no ? '<b>Not possible by hand yet.</b> ' + esc(no) : 'Until then you can make these devices by hand. This copies the settings of the preset to the sequencer and opens a new Run Log with its P and N order. Nothing moves.') + '</span>' +
      (no ? fillIn(v, c) : '') + button('Set up a run by hand', 'p-hand', '', '', !!no) + '</div>';
    if (w.old) h += say('no', 'The preset has changed.', 'What you confirmed was for the preset as it was before. Look at the list again.');
    const step = by => button((by > 0 ? '+' : '&minus;') + Math.abs(by), 'p-dev', by, '', by < 0 ? u.devices <= 1 : u.devices >= rmrPlan.MAX_DEVICES);
    h += '<div class="pn-two"><div>' + panel('Device', '<button type="button" class="pn-row" data-pn="p-choose" data-arg=""' + (v.waiting ? ' disabled' : '') + '><span class="pn-main">' + esc(c.name) + '<small>revision ' + esc(p.revision) + (c.from === 'browser' ? ', in this browser only' : '') + (c.hidden ? ', off the list' : '') + (p.description ? ' &middot; ' + esc(p.description) : '') + '</small></span><span aria-hidden="true">&#9662;</span></button>' +
      '<div class="pn-gap"></div>' + (c.from === 'pi' ? button('Open the preset', 'p-edit', '', 'quiet wide', !v.state) : fillIn(v, c, ' wide')) +
      '<div class="pn-count"><b id="pnDevices">How many devices?</b><span class="pn-step" role="group" aria-labelledby="pnDevices">' + step(-10) + step(-1) + '<output>' + u.devices + '</output>' + step(1) + step(10) + '</span></div>') +
      panel('On the substrate', onSubstrate(p, r)) + '</div><div>' + panel('Before you start', '<div class="pn-rows">' + needs(v, w) + '</div>') + panel('During the run, the machine needs you', during(r)) + notes(v, r, c) + '</div></div>';
    return h;
  }

  // What the run needs. Problems of the preset come first, then the masks, then the two amounts, so that no row jumps away
  // under a finger that confirms one.
  function needs(v, w) {
    const r = w.r, c = w.c, f = r.filters, e = r.elastomer, conf = w.conf, rows = [];
    const why = code => (r.reasons.find(x => x.code === code) || {}).text, asks = code => w.bare.reasons.some(x => x.code === code);
    const toMasks = design => (v.hasLibrary ? button('Masks', 'p-masks', design, 'quiet') : '');
    r.reasons.filter(x => !['mask', 'masksNotChecked', 'filters', 'elastomer'].includes(x.code)).forEach(x => rows.push(still('no', x.text, '', x.code === 'library' ? toMasks('') : x.code === 'devices' ? '' : fillIn(v, c))));
    r.masks.forEach(m => {
      const text = m.text.slice(titleOf(m).length + 2), ok = m.status === 'loaded' || (m.status === 'notChecked' && conf.masks);
      rows.push('<div class="pn-row still">' + tick(ok ? 'ok' : m.status === 'notChecked' ? 'ask' : 'no') + (m.polarity ? sign({ Polarity: m.polarity }) : '') + '<span class="pn-main">Mask ' + esc(titleOf(m)) + '<small>' + esc(text.charAt(0).toUpperCase() + text.slice(1)) + '</small></span>' + (m.status === 'loaded' ? '' : toMasks(m.design)) + '</div>');
    });
    if (!r.masks.length && r.electrodeLayers !== 0) rows.push(still('ask', 'Masks', 'The preset does not name them.', fillIn(v, c)));
    if (asks('masksNotChecked')) rows.push(why('masksNotChecked') ? still('ask', 'Check the masks by hand', why('masksNotChecked'), button('I checked them', 'p-confirm', 'masks')) : still('ok', 'Masks checked by hand', 'You said that you checked them.', button('Undo', 'p-undo', 'masks', 'quiet')));
    if (asks('filters')) {
      const ok = !why('filters'), before = !ok && conf.filters ? 'You said that ' + conf.filters + (conf.filters === 1 ? ' is' : ' are') + ' ready. This plan needs more. ' : '';
      const recipe = f ? [f.spares ? f.used + ' and ' + many(f.spares, 'spare') : 'no spares', f.cntBlend, f.concentration, f.volumeMl ? f.volumeMl + ' mL each' : '', f.cntMl ? Math.ceil(f.cntMl) + ' mL in all' : ''].filter(Boolean).join(', ') + '.' : '';
      rows.push(still(ok ? 'ok' : 'ask', f ? many(f.total, 'filter') : 'Filters', (ok ? 'You said that they are ready. ' : before || (f ? 'Not confirmed yet. ' : why('filters') + ' ')) + recipe, ok ? button('Undo', 'p-undo', 'filters', 'quiet') : f ? button('They are ready', 'p-confirm', 'filters') : fillIn(v, c)));
    }
    if (asks('elastomer')) {
      const ok = !why('elastomer'), ml = r.prepareMl === null ? null : Math.ceil(r.prepareMl), before = !ok && conf.elastomerMl ? 'You said that ' + conf.elastomerMl + ' mL is ready. This plan needs more. ' : '';
      const doses = !e || ml === null ? '' : many(e.doses, 'dose') + ' of ' + e.doseMl + ' mL, prime ' + e.primeMl + ' mL and purge ' + e.purgeMl + ' mL, ' + (e.marginPct ? e.marginPct + ' % extra.' : 'nothing extra.') + (r.stamps ? '' : ' For one substrate: how many the run needs is not known.') + (e.each === null ? ' ' + r.lines.filter(x => /^Elastomer/.test(x)).join(' ') : '');
      rows.push(still(ok ? 'ok' : 'ask', ml === null ? 'Elastomer' : ml + ' mL of elastomer', (ok ? 'You said that it is ready. ' : before || (ml === null ? why('elastomer') + ' ' : 'Not confirmed yet. ')) + doses, ok ? button('Undo', 'p-undo', 'elastomerMl', 'quiet') : ml === null ? fillIn(v, c) : button('It is ready', 'p-confirm', 'elastomerMl')));
    }
    return rows.join('');
  }

  // Refills and syringe changes in the order in which they come. In each layer the dose comes before the stamps.
  function during(r) {
    const f = r.filters, e = r.elastomer, at = [], open = [], several = !r.stamps || r.stamps.substrates > 1, most = 40;
    const place = (c, what) => what + ' ' + c.layer + (several && r.stamps ? ', substrate ' + c.substrate : '');
    if (f && f.refills) f.refills.forEach(c => at.push({ c, late: 1, where: c.afterStamp === null ? place(c, 'After electrode layer') : 'After stamp ' + c.afterStamp + ' of ' + place(c, 'electrode layer'), text: 'Refill the cartridge stack' }));
    else open.push('The refills of the cartridge stack are not worked out.');
    if (!e || e.each === null || !e.strokeMm || !e.mmPerMl || !e.ways[0].fits) open.push('The syringe changes are not worked out.');
    else e.ways[0].changes.forEach((c, i) => at.push({ c, late: 0, where: place(c, 'After dielectric layer'), text: 'Change the syringe: ' + (i + 2) + ' of ' + e.ways[0].syringes.length }));
    at.sort((a, b) => a.c.substrate - b.c.substrate || a.c.layer - b.c.layer || a.late - b.late);      // rmrPlan has the refills in their order
    return (at.length ? '<ul class="pn-when">' + at.slice(0, most).map(a => '<li><b>' + esc(a.where) + '</b><span>' + esc(a.text) + '</span></li>').join('') + (at.length > most ? '<li>and ' + (at.length - most) + ' more</li>' : '') + '</ul>' : open.length ? '' : '<p class="pn-dim">Nothing. One cartridge stack and one syringe are enough.</p>') +
      (open.length ? '<p class="pn-dim">' + open.map(esc).join(' ') + ' See the notes.</p>' : '');
  }
  function notes(v, r, c) {
    const all = r.notSet.map(x => x + ': not set in the preset.').concat(r.notices);
    if (!all.length) return '';
    return '<div class="pn-panel"><button type="button" class="pn-btn quiet wide" aria-expanded="' + !!v.ui.notes + '" data-pn="p-notes" data-arg="">Notes (' + all.length + ') <span aria-hidden="true">' + (v.ui.notes ? '&#9652;' : '&#9662;') + '</span></button>' +
      (v.ui.notes ? '<ul class="pn-list">' + all.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' + (r.notSet.length ? fillIn(v, c, ' wide') : '') : '') + '</div>';
  }

  // The substrate from above, the rear at the top. A spot is a numbered point: the page does not know how large a device is.
  function drawing(spots, filled, now) {
    const half = rmrPlan.SUBSTRATE_MAX_MM / 2, edge = Math.ceil(half + 14);
    return '<svg class="pn-draw" viewBox="' + [-edge, -edge, 2 * edge, 2 * edge].join(' ') + '" role="img" aria-label="' + many(spots.length, 'stamp spot') + ' on the substrate, seen from above"><circle r="' + half + '" class="edge"/><path d="M-5 0H5M0 -5V5" class="edge"/>' +
      spots.map((q, i) => (!q || typeof q.x !== 'number' || typeof q.y !== 'number' ? '' : '<g class="' + (i < filled ? 'on' : 'free') + (i === now ? ' now' : '') + '"><circle cx="' + q.x + '" cy="' + -q.y + '" r="11"/><text x="' + q.x + '" y="' + (5 - q.y) + '">' + (i + 1) + '</text></g>')).join('') + '</svg>';
  }
  function onSubstrate(p, r) {
    const s = r.stamps, order = r.electrodes.slice(0, 6).map(e => e.polarity || '?').join(', ');
    const layers = r.layers ? '<br>' + many(r.layers, 'dielectric layer') + (r.electrodeLayers === null ? '' : ' and ' + many(r.electrodeLayers, 'electrode layer')) + (order ? '<br>Electrodes: ' + order + (r.electrodes.length > 6 ? ' ...' : '') : '') : '';
    if (!s) return '<p class="pn-dim">The preset does not say where to stamp, or how many devices one mask makes.</p>' + (layers ? '<p>' + layers.slice(4) + '</p>' : '');
    return '<div class="pn-sub">' + drawing(p.spots, s.stampsPerLayer[s.stampsPerLayer.length - 1]) + '<p><b>' + many(s.substrates, 'substrate') + ', ' + many(s.devicesMade, 'device') + '</b><br>' + many(s.stampsPerLayerTotal, 'stamp') + ' per electrode layer' + (s.substrates > 1 ? ' over all of them' : '') + layers +
      (s.extraDevices ? '<br><b>' + many(s.extraDevices, 'device') + ' more than asked for</b>' : '') + (s.emptySpots ? '<br>' + many(s.emptySpots, 'spot') + (s.emptySpots === 1 ? ' stays' : ' stay') + ' empty (dashed' + (s.substrates > 1 ? ', on the last substrate' : '') + ')' : '') + '</p></div>';
  }

  // ---------------------------------------------------------------- the Plan tab: the editor of a preset
  // The numbers of a preset: [field, name, small step, large step, smallest value]. Below the smallest one it is "not set".
  const Numbers = {
    targetLayers: ['Dielectric layers', 1, 10, 1], electrodeLayers: ['Electrode layers', 1, 10, 1], devicesPerMask: ['Devices per mask', 1, 10, 1], thicknessUm: ['Layer thickness, &micro;m', 1, 10, 1],
    'filter.spares': ['Spare filters', 1, 10, 0], 'filter.volumeMl': ['CNT per filter, mL', 0.5, 5, 0.5], 'purge.primeMl': ['Prime per syringe, mL', 0.1, 1, 0], 'margin.elastomerPct': ['Extra elastomer, %', 1, 10, 0],
  };
  const Texts = { name: ['Name', 80], description: ['Description', 200], material: ['Material', 80], 'filter.cntBlend': ['CNT blend', 80], 'filter.concentration': ['CNT concentration', 80] };
  const isGroup = v => !!v && typeof v === 'object' && !Array.isArray(v);
  function getAt(p, path) { const k = path.split('.'); return k.length === 1 ? p[path] : isGroup(p[k[0]]) ? p[k[0]][k[1]] : null; }
  function setAt(p, path, value) { const k = path.split('.'); if (k.length === 1) p[path] = value; else { if (!isGroup(p[k[0]])) p[k[0]] = {}; p[k[0]][k[1]] = value; } }
  const numberAt = (p, path) => { const v = getAt(p, path); return !isSet(v) || ((path === 'targetLayers' || path === 'thicknessUm') && +v === 0) ? null : +v; };

  // The draft as it is saved: texts without spaces around them, and nothing that only looks like a change.
  function tidy(e) {
    const p = copyOf(e.draft), was = e.base || {};
    Object.keys(Texts).forEach(k => { const v = getAt(p, k); if (typeof v === 'string') setAt(p, k, v.trim() || (k.includes('.') ? null : '')); });
    ['filter', 'purge', 'margin'].forEach(g => {
      if (!isGroup(p[g])) return;
      Object.keys(p[g]).forEach(k => { if (p[g][k] === null && !(isGroup(was[g]) && k in was[g])) delete p[g][k]; });
      if (!Object.keys(p[g]).length && !isGroup(was[g])) p[g] = null;
    });
    const empty = (o, k) => (k === 'thicknessUm' ? numberAt(o, k) === null : !isSet(o[k]));
    ['description', 'material', 'thicknessUm'].forEach(k => { if (!empty(p, k) || !empty(was, k)) return; if (k in was) p[k] = was[k]; else delete p[k]; });
    ['maskOrder', 'spots'].forEach(k => { if (Array.isArray(p[k]) && !p[k].length && !Array.isArray(was[k])) p[k] = null; });
    return p;
  }
  const nextOf = e => (e.base ? rmrPlan.revise(e.base, tidy(e)) : tidy(e));
  const isChanged = e => (e.base ? nextOf(e).revision !== e.base.revision : JSON.stringify(tidy(e)) !== e.blank);
  const editedName = e => String((e.base || e.draft).name || '').trim();
  const isSaved = (e, preset) => rmrPlan.revise(preset, Object.assign(tidy(e), { revision: preset.revision, name: preset.name })).revision === preset.revision;

  // The very preset that this page sent: the same name, the same revision, the same content.
  const isSent = (sent, preset) => !!sent && !!preset && String(sent.name) === String(preset.name) && sent.revision === preset.revision && rmrPlan.revise(preset, sent).revision === preset.revision;

  // What the bar above the editor says. { next, bad (texts), changed, newer (the preset on the Pi that somebody else saved) }
  function draftState(v) {
    const e = v.ui.editing, next = nextOf(e), bad = rmrPlan.check(next), there = onPi(v.state, editedName(e)), now = there && isSent(v.sent, there.Preset) ? null : there;      // the Pi shows a save before it answers it
    if (!e.base && now) bad.push('The Pi has a preset with this name already. Choose another name.');
    return { next, bad, changed: isChanged(e), newer: e.base && now && now.Revision > e.base.revision ? now : null };
  }
  function saveBar(v) {
    const e = v.ui.editing, d = draftState(v), can = d.changed && !d.bad.length && !d.newer && !!v.state && !v.waiting;
    let h = '<div class="pn-bar"><span class="grow pn-title">' + (e.base ? esc(e.base.name) + ', revision ' + esc(e.base.revision) : 'New preset') + '</span>' + button(d.changed ? 'Leave without saving' : 'Back to the plan', 'p-leave', '', 'quiet', v.waiting) +
      button(!d.changed ? 'Nothing changed' : 'Save as revision ' + d.next.revision, 'p-save', '', 'go', !can) + '</div>';
    if (v.waiting) h += '<p class="pn-dim pn-gap" role="status"><b>Waiting for the Pi</b></p>';
    if (!v.state) h += say('no', 'Not connected to the Pi.', 'Your changes stay on this page. They can be saved when the Pi is back.');
    if (d.newer) h += say('no', 'Somebody else saved revision ' + d.newer.Revision + ' of this preset.', 'Your changes began with revision ' + e.base.revision + '. Nothing is lost: every revision stays on the Pi.', '<div class="pn-bar">' + button('Open revision ' + d.newer.Revision, 'p-newest', '', '', v.waiting) + button('Keep mine as the next one', 'p-mine', '', 'quiet', v.waiting) + '</div>');
    else if (d.changed && d.bad.length === 1) h += say('no', 'This cannot be saved yet.', d.bad[0]);      // as high as the note below, so that nothing jumps
    else if (d.changed && d.bad.length) h += '<div class="pn-say no"><b>This cannot be saved yet.</b><ul class="pn-list">' + d.bad.map(b => '<li>' + esc(b) + '</li>').join('') + '</ul></div>';
    else h += say(d.changed ? 'ok' : '', e.base ? 'Saving makes a new revision.' : 'Saving makes revision 1.', 'Run Logs keep the revision that they were set up with.');
    return h;
  }

  function presetPage(v) {
    const p = v.ui.editing.draft, off = v.waiting, seq = isGroup(p.sequencer) ? p.sequencer : null, order = list(p.maskOrder), places = list(p.spots);
    const number = k => {
      const [label, small, large, least] = Numbers[k], n = numberAt(p, k), step = by => button((by > 0 ? '+' : '&minus;') + Math.abs(by), 'p-num', k + ' ' + by, 'quiet', off || (by < 0 && n === null));
      return '<div class="pn-line"><span id="pn-' + k + '">' + label + (k === 'electrodeLayers' && n === null ? '<small>not set: one less than the dielectric layers</small>' : '') + '</span><span class="pn-step" role="group" aria-labelledby="pn-' + k + '">' + step(-large) + step(-small) + '<output>' + (n === null ? '-' : esc(isNaN(n) ? getAt(p, k) : n)) + '</output>' + step(small) + step(large) + '</span></div>';
    };
    const text = k => '<div class="pn-line' + (k === 'description' ? ' tall' : '') + '"><label for="pn-' + k + '">' + Texts[k][0] + '</label><input type="text" class="pn-text" id="pn-' + k + '" data-live="p-' + k + '" maxlength="' + Texts[k][1] + '" autocomplete="off" spellcheck="false" value="' + esc(getAt(p, k)) + '"' + (off ? ' disabled' : '') + '></div>';
    const layersOf = i => 'electrode layers ' + [i + 1, i + 1 + order.length, i + 1 + 2 * order.length].join(', ') + ' ...';
    const masks = order.map((m, i) => {
      const e = rmrPlan.electrode({ maskOrder: [m] }, 1, v.library), known = e && rmrPlan.electrode({ maskOrder: [{ design: m && m.design, revision: m && m.revision }] }, 1, v.library).polarity;
      return '<div class="pn-row still wrap">' + (e && e.polarity ? sign({ Polarity: e.polarity }) : '<i class="pn-mark">?</i>') + '<span class="pn-main">' + esc(m ? titleOf(m) : '?') + '<small>' + layersOf(i) + '</small></span>' + (known ? (m.polarity && m.polarity !== known ? '<span class="pn-mark">The preset says ' + esc(m.polarity) + '</span>' + button('Use ' + known, 'p-pol-' + i, known, '', off) : '') : seg('P or N of ' + (m ? titleOf(m) : ''), 'p-pol-' + i, [['P', 'P'], ['N', 'N']], m && m.polarity, off)) + button('Change', 'p-mask', i, 'quiet', off) + button('Remove', 'p-mask-del', i, 'quiet', off) + '</div>';
    }).join('');
    const spotRows = places.map((q, i) => '<div class="pn-row still"><span class="pn-main">' + (i + 1) + ': x ' + esc(q && q.x) + ', y ' + esc(q && q.y) + '<small>' + (q && isSet(q.pressX) ? 'pressed at ' + esc(q.pressX) + ', ' + esc(q.pressY) + ' with the chuck turned by ' + esc(q.chuckTurn) + ' degrees' : 'pressed there, chuck not turned') + '</small></span>' + button('Change', 'p-spot', i, 'quiet', off) + button('Remove', 'p-spot-del', i, 'quiet', off) + '</div>').join('');
    const each = getAt(p, 'purge.each');
    return '<div data-part="save">' + saveBar(v) + '</div><div class="pn-two even"><div>' +
      panel('Device', (v.ui.editing.base ? '' : text('name')) + text('description') + text('material') + ['thicknessUm', 'targetLayers', 'electrodeLayers', 'devicesPerMask'].map(number).join('')) +
      panel('Masks, in the order of the electrode layers', '<div class="pn-rows">' + masks + button('Add a mask', 'p-mask', order.length, 'quiet wide', off) + '</div>' + (order.length ? '' : '<div class="pn-line"><span>First electrode, when no mask is named</span>' + seg('First electrode', 'p-first', [['P', 'P'], ['N', 'N']], p.firstElectrode, off) + '</div>')) +
      panel('Stamp spots, mm from the center', '<p class="pn-dim pn-gap">This page does not check the space between devices. Use a calculated layout.</p>' + (places.length ? '<div class="pn-mid">' + drawing(places, places.length) + '</div>' : '') + '<div class="pn-rows">' + spotRows + button('Add a spot', 'p-spot', places.length, 'quiet wide', off) + '</div>') + '</div><div>' +
      panel('Filters', text('filter.cntBlend') + text('filter.concentration') + number('filter.volumeMl') + number('filter.spares')) +
      panel('Elastomer', '<div class="pn-line"><span>Purge</span>' + seg('Purge', 'p-purge', [['start', 'Once per syringe'], ['layer', 'Before every dose']], each, off) + '</div>' + number('purge.primeMl') + number('margin.elastomerPct')) +
      panel('Settings of the sequencer', '<p class="pn-gap">' + (seq ? 'Dose ' + (isSet(seq.syrVol) ? esc(seq.syrVol) + ' mL' : 'not set') + ', spin ' + (isSet(seq.seqSpinRPM) ? esc(seq.seqSpinRPM) + ' RPM' : 'not set') + (isSet(seq.seqSpinDur) ? ' for ' + esc(seq.seqSpinDur) + ' s' : '') + ', cure ' + (isSet(seq.uvTime) ? esc(seq.uvTime) + ' s' : 'not set') + ', purge ' + (isSet(seq.syrPurgeVol) ? esc(seq.syrPurgeVol) + ' mL' : 'not set') + '.' : 'This preset has none yet.') + '</p>' +
        button('Take the settings of the Recipe tab', 'p-capture', '', 'quiet wide', off)) +
      (v.ui.editing.base ? panel('The list of presets', '<p class="pn-dim pn-gap">A preset is never deleted. You can take it off the list and show it again.</p>' + button('Take it off the list', 'p-hide', '', 'quiet wide', off || !v.state)) : '') + '</div></div>';
  }

  // ---------------------------------------------------------------- the Plan tab: dialogs
  // Kinds: sure (head, lines, yes, message or go), hand (lines, sign), devices, design (at), spot (at, now, touched)
  const shownAgain = name => ({ kind: 'sure', head: 'Show ' + name + ' again?', lines: ['It is saved, but it is off the list and stays so until you show it again.'], no: 'Leave it off the list', yes: 'Yes, show it', message: { _rmr: 'presets', op: 'show', name } });
  function planDialog(v) {
    const u = v.ui, d = u.dialog, off = v.waiting;
    if (u.notice) return dialogBox(u.notice.head, lines([u.notice.text]), button('OK', 'p-notice-ok', ''), 'notice');
    if (!d) return '';
    const cancel = text => button(text, 'p-close', '', 'quiet', off), wait = off ? '<p class="pn-dim" role="status">Waiting for the Pi</p>' : '';
    if (d.kind === 'ask' || d.kind === 'sure') return dialogBox(d.head, lines(d.lines) + wait, cancel(d.no || 'No, change nothing') + button(esc(d.yes), 'p-yes', '', '', off || (!!d.message && !v.state)), d.kind);
    if (d.kind === 'hand') return dialogBox(d.head, lines(d.lines) + (d.missing.length ? '<p><b>The plan still misses:</b></p><ul class="pn-list">' + d.missing.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' : ''), cancel('No, change nothing') + button('Yes, set it up', 'p-hand-yes', ''), 'hand');
    if (d.kind === 'devices') return devicesBox(v, off, cancel('Cancel'), wait);
    if (d.kind === 'design') {
      const all = list(v.library && v.library.Designs).slice().sort((a, b) => (a.Design < b.Design ? -1 : a.Design > b.Design ? 1 : b.Revision - a.Revision));
      return dialogBox('Which mask comes at place ' + (d.at + 1) + '?', all.length ? '<div class="pn-rows">' + all.map(k => '<button type="button" class="pn-row" data-pn="p-design" data-arg="' + esc(k.Revision + ' ' + k.Design) + '">' + sign(k) + '<span class="pn-main">' + esc(short(k)) + '</span></button>').join('') + '</div>' : '<p>' + (v.library ? 'The mask library has no designs yet.' : 'The mask library of the Pi is not here, so there is no list of designs to choose from.') + '</p>', cancel('Cancel'), 'design');
    }
    if (d.kind === 'spot') {
      const q = d.now, by = (field, label, unit) => '<div class="pn-line"><span id="pn-' + field + '">' + label + '</span><span class="pn-step" role="group" aria-labelledby="pn-' + field + '">' + [-10, -1].map(n => button('&minus;' + -n, 'p-spot-by', field + ' ' + n, 'quiet')).join('') + '<output>' + q[field] + '<small> ' + unit + '</small></output>' + [1, 10].map(n => button('+' + n, 'p-spot-by', field + ' ' + n, 'quiet')).join('') + '</span></div>';
      const all = spotsWith(v.ui.editing.draft, d), bad = rmrPlan.check(Object.assign({}, v.ui.editing.draft, { spots: all })).filter(x => /^Stamp spot/.test(x));
      return dialogBox('Stamp spot ' + (d.at + 1), '<div class="pn-sub">' + drawing(all, all.length, d.at) + '<p><b>x ' + q.x + ', y ' + q.y + '</b><br>on the substrate, in mm from its center' + (bad.length ? '<br><i class="pn-mark">&#9888;</i> ' + bad.map(esc).join(' ') : '') + '</p></div>' +
        by('pressX', 'Press place, to the right', 'mm') + by('pressY', 'Press place, to the rear', 'mm') + by('chuckTurn', 'Chuck turn, counter-clockwise from above', '&deg;') + '<p class="pn-dim pn-gap">The head presses at the press place. The chuck turns the substrate under it.</p>', cancel('Cancel') + button('Take this spot', 'p-spot-ok', ''), 'spot');
    }
    return '';
  }
  // The spots of the draft with the one in the dialog in its place.
  const spotsWith = (p, d) => { const all = list(p.spots).slice(); if (d.touched || d.at >= all.length) all[d.at] = d.now; return all; };

  function devicesBox(v, off, cancel, wait) {
    const u = v.ui, all = list(v.state && v.state.Presets).slice().sort((a, b) => (a.Name.toLowerCase() < b.Name.toLowerCase() ? -1 : 1)), mine = Object.keys(v.browser).sort();
    const row = (from, name, text, act) => '<div class="pn-pair"><button type="button" class="pn-row" data-pn="p-take-' + from + '" data-arg="' + esc(name) + '" aria-pressed="' + (u.from === from && (from === 'pi' ? same(u.name, name) : u.name === name)) + '"' + (off ? ' disabled' : '') + '><span class="pn-main">' + esc(name) + '<small>' + esc(text) + '</small></span></button>' + (act || '') + '</div>';
    const told = r => 'revision ' + r.Revision + (r.Saved ? ', ' + when(r.Saved) : '') + (r.Preset && r.Preset.description ? ', ' + r.Preset.description : '');
    const shown = all.filter(r => !r.Hidden), away = all.filter(r => r.Hidden);
    const group = (head, rows, none) => '<div class="pn-h pn-gap"><span>' + head + '</span></div>' + (rows.length ? '<div class="pn-rows">' + rows.join('') + '</div>' : '<p class="pn-dim">' + none + '</p>');
    return dialogBox('Which device?', (v.state ? group('On the Pi', shown.map(r => row('pi', r.Name, told(r))), 'The Pi has no presets on its list yet.') : '<p>The presets of the Pi are not here.</p>') +
      group('In this browser', mine.map(name => row('browser', name, 'on this screen only', !v.state ? '' : onPi(v.state, name) ? '<span class="pn-dim">The Pi has this name</span>' : button('Send to the Pi', 'p-send', name, 'quiet', off))), 'This browser has no presets.') +
      (away.length ? group('Off the list', away.map(r => row('pi', r.Name, told(r), button('Show it again', 'p-show', r.Name, 'quiet', off))), '') : '') + wait, cancel + button('New preset', 'p-new', '', '', off || !v.state), 'devices');
  }

  // ---------------------------------------------------------------- messages
  const uiOf = name => (name === 'plan' ? pu : ui);
  // One of the Pi's two lists, with its own state and its own waiting: an answer about one never ends a wait for the other.
  // tab: { name, ui, look, changed, refused, done(p, m), question(m), overtaken() }
  function service(kind, tab) {
    const S = {
      state: null,       // the newest state
      pending: null,     // the change that waits for its answer: { message, dialog, timer, said }
      asking: null,      // the same for a get: { req, timer }
      late: null,        // a change that got no answer in time: { ..., wanted, at, seen (the first state after it), over }
      noList: false,     // the Pi did not answer a get
      ask, change, send, notice, message, linkChanged,
      offered: () => !!host && host.link() === 'on' && host.caps().includes(kind),
    };
    const u = tab.ui, asks = d => !!d && (d.kind === 'ask' || d.kind === 'sure'), isOpen = () => !!open && uiOf(open) === u;

    function ask() {               // get the state
      if (!host || !host.caps().includes(kind)) return;
      if (S.asking) clearTimeout(S.asking.timer);
      S.noList = false;
      S.asking = { req: 'get-' + ++counter };
      S.asking.timer = setTimeout(guarded(() => { S.asking = null; S.noList = true; draw(); }), WaitMs);
      if (!host.send({ _rmr: kind, op: 'get', req: S.asking.req })) { clearTimeout(S.asking.timer); S.asking = null; S.noList = true; }
    }

    // Send one change. It names the state that the operator saw, so the Pi refuses it when its list has changed since then.
    function change(op, fields, said) { if (S.state) send(Object.assign({ _rmr: kind, op, change: S.state.Change }, fields), said); }
    const wanted = m => JSON.stringify(Object.keys(m).filter(k => !['req', 'change', 'change_id', 'confirm'].includes(k)).sort().map(k => [k, m[k]]));
    function send(message, said) {
      const late = S.late;
      if (S.pending || !host) return;
      const m = Object.assign({}, message);
      if (!m.change_id) m.change_id = late && !late.over && late.wanted === wanted(m) && Date.now() - late.at < RepeatMs ? late.message.change_id : newId();
      m.req = 'change-' + ++counter;
      if (typeof document !== 'undefined' && document.activeElement && document.activeElement.blur && inPanels(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur();
      if (!host.send(m)) { notice('Nothing was sent', 'The page is not connected to the Pi.'); return; }
      S.pending = { message: m, dialog: u.dialog, said: said || '' };
      S.pending.timer = setTimeout(guarded(() => unanswered()), WaitMs);
      draw();
    }
    function unanswered() {
      clearTimeout(S.pending.timer);
      S.late = Object.assign(S.pending, { wanted: wanted(S.pending.message), at: Date.now() });
      S.pending = null;
      if (asks(u.dialog)) u.dialog = null;     // its question may be answered by now
      notice('No answer from the Pi', 'No answer from the Pi. ' + tab.look);
      ask();
    }
    function notice(head, text) {
      u.notice = { head, text };
      if (host) { host.log(tab.name + ': ' + text); if (!isOpen()) host.toast(text, 'warn'); }
      draw();
    }

    function answered(p, m) {
      if (p.timer) clearTimeout(p.timer);
      if (p === S.late && u.notice && u.notice.head === 'No answer from the Pi') u.notice = null;
      S.pending = null; S.late = null;
      if (!isOpen() && !m.ok && (typeof m.confirm === 'string' || Array.isArray(m.choose))) { const text = 'Not recorded yet: the Pi has a question. Open the ' + tab.name + ' tab.'; host.log(tab.name + ': ' + text); host.toast(text, 'warn'); }
      if (p.at && !m.ok && u.dialog && u.dialog !== p.dialog) { draw(); return; }      // too late, and nothing changed: the operator is at something else
      if (m.ok) {
        if (u.dialog === p.dialog) u.dialog = null;
        host.toast(m.already ? 'It was recorded before. Nothing changed.' : p.said || 'Recorded.', m.already ? 'info' : 'success');
        tab.done(p, m);
        if (!S.state || m.change !== S.state.Change) ask();
      } else if (typeof m.confirm === 'string') {
        u.dialog = Object.assign({ kind: 'ask', message: p.message, said: p.said, lines: [m.confirm] }, tab.question(p.message));
      } else if (Array.isArray(m.choose)) {
        u.dialog = { kind: 'choose', message: p.message, said: p.said, list: m.choose };
      } else {
        if (asks(u.dialog)) u.dialog = null;   // it asked about a state that is gone
        if (m.stale && !m.state) ask();
        notice(m.stale ? tab.changed : tab.refused, m.error || 'The Pi gave an answer that this page does not know. ' + tab.look);
      }
      draw();
    }

    function message(m) {
      const late = S.late, p = S.pending && m.req === S.pending.message.req ? S.pending : !S.pending && late && m.req === late.message.req ? late : null;
      if (m.state && typeof m.state === 'object') {      // draw every state, also one with the same number
        S.state = m.state; S.noList = false;
        // Once the list has changed after the operator could look, the same tap is a new change. With the old change_id
        // the Pi would answer "already" and record nothing.
        if (late && late.seen === undefined) late.seen = S.state.Change; else if (late && S.state.Change !== late.seen) late.over = true;
        if (!p && !S.pending) tab.overtaken();
      }
      if (S.asking && m.req === S.asking.req) {
        clearTimeout(S.asking.timer); S.asking = null;
        if (!m.state) { S.noList = true; notice('No list from the Pi', m.error || 'The Pi sent no list.'); return; }
      }
      if (p) answered(p, m); else draw();
    }

    // The link came or went. What was sent on the old one gets no answer any more.
    function linkChanged() {
      if (S.asking) { clearTimeout(S.asking.timer); S.asking = null; }
      S.state = null; S.noList = false;
      if (!S.pending) return;
      clearTimeout(S.pending.timer);
      S.late = Object.assign(S.pending, { wanted: wanted(S.pending.message), at: Date.now() });
      S.pending = null;
      notice('No answer from the Pi', 'The connection to the Pi was lost before it answered. ' + tab.look);
    }
    return S;
  }

  const lib = service('library', {
    name: 'Masks', ui, look: 'Look at the list before you try again.', changed: 'The library has changed', refused: 'Not recorded', question,
    done(p, m) {
      if (p.message.op !== 'add' && p.message.op !== 'new_mask') return;
      ui.placing = null; look = true;
      if (p.message.slot) { ui.slot = p.message.slot; ui.id = null; ui.view = 'slots'; } else { ui.slot = null; ui.id = m.id || p.message.id || null; }
    },
    // The form for a new record works on what the library had when it began. Look again after each state.
    overtaken() {
      const d = ui.dialog;
      if (!d || d.kind !== 'new') return;
      if (maskById(lib.state, d.id)) { ui.dialog = null; lib.notice('The library has this mask now', 'The library has a record for ' + d.id + ' now. Look at it before you go on.'); return; }
      if (d.fresh && (d.step === 'frame' || d.step === 'last') && revisionsOf(lib.state, d.name).some(k => k.Revision === d.revision)) Object.assign(d, { step: 'revision', frame: null, note: 'Revision ' + d.revision + ' of ' + d.name + ' was made by somebody else in the meantime. Choose again.' });
    },
  });
  function question(m) {
    const mask = lib.state && m.id ? maskById(lib.state, m.id) : null, name = mask ? short(mask) : 'the mask';
    if (m.op === 'add') return { head: 'Put ' + name + ' into ' + m.slot + '?', yes: 'Yes, it is in ' + m.slot };
    if (m.op === 'new_mask') return { head: 'Put the new mask into ' + m.slot + '?', yes: 'Yes, it is in ' + m.slot };
    if (m.op === 'remove') return m.id ? { head: 'Is ' + name + ' out?', yes: 'Yes, it is out' } : lostIn(lib.state || {}).some(c => c.Slot === m.slot) ? { head: 'Did you take the mask of slot ' + m.slot + ' out?', yes: 'Yes, it is out' } : { head: 'Is slot ' + m.slot + ' empty?', yes: 'Yes, it is empty' };
    if (m.op === 'put_back') return { head: m.slot ? 'Is the mask back in slot ' + m.slot + '?' : 'Is the mask back in its slot?', yes: 'Yes, it is back' };
    return { head: 'Is that right?', yes: 'Yes, go on' };
  }

  const pre = service('presets', {
    name: 'Plan', ui: pu, look: 'Look at the presets before you try again.', changed: 'The presets have changed', refused: 'Not saved', question: () => ({ head: 'Is that right?', yes: 'Yes, go on' }),
    done(p, m) {
      const op = p.message.op, name = op === 'save' ? p.message.preset.name : p.message.name;
      if (op === 'save') {
        const e = pu.editing, here = !p.at || (!!e && same(editedName(e), name));      // a late answer must not take the operator away from another device
        if (e && same(editedName(e), name)) { if (isSaved(e, p.message.preset)) pu.editing = pu.dialog = null; else e.base = rmrPlan.load(p.message.preset); }      // changed again since then: that is the next revision
        if (here) { pu.from = 'pi'; pu.name = name; }
        if (here && m.hidden) pu.dialog = shownAgain(name);
      } else if (op === 'show' && !p.at) { pu.from = 'pi'; pu.name = name; }
      else if (op === 'hide') { if (pu.editing && same(editedName(pu.editing), name)) pu.editing = pu.dialog = null; if (pu.from === 'pi' && same(pu.name, name)) pu.name = ''; }
    },
    // A save whose answer got lost can still have landed: then the Pi has exactly what is in the editor.
    overtaken() {
      const e = pu.editing, m = pre.late && pre.late.message, now = e && m && m.op === 'save' && same(m.preset.name, editedName(e)) ? onPi(pre.state, m.preset.name) : null;
      if (!now || !isSent(m.preset, now.Preset)) return;
      pre.late = pu.notice = null;
      if (!isSaved(e, now.Preset)) { e.base = rmrPlan.load(now.Preset); host.toast('Revision ' + now.Revision + ' is saved. What you changed after it is not saved yet.', 'info'); return; }
      pu.editing = pu.dialog = null; pu.from = 'pi'; pu.name = now.Name;
      host.toast('The Pi has it: revision ' + now.Revision + ' is saved.', 'success');
      if (now.Hidden) pu.dialog = shownAgain(now.Name);
    },
  });

  const view = () => {
    const link = host ? host.link() : 'usb', on = link === 'on';
    return { link, offered: lib.offered(), why: on ? host.why('library') : '', state: lib.state, ui, waiting: !!lib.pending, noList: lib.noList, closed };
  };
  const planView = () => {
    const link = host ? host.link() : 'usb', on = link === 'on';
    return { link, offered: pre.offered(), why: on ? host.why('presets') : '', state: pre.state, ui: pu, waiting: !!pre.pending, noList: pre.noList,
             sent: pre.pending && pre.pending.message.op === 'save' ? pre.pending.message.preset : null, library: lib.state, hasLibrary: lib.offered(), browser: (host && host.browserPresets && host.browserPresets()) || {} };
  };

  function message(m) {
    if (m && m._rmr === 'presets') { pre.message(m); return; }
    lib.message(m);
    // The library can tell about the masks again: what somebody checked by hand before does not count any more.
    if (!pu.conf || !pu.conf.masks || !lib.state || !canPlan()) return;
    let w = null; try { w = planOf(planView()); } catch (e) {}
    if (!w || !w.bare.reasons.some(x => x.code === 'masksNotChecked')) { pu.conf = Object.assign({}, pu.conf, { masks: undefined }); draw(); }
  }
  // The bridge said hello, or told of its serial port. fresh: a new greeting, which says what this bridge offers.
  function greeted(fresh) { if (fresh) { pre.ask(); lib.ask(); } draw(); }
  function linkChanged() { lib.linkChanged(); pre.linkChanged(); draw(); }

  // ---------------------------------------------------------------- taps
  const Sure = {
    void: ['Did the print fail?', 'The mask is recorded as failed. This cannot be undone, and its ID is not used again.', 'Yes, it failed'],
    retired: ['Retire this mask?', 'Retire it when it is broken or worn. The machine will never use it again. This cannot be undone.', 'Yes, retire it'],
  };
  function sure(op, id) {          // the Pi does not ask before these two, and they are final
    const m = lib.state && maskById(lib.state, id);
    if (m) ui.dialog = { kind: 'sure', head: Sure[op][0], lines: [title(m) + '.', Sure[op][1]], yes: Sure[op][2], message: { _rmr: 'library', op, id, change: lib.state.Change } };
  }
  const put = (id, slot) => lib.change('add', { id, slot }, 'Recorded in slot ' + slot + '.');
  const lost = (slot, op, said) => { const c = lib.state && lostIn(lib.state).find(k => k.Slot === slot); if (c) lib.change(op, op === 'remove' && c.Id ? { id: c.Id } : rowOf(lib.state, slot) ? { slot } : c.Id ? { id: c.Id } : {}, said); };      // a slot that the settings lost cannot be named
  const Acts = {
    'ask-again'() { lib.ask(); },
    view(a) { ui.view = a; }, filter(a) { ui.filter = a; },
    slot(a) { if (ui.placing) { put(ui.placing, a); return; } if (ui.slot === a) ui.slot = null; else { ui.slot = a; look = true; } ui.id = null; },
    'show-slot'(a) { ui.slot = a; ui.id = null; look = true; },
    mask(a) { const m = lib.state && maskById(lib.state, a), r = m && m.Place === 'library' && rowOf(lib.state, m.Slot); ui.slot = r ? m.Slot : null; ui.id = r ? null : a; look = true; },
    deselect() { ui.slot = ui.id = null; look = true; },
    out(a) { lib.change('remove', { id: a }, 'Recorded as taken out.'); },
    empty(a) { lib.change('remove', { slot: a }, 'Slot ' + a + ' is recorded as empty.'); },
    'back-in'(a) { lost(a, 'put_back', 'Recorded in slot ' + a + '.'); }, 'lost-out'(a) { lost(a, 'remove', 'Recorded.'); },
    printed(a) { lib.change('printed', { id: a }); }, cleaned(a) { lib.change('cleaned', { id: a }); },
    'sure-void'(a) { sure('void', a); }, 'sure-retired'(a) { sure('retired', a); },
    place(a) { ui.placing = a; ui.view = 'slots'; ui.slot = ui.id = null; }, 'place-cancel'() { ui.placing = null; },
    pick(a) { ui.filter = ''; ui.dialog = { kind: 'pick', slot: a }; }, put(a) { put(a, ui.dialog.slot); },
    'type-id'(a) { ui.dialog = { kind: 'id', typed: '', slot: a || null }; },
    key(a) { const d = ui.dialog; d.typed = a === 'C' ? '' : a === 'B' ? d.typed.slice(0, -1) : (d.typed + a).slice(0, 12); },
    'id-ok'() { const d = ui.dialog, id = asId(d.typed); if (d.slot) put(id, d.slot); else { ui.dialog = null; Acts.mask(id); } },
    'new-start'() { const d = ui.dialog; ui.dialog = { kind: 'new', id: asId(d.typed), slot: d.slot, step: 'design', name: '', revision: 0, frame: null }; },
    'new-design'(a) { Object.assign(ui.dialog, { name: a, own: false, step: 'revision' }); }, 'new-other'() { Object.assign(ui.dialog, { name: '', own: true, step: 'name' }); },
    'new-named'() {
      const d = ui.dialog, known = revisionsOf(lib.state, d.name)[0];
      if (!polarityOf(lib.state, d.name)) return;
      if (known) Object.assign(d, { name: known.Design, step: 'revision' }); else Object.assign(d, { revision: 1, fresh: true, step: 'frame' });      // the name as the library writes it
    },
    'new-revision'(a) { const d = ui.dialog; Object.assign(d, { revision: +a, fresh: !revisionsOf(lib.state, d.name).some(k => k.Revision === +a), step: 'frame', note: '' }); },
    'new-frame'(a) { const f = list(lib.state && lib.state.Frames)[+a]; if (f) Object.assign(ui.dialog, { frame: f, step: 'last' }); },
    'new-noframe'() { ui.dialog = null; lib.notice('No record was made', 'This frame does not fit the machine.'); },
    'new-back'() { const d = ui.dialog, before = d.own ? 'name' : 'design'; d.step = d.step === 'last' ? 'frame' : d.step === 'frame' ? (revisionsOf(lib.state, d.name).length ? 'revision' : 'name') : d.step === 'revision' ? before : 'design'; if (d.step === 'frame') d.frame = null; },
    'new-make'() { const d = ui.dialog; lib.change('new_mask', Object.assign({ id: d.id, design: d.name, revision: d.revision, polarity: polarityOf(lib.state, d.name), frame_name: d.frame[0], frame_version: d.frame[1] }, d.slot ? { slot: d.slot } : {}), 'The record is made.'); },
    chosen(a) { const d = ui.dialog, m = Object.assign({}, d.message, { id: a }); delete m.change_id; lib.send(m, d.said); },
    yes() { const d = ui.dialog; lib.send(d.kind === 'ask' ? Object.assign({}, d.message, { confirm: true }) : d.message, d.said); },
    close() { ui.dialog = null; }, 'notice-ok'() { ui.notice = null; },
    'scan-close'() { keepClosed(lib.state && lib.state.Relearn ? scanKey(lib.state.Relearn) : ''); }, 'scan-show'() { keepClosed(''); ui.slot = ui.id = null; },
    none() {},
  };
  function keepClosed(key) { closed = key; try { localStorage.setItem(ClosedKey, key); } catch (e) {} }
  // While a change waits for its answer, only looking around is possible.
  const Free = ['view', 'filter', 'slot', 'show-slot', 'mask', 'deselect', 'place-cancel', 'scan-close', 'scan-show', 'notice-ok', 'ask-again', 'none'];
  // ---- the Plan tab
  const answer = (key, value) => { const w = planOf(planView()); if (w) pu.conf = Object.assign({}, w.conf, { key: w.key, [key]: value(w) }); };
  function openEditor(preset) { const base = rmrPlan.load(preset); pu.editing = { base, draft: copyOf(base) }; }
  const draft = () => (pu.editing ? pu.editing.draft : {});
  // The first mask decides. A preset that also says something else about its first electrode would only cause a notice.
  function firstByMask() { const p = draft(), e = list(p.maskOrder).length ? rmrPlan.electrode(p, 1, lib.state) : null; if (e && e.polarity) p.firstElectrode = e.polarity; }
  const handSign = w => JSON.stringify([w.key, w.r.devices, w.r.reasons.map(x => x.text), w.r.masks.map(m => [m.id, m.slot, m.polarity])]);
  function askByHand(changed) {
    const w = planOf(planView());
    if (!w || noHand(w)) return;
    if (host.busy()) { pre.notice('Not now', 'A run, a program or a hold of the Run Log is open in this page. End it first.'); return; }
    const p = w.c.preset, has = isGroup(p.sequencer) && Object.keys(p.sequencer).some(k => p.sequencer[k] !== null);
    pu.dialog = { kind: 'hand', head: 'Set up a run by hand?', sign: handSign(w), missing: missingByHand(w),
      lines: (changed ? ['The plan has changed since the question. Look at it again.'] : []).concat([many(w.r.devices, 'device') + ' of ' + p.name + ', revision ' + p.revision + '.',
        has ? 'The settings of the Recipe tab are replaced by those of the preset.' : 'The preset has no settings of the sequencer. The Recipe tab stays as it is: check it before you run.',
        'A new Run Log opens. The one that is open now is kept. The new one records nothing until you press Start logging there.', 'Nothing moves until you press a Run button yourself.']) };
  }
  const PlanActs = {
    'p-ask-again'() { pre.ask(); lib.ask(); },
    'p-choose'() { pu.dialog = { kind: 'devices' }; },
    'p-take-pi'(a) { take('pi', a); }, 'p-take-browser'(a) { take('browser', a); },
    'p-dev'(a) { pu.devices = Math.min(rmrPlan.MAX_DEVICES, Math.max(1, pu.devices + +a)); },
    'p-notes'() { pu.notes = !pu.notes; },
    'p-confirm'(a) { answer(a, w => (a === 'masks' ? true : a === 'filters' ? (w.r.filters ? w.r.filters.total : undefined) : w.r.prepareMl === null ? undefined : Math.ceil(w.r.prepareMl))); },
    'p-undo'(a) { answer(a, () => undefined); },
    'p-masks'(a) {
      const d = base(a);
      Object.assign(ui, { view: 'all', slot: null, id: null, filter: a && lib.state && list(lib.state.Masks).some(m => base(m.Design) === d) ? d : '' });
      host.openTab('masks');
    },
    'p-hand'() { askByHand(false); },
    'p-hand-yes'() {
      const v = planView(), w = planOf(v), d = pu.dialog;
      pu.dialog = null;
      if (!w || noHand(w)) { pre.notice('Nothing was set up', w ? noHand(w) : 'The preset is not here any more.'); return; }
      if (host.busy() || handSign(w) !== d.sign) { askByHand(true); return; }
      const id = host.setUp(handRun(v, w));
      if (!id) { pre.notice('Nothing was set up', 'The Run Log did not take it. Look at the Run Log before you try again.'); return; }
      pu.conf = null;      // these filters and this elastomer belong to that run
      host.toast('Run Log ' + id + ' is open and not logging yet. Check the settings here, then press Start logging in the Run Log.', 'success');
      host.openTab('recipe');
    },
    'p-send'(a) {
      const raw = planView().browser[a] || planView().browser[pu.name];
      if (!raw || onPi(pre.state, a)) return;
      const preset = rmrPlan.load(raw, a.trim());
      preset.name = String(preset.name).trim();
      pre.change('save', { preset }, 'Sent to the Pi: ' + preset.name + '.');
    },
    'p-show'(a) { pre.change('show', { name: a }, a + ' is on the list again.'); },
    'p-edit'() { const r = pu.from === 'pi' && onPi(pre.state, pu.name); if (r) openEditor(r.Preset); },
    'p-new'() { const p = rmrPlan.load({ name: '', description: '', firstElectrode: null }); pu.dialog = null; pu.editing = { base: null, draft: p }; pu.editing.blank = JSON.stringify(tidy(pu.editing)); },
    'p-num'(a) {
      const [k, by] = a.split(' '), least = Numbers[k][3], n = numberAt(draft(), k), to = Math.round(((n || 0) + +by) * 100) / 100;
      setAt(draft(), k, n === null || isNaN(n) ? Math.max(least, +by) : to >= least ? to : n > least ? least : null);
    },
    'p-purge'(a) { setAt(draft(), 'purge.each', getAt(draft(), 'purge.each') === a ? null : a); },
    'p-first'(a) { draft().firstElectrode = a; },
    'p-mask'(a) { pu.dialog = { kind: 'design', at: +a }; },
    'p-design'(a) {
      const at = a.indexOf(' '), name = a.slice(at + 1), k = list(lib.state && lib.state.Designs).find(x => x.Design === name && x.Revision === +a.slice(0, at)), p = draft(), d = pu.dialog;
      if (!k || !d) return;
      if (!Array.isArray(p.maskOrder)) p.maskOrder = [];
      p.maskOrder[Math.min(d.at, p.maskOrder.length)] = { design: k.Design, revision: k.Revision, polarity: k.Polarity };
      firstByMask(); pu.dialog = null;
    },
    'p-mask-del'(a) { const p = draft(), was = pu.editing.base; list(p.maskOrder).splice(+a, 1); if (list(p.maskOrder).length) firstByMask(); else if (was) p.firstElectrode = was.firstElectrode; },
    'p-spot'(a) {
      const all = list(draft().spots), q = all[+a], last = all[all.length - 1] || {}, at = s => (isSet(s.pressX) ? [s.pressX, s.pressY, s.chuckTurn] : [s.x || 0, s.y || 0, 0]);
      const from = at(q || last).map(n => (typeof n === 'number' && isFinite(n) ? n : 0));
      pu.dialog = { kind: 'spot', at: q ? +a : all.length, touched: false, now: rmrPlan.spot(from[0], from[1], ((from[2] % 360) + 360) % 360) };
    },
    'p-spot-by'(a) {
      const [k, by] = a.split(' '), d = pu.dialog, q = Object.assign({}, d.now);
      q[k] = Math.round((q[k] + +by) * 100) / 100;
      if (k === 'chuckTurn') q[k] = Math.round(((q[k] % 360) + 360) % 360 * 100) / 100 % 360;
      d.now = rmrPlan.spot(q.pressX, q.pressY, q.chuckTurn); d.touched = true;
    },
    'p-spot-ok'() { const p = draft(), d = pu.dialog; p.spots = spotsWith(p, d); pu.dialog = null; },      // a spot that nobody touched stays as it was written
    'p-spot-del'(a) { list(draft().spots).splice(+a, 1); },
    'p-capture'() {
      const now = host.recipe(), p = draft(), was = isGroup(p.sequencer) ? p.sequencer : {};
      if (!now) { pre.notice('Nothing was taken', 'The settings of the Recipe tab cannot be read.'); return; }
      p.sequencer = Object.assign({}, was);
      const shown = x => (isSet(x) ? String(x) : '');
      Object.keys(now).forEach(k => { if (!(k in was) || shown(was[k]) !== shown(now[k])) p.sequencer[k] = isSet(now[k]) ? now[k] : null; });      // the page gives texts: 5 and "5" are the same
      [['dispenseMl', 'syrVol'], ['rpm', 'seqSpinRPM'], ['holdS', 'seqSpinDur'], ['cureS', 'uvTime']].forEach(([k, from]) => { const n = parseFloat(now[from]); if (n > 0 && +p[k] !== n) p[k] = n; });
      host.toast('The preset has the settings of the Recipe tab now. It is not saved yet.', 'info');
    },
    'p-save'() { const v = planView(), d = pu.editing && draftState(v); if (d && d.changed && !d.bad.length && !d.newer) pre.change('save', { preset: d.next }, 'Saved as revision ' + d.next.revision + '. Every screen has it now.'); },
    'p-leave'() { if (!pu.editing || !isChanged(pu.editing)) pu.editing = null; else pu.dialog = { kind: 'sure', head: 'Leave without saving?', lines: ['Your changes are lost then.'], no: 'Stay here', yes: 'Yes, leave', go: () => { pu.editing = null; } }; },
    'p-newest'() {
      const now = onPi(pre.state, editedName(pu.editing)), go = () => openEditor(now.Preset);
      if (!now) return;
      if (isChanged(pu.editing)) pu.dialog = { kind: 'sure', head: 'Open revision ' + now.Revision + '?', lines: ['Your own changes are lost then.'], no: 'Stay here', yes: 'Yes, open it', go }; else go();
    },
    'p-mine'() { const now = onPi(pre.state, editedName(pu.editing)); if (now) pu.editing.base = rmrPlan.load(now.Preset); },
    'p-hide'() { const name = editedName(pu.editing); pu.dialog = { kind: 'sure', head: 'Take ' + name + ' off the list?', lines: ['It is not deleted: you find it under "Off the list" and can show it again.'].concat(isChanged(pu.editing) ? ['Your changes are not saved. They are lost then.'] : []), yes: 'Yes, take it off', message: { _rmr: 'presets', op: 'hide', name }, said: name + ' is off the list.' }; },
    'p-yes'() { const d = pu.dialog; if (d.go) { pu.dialog = null; d.go(); } else if (pre.state) pre.send(Object.assign({ change: pre.state.Change }, d.message, d.kind === 'ask' ? { confirm: true } : {}), d.said); },
    'p-close'() { pu.dialog = null; }, 'p-notice-ok'() { pu.notice = null; },
    'p-reset'() { Object.assign(pu, { name: '', conf: null, editing: null }); },
  };
  function take(from, name) { pu.from = from; pu.name = name; pu.conf = null; pu.dialog = null; }
  const PlanFree = ['p-ask-again', 'p-dev', 'p-notes', 'p-confirm', 'p-undo', 'p-masks', 'p-notice-ok'];

  function act(name, arg) {
    const text = arg === undefined || arg === null ? '' : String(arg), row = /^p-pol-(\d+)$/.exec(name);
    if (row) {
      const m = !pre.pending && list(draft().maskOrder)[+row[1]];
      if (m) { draft().maskOrder.forEach(o => { if (o && same(o.design, m.design)) o.polarity = text; }); firstByMask(); draw(); }      // a design has one polarity
      return;
    }
    if (Object.prototype.hasOwnProperty.call(PlanActs, name)) {
      if (!canPlan() || (pre.pending && !PlanFree.includes(name))) return;
      PlanActs[name](text);
      draw();
      return;
    }
    if (!Object.prototype.hasOwnProperty.call(Acts, name) || (lib.pending && (!Free.includes(name) || (name === 'slot' && ui.placing)))) return;
    look = false;
    Acts[name](text);
    draw();
  }
  // The text fields: the name of a new design, and the texts of a preset. While one has the focus, Escape does nothing in
  // both pages, so none gets the focus by itself, and Enter lets go of it.
  function typed(ev) {
    const d = ui.dialog, e = ev.target, live = e && e.dataset ? e.dataset.live : '';
    if (live && live.startsWith('p-')) {
      if (!pu.editing || !Object.prototype.hasOwnProperty.call(Texts, live.slice(2))) return;
      setAt(draft(), live.slice(2), e.value);
      const v = planView(), bar = roots.plan.querySelector('[data-part="save"]');
      const top = e.getBoundingClientRect ? e.getBoundingClientRect().top : null;
      if (bar) { bar.innerHTML = saveBar(v); steady(e, top); }
      drawn.set(roots.plan, planPage(v));     // the page shows this now: drawing it again would take the field away under the fingers
      return;
    }
    if (live !== 'name' || !d || d.kind !== 'new' || d.step !== 'name') return;
    d.name = e.value.trim();
    const line = box.querySelector('[data-part="name"]'), next = box.querySelector('[data-pn="new-named"]');
    if (line) line.innerHTML = nameLine(lib.state, d.name);
    if (next) next.disabled = !lib.state || !!lib.pending || !polarityOf(lib.state, d.name);
    drawn.set(box, dialog(view()));           // the same here
  }

  // ---------------------------------------------------------------- the page
  const roots = { masks: null, plan: null };
  let box = null, look = false, covered = false;
  const drawn = new Map();
  const isRoot = e => e === roots.masks || e === roots.plan;
  const inPanels = e => [roots.masks, roots.plan, box].some(k => !!(k && k.contains && k.contains(e)));

  // A line that appears above a button must not move it away from under the finger that taps it: scroll by what it moved.
  function steady(e, before) {
    if (!e || before === null || !e.getBoundingClientRect || typeof getComputedStyle !== 'function') return;
    let by = Math.round(e.getBoundingClientRect().top - before), k = e.parentElement;
    for (; k && by; k = k.parentElement) if (k.scrollHeight > k.clientHeight + 1 && (k === document.scrollingElement || /auto|scroll/.test(getComputedStyle(k).overflowY))) { const at = k.scrollTop; k.scrollTop += by; by -= Math.round(k.scrollTop - at); }
  }

  // Replace an element's content only when it is another one, and keep the scroll positions, the focus and the caret.
  function fill(e, html) {
    if (!e || drawn.get(e) === html) return;
    const kept = {}, had = typeof document !== 'undefined' && document.activeElement, name = had && e.contains && e.contains(had) && had.dataset ? had.dataset : null;
    e.querySelectorAll('[data-keep]').forEach(k => { kept[k.dataset.keep] = k.scrollTop; });
    const at = name && name.pn !== undefined ? [name.pn, name.arg] : null, field = name && name.live ? [name.live, had.selectionStart, had.selectionEnd] : null, top = name ? had.getBoundingClientRect().top : null;
    drawn.set(e, html);
    e.innerHTML = html;
    e.querySelectorAll('[data-keep]').forEach(k => { if (kept[k.dataset.keep]) k.scrollTop = kept[k.dataset.keep]; });
    if (field) { const again = e.querySelector('[data-live="' + field[0] + '"]'); if (again) { again.focus({ preventScroll: true }); again.setSelectionRange(field[1], field[2]); steady(again, top); } }
    if (at) { const again = [...e.querySelectorAll('[data-pn]')].find(b => b.dataset.pn === at[0] && b.dataset.arg === at[1] && !b.disabled); if (again) { again.focus({ preventScroll: true }); steady(again, top); } else if (isRoot(e) && e.focus) e.focus({ preventScroll: true }); }
  }
  // Everything behind a dialog is out of reach, except the header with the E-STOP.
  function cover(on) {
    if (on === covered) return;
    covered = on;
    [...document.body.children].forEach(e => { if (e.matches && !e.matches('header, script, style, #pnDialog, [id^="toast"]')) e.inert = on; });
  }
  function draw() {
    const root = open && roots[open], u = uiOf(open);
    if (!root) { if (box) fill(box, ''); if (covered) cover(false); return; }
    let page = '', over = '';
    try { if (open === 'plan') { const v = planView(); page = planPage(v); over = canPlan() ? planDialog(v) : ''; } else { const v = view(); page = masksPage(v); over = dialog(v); } }
    catch (e) {      // a state that this page cannot draw: say so, and never leave the page locked behind a dialog
      console.error('rmrPanels', e);
      u.dialog = u.notice = null; over = '';
      page = say('err', open === 'plan' ? 'This page cannot show the plan.' : 'This page cannot show the list.', 'The Pi sent something that the page does not know. The page and the bridge may be of different versions. The rest of the page works.', '<div class="pn-bar">' + button('Ask again', open === 'plan' ? 'p-ask-again' : 'ask-again', '') + (open === 'plan' ? button('Choose another device', 'p-reset', '', 'quiet') : '') + '</div>');
    }
    const up = !!(u.dialog || u.notice);
    fill(root, page);
    fill(box, over);
    if (up !== covered) {
      cover(up);
      const to = up ? box.querySelector('.pn-dialog .body') : root;      // never a button: a key must not answer a question by itself
      if (to && to.focus) to.focus({ preventScroll: true });
    } else if (up && box.contains && !box.contains(document.activeElement) && !(document.activeElement && document.activeElement.closest && document.activeElement.closest('header'))) { const to = box.querySelector('.pn-dialog .body'); if (to) to.focus({ preventScroll: true }); }
    if (look && !up && open === 'masks') { const e = root.querySelector('.pn-side'); if (e && e.scrollIntoView) e.scrollIntoView({ block: 'nearest' }); look = false; }
  }
  function measure() {
    const h = document.querySelector('header'), px = h && h.getBoundingClientRect ? Math.ceil(h.getBoundingClientRect().height) : 0;
    if (px && document.documentElement.style.setProperty) document.documentElement.style.setProperty('--pn-head', px + 'px');
  }
  // name: a tab of this file that opens now, or null when another tab opens. What is typed into a preset stays.
  function show(name) {
    const before = open;
    open = name === 'masks' || name === 'plan' ? name : null;
    if (open !== 'masks') { ui.notice = null; if (ui.dialog && ui.dialog.kind !== 'ask' && ui.dialog.kind !== 'choose') ui.dialog = null; }      // a question of the Pi waits for its answer
    if (open !== 'plan' && before === 'plan') pu.notice = pu.dialog = null;
    document.body.classList.toggle('pn-open', !!open);
    if (open) { measure(); if (host && host.link() === 'on') [pre, lib].forEach(S => { if (!S.state && !S.asking) S.ask(); }); }
    draw();
    if (open && !covered && roots[open] && roots[open].focus) roots[open].focus({ preventScroll: true });   // so that the arrow and page keys scroll here
  }
  function guarded(f) { return (...a) => { try { return f(...a); } catch (e) { console.error('rmrPanels', e); } }; }
  function tapped(ev) {
    const b = ev.target && ev.target.closest ? ev.target.closest('[data-pn]') : null;
    if (b && !b.disabled) act(b.dataset.pn, b.dataset.arg);
  }
  function attach(h) {
    host = h;
    roots.masks = document.getElementById('pnMasks'); roots.plan = document.getElementById('pnPlan'); box = document.getElementById('pnDialog');
    try { closed = localStorage.getItem(ClosedKey) || ''; } catch (e) {}
    [roots.masks, roots.plan, box].forEach(e => {
      if (!e) return;
      e.addEventListener('click', guarded(tapped));
      e.addEventListener('input', guarded(typed));
      e.addEventListener('keydown', guarded(ev => { if (ev.key === 'Enter' && ev.target && ev.target.dataset && ev.target.dataset.live) ev.target.blur(); }));
    });
    const again = guarded(() => { if (open) measure(); }), header = document.querySelector('header');
    window.addEventListener('resize', again);
    if (header && typeof ResizeObserver !== 'undefined') new ResizeObserver(again).observe(header);       // its buttons can wrap into a second row
    draw();
  }

  return {
    attach, show, greeted, linkChanged, message, act, typed,
    dialogOpen: () => !!open && !!(uiOf(open).dialog || uiOf(open).notice),
    // for the tests: the drawing functions, and what is on the screen
    masksPage, dialog, view, get ui() { return ui; }, get state() { return lib.state; }, get acts() { return Object.keys(Acts); },
    planPage, planDialog, planView, get planUi() { return pu; }, get presets() { return pre.state; }, get planActs() { return Object.keys(PlanActs); },
  };
})();
if (typeof window !== 'undefined' && window.rmrPanelsHost) { try { rmrPanels.attach(window.rmrPanelsHost); } catch (e) { console.error('rmrPanels attach', e); } }
