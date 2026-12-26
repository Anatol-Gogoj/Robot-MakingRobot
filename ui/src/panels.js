// The panels that both control pages share (issue #564): the Masks tab. tools/sync_panels.py pastes this file and
// panels.css into RMR_Controller.html and RMR_Touch.html. Edit them here, never in a page.
//
// It shows the mask library that the Pi keeps, and sends a person's corrections to it. The messages are described in
// pi-panel/README.md, "The mask library". Rules that must stay true:
//   - No G-code. The only way out is host.send(), which passes library messages to a bridge that offered them.
//   - Escape is the E-STOP. This file never handles that key and never stops it.
//   - Nothing on the screen changes before the Pi has answered.
//   - Slots, racks, frames and what the machine lacks come from the state. This file names none of them.
//
// The page gives it window.rmrPanelsHost:
//   link()          'usb' (no bridge), 'off' (bridge not connected), 'wait' (no greeting yet) or 'on'
//   caps()          what the bridge's greeting offered
//   why(kind)       why the bridge has no 'library', or ''
//   send(message)   true when it went out
//   busy()          a run, a program or a hold is open in this page (for the Plan tab)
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
  let state = null;                // the library's newest state
  let pending = null;              // the change that waits for its answer: { message, dialog, timer, said }
  let asking = null;               // the same for a get: { req, timer }
  let late = null;                 // a change that got no answer in time: { ..., wanted, at, seen (the first state after it), over }
  let noList = false;              // the Pi did not answer a get
  let counter = 0;
  let open = null;                 // the open tab of this file, or null
  let closed = '';                 // the reading whose list was closed on this screen
  const ui = { view: 'slots', slot: null, id: null, filter: '', placing: null, dialog: null, notice: null };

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

  // ---------------------------------------------------------------- messages
  const view = () => {
    const link = host ? host.link() : 'usb', on = link === 'on';
    return { link, offered: on && host.caps().includes('library'), why: on ? host.why('library') : '', state, ui, waiting: !!pending, noList, closed };
  };

  function ask() {                 // get the state
    if (!host || !host.caps().includes('library')) return;
    if (asking) clearTimeout(asking.timer);
    noList = false;
    asking = { req: 'get-' + ++counter };
    asking.timer = setTimeout(guarded(() => { asking = null; noList = true; draw(); }), WaitMs);
    if (!host.send({ _rmr: 'library', op: 'get', req: asking.req })) { clearTimeout(asking.timer); asking = null; noList = true; }
  }

  // Send one change. It names the state that the operator saw, so the Pi refuses it when the library has changed since then.
  function change(op, fields, said) { if (state) send(Object.assign({ _rmr: 'library', op, change: state.Change }, fields), said); }
  const wanted = m => JSON.stringify(Object.keys(m).filter(k => !['req', 'change', 'change_id', 'confirm'].includes(k)).sort().map(k => [k, m[k]]));
  function send(message, said) {
    if (pending || !host) return;
    const m = Object.assign({}, message);
    if (!m.change_id) m.change_id = late && !late.over && late.wanted === wanted(m) && Date.now() - late.at < RepeatMs ? late.message.change_id : newId();
    m.req = 'change-' + ++counter;
    if (typeof document !== 'undefined' && document.activeElement && document.activeElement.blur && inPanels(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur();
    if (!host.send(m)) { notice('Nothing was sent', 'The page is not connected to the Pi.'); return; }
    pending = { message: m, dialog: ui.dialog, said: said || '' };
    pending.timer = setTimeout(guarded(() => unanswered()), WaitMs);
    draw();
  }
  function unanswered() {
    clearTimeout(pending.timer);
    late = Object.assign(pending, { wanted: wanted(pending.message), at: Date.now() });
    pending = null;
    if (ui.dialog && (ui.dialog.kind === 'ask' || ui.dialog.kind === 'sure')) ui.dialog = null;     // its question may be answered by now
    notice('No answer from the Pi', 'No answer from the Pi. Look at the list before you try again.');
    ask();
  }
  function notice(head, text) {
    ui.notice = { head, text };
    if (host) { host.log('Masks: ' + text); if (!open) host.toast(text, 'warn'); }
    draw();
  }

  function answered(p, m) {
    if (p.timer) clearTimeout(p.timer);
    if (p === late && ui.notice && ui.notice.head === 'No answer from the Pi') ui.notice = null;
    pending = null; late = null;
    if (!open && !m.ok && (typeof m.confirm === 'string' || Array.isArray(m.choose))) { const text = 'Not recorded yet: the Pi has a question. Open the Masks tab.'; host.log('Masks: ' + text); host.toast(text, 'warn'); }
    if (p.at && !m.ok && ui.dialog && ui.dialog !== p.dialog) { draw(); return; }      // too late, and nothing changed: the operator is at something else
    if (m.ok) {
      if (ui.dialog === p.dialog) ui.dialog = null;
      if (p.message.op === 'add' || p.message.op === 'new_mask') { ui.placing = null; if (p.message.slot) { ui.slot = p.message.slot; ui.id = null; ui.view = 'slots'; } else { ui.slot = null; ui.id = m.id || p.message.id || null; } look = true; }
      host.toast(m.already ? 'It was recorded before. Nothing changed.' : p.said || 'Recorded.', m.already ? 'info' : 'success');
      if (!state || m.change !== state.Change) ask();
    } else if (typeof m.confirm === 'string') {
      ui.dialog = Object.assign({ kind: 'ask', message: p.message, said: p.said, lines: [m.confirm] }, question(p.message));
    } else if (Array.isArray(m.choose)) {
      ui.dialog = { kind: 'choose', message: p.message, said: p.said, list: m.choose };
    } else {
      if (ui.dialog && (ui.dialog.kind === 'ask' || ui.dialog.kind === 'sure')) ui.dialog = null;   // it asked about a state that is gone
      if (m.stale && !m.state) ask();
      notice(m.stale ? 'The library has changed' : 'Not recorded', m.error || 'The Pi gave an answer that this page does not know. Look at the list before you try again.');
    }
    draw();
  }
  function question(m) {
    const mask = state && m.id ? maskById(state, m.id) : null, name = mask ? short(mask) : 'the mask';
    if (m.op === 'add') return { head: 'Put ' + name + ' into ' + m.slot + '?', yes: 'Yes, it is in ' + m.slot };
    if (m.op === 'new_mask') return { head: 'Put the new mask into ' + m.slot + '?', yes: 'Yes, it is in ' + m.slot };
    if (m.op === 'remove') return m.id ? { head: 'Is ' + name + ' out?', yes: 'Yes, it is out' } : lostIn(state || {}).some(c => c.Slot === m.slot) ? { head: 'Did you take the mask of slot ' + m.slot + ' out?', yes: 'Yes, it is out' } : { head: 'Is slot ' + m.slot + ' empty?', yes: 'Yes, it is empty' };
    if (m.op === 'put_back') return { head: m.slot ? 'Is the mask back in slot ' + m.slot + '?' : 'Is the mask back in its slot?', yes: 'Yes, it is back' };
    return { head: 'Is that right?', yes: 'Yes, go on' };
  }

  // The form for a new record works on what the library had when it began. Look again after each state.
  function overtaken() {
    const d = ui.dialog;
    if (!d || d.kind !== 'new' || pending) return;
    if (maskById(state, d.id)) { ui.dialog = null; notice('The library has this mask now', 'The library has a record for ' + d.id + ' now. Look at it before you go on.'); return; }
    if (d.fresh && (d.step === 'frame' || d.step === 'last') && revisionsOf(state, d.name).some(k => k.Revision === d.revision)) Object.assign(d, { step: 'revision', frame: null, note: 'Revision ' + d.revision + ' of ' + d.name + ' was made by somebody else in the meantime. Choose again.' });
  }

  function message(m) {
    const p = pending && m.req === pending.message.req ? pending : !pending && late && m.req === late.message.req ? late : null;
    if (m.state && typeof m.state === 'object') {      // draw every state, also one with the same number
      state = m.state; noList = false;
      // Once the library has changed after the operator could look, the same tap is a new change. With the old change_id
      // the Pi would answer "already" and record nothing.
      if (late && late.seen === undefined) late.seen = state.Change; else if (late && state.Change !== late.seen) late.over = true;
      if (!p) overtaken();
    }
    if (asking && m.req === asking.req) {
      clearTimeout(asking.timer); asking = null;
      if (!m.state) { noList = true; notice('No list from the Pi', m.error || 'The Pi sent no list.'); return; }
    }
    if (p) answered(p, m); else draw();
  }

  // The bridge said hello, or told of its serial port. fresh: a new greeting, which says what this bridge offers.
  function greeted(fresh) { if (fresh) ask(); draw(); }
  // The link came or went. What was sent on the old one gets no answer any more.
  function linkChanged() {
    if (asking) { clearTimeout(asking.timer); asking = null; }
    state = null; noList = false;
    if (pending) {
      clearTimeout(pending.timer);
      late = Object.assign(pending, { wanted: wanted(pending.message), at: Date.now() });
      pending = null;
      notice('No answer from the Pi', 'The connection to the Pi was lost before it answered. Look at the list before you try again.');
    }
    draw();
  }

  // ---------------------------------------------------------------- taps
  const Sure = {
    void: ['Did the print fail?', 'The mask is recorded as failed. This cannot be undone, and its ID is not used again.', 'Yes, it failed'],
    retired: ['Retire this mask?', 'Retire it when it is broken or worn. The machine will never use it again. This cannot be undone.', 'Yes, retire it'],
  };
  function sure(op, id) {          // the Pi does not ask before these two, and they are final
    const m = state && maskById(state, id);
    if (m) ui.dialog = { kind: 'sure', head: Sure[op][0], lines: [title(m) + '.', Sure[op][1]], yes: Sure[op][2], message: { _rmr: 'library', op, id, change: state.Change } };
  }
  const put = (id, slot) => change('add', { id, slot }, 'Recorded in slot ' + slot + '.');
  const lost = (slot, op, said) => { const c = state && lostIn(state).find(k => k.Slot === slot); if (c) change(op, op === 'remove' && c.Id ? { id: c.Id } : rowOf(state, slot) ? { slot } : c.Id ? { id: c.Id } : {}, said); };      // a slot that the settings lost cannot be named
  const Acts = {
    'ask-again'() { ask(); },
    view(a) { ui.view = a; }, filter(a) { ui.filter = a; },
    slot(a) { if (ui.placing) { put(ui.placing, a); return; } if (ui.slot === a) ui.slot = null; else { ui.slot = a; look = true; } ui.id = null; },
    'show-slot'(a) { ui.slot = a; ui.id = null; look = true; },
    mask(a) { const m = state && maskById(state, a), r = m && m.Place === 'library' && rowOf(state, m.Slot); ui.slot = r ? m.Slot : null; ui.id = r ? null : a; look = true; },
    deselect() { ui.slot = ui.id = null; look = true; },
    out(a) { change('remove', { id: a }, 'Recorded as taken out.'); },
    empty(a) { change('remove', { slot: a }, 'Slot ' + a + ' is recorded as empty.'); },
    'back-in'(a) { lost(a, 'put_back', 'Recorded in slot ' + a + '.'); }, 'lost-out'(a) { lost(a, 'remove', 'Recorded.'); },
    printed(a) { change('printed', { id: a }); }, cleaned(a) { change('cleaned', { id: a }); },
    'sure-void'(a) { sure('void', a); }, 'sure-retired'(a) { sure('retired', a); },
    place(a) { ui.placing = a; ui.view = 'slots'; ui.slot = ui.id = null; }, 'place-cancel'() { ui.placing = null; },
    pick(a) { ui.filter = ''; ui.dialog = { kind: 'pick', slot: a }; }, put(a) { put(a, ui.dialog.slot); },
    'type-id'(a) { ui.dialog = { kind: 'id', typed: '', slot: a || null }; },
    key(a) { const d = ui.dialog; d.typed = a === 'C' ? '' : a === 'B' ? d.typed.slice(0, -1) : (d.typed + a).slice(0, 12); },
    'id-ok'() { const d = ui.dialog, id = asId(d.typed); if (d.slot) put(id, d.slot); else { ui.dialog = null; Acts.mask(id); } },
    'new-start'() { const d = ui.dialog; ui.dialog = { kind: 'new', id: asId(d.typed), slot: d.slot, step: 'design', name: '', revision: 0, frame: null }; },
    'new-design'(a) { Object.assign(ui.dialog, { name: a, own: false, step: 'revision' }); }, 'new-other'() { Object.assign(ui.dialog, { name: '', own: true, step: 'name' }); },
    'new-named'() {
      const d = ui.dialog, known = revisionsOf(state, d.name)[0];
      if (!polarityOf(state, d.name)) return;
      if (known) Object.assign(d, { name: known.Design, step: 'revision' }); else Object.assign(d, { revision: 1, fresh: true, step: 'frame' });      // the name as the library writes it
    },
    'new-revision'(a) { const d = ui.dialog; Object.assign(d, { revision: +a, fresh: !revisionsOf(state, d.name).some(k => k.Revision === +a), step: 'frame', note: '' }); },
    'new-frame'(a) { const f = list(state && state.Frames)[+a]; if (f) Object.assign(ui.dialog, { frame: f, step: 'last' }); },
    'new-noframe'() { ui.dialog = null; notice('No record was made', 'This frame does not fit the machine.'); },
    'new-back'() { const d = ui.dialog, before = d.own ? 'name' : 'design'; d.step = d.step === 'last' ? 'frame' : d.step === 'frame' ? (revisionsOf(state, d.name).length ? 'revision' : 'name') : d.step === 'revision' ? before : 'design'; if (d.step === 'frame') d.frame = null; },
    'new-make'() { const d = ui.dialog; change('new_mask', Object.assign({ id: d.id, design: d.name, revision: d.revision, polarity: polarityOf(state, d.name), frame_name: d.frame[0], frame_version: d.frame[1] }, d.slot ? { slot: d.slot } : {}), 'The record is made.'); },
    chosen(a) { const d = ui.dialog, m = Object.assign({}, d.message, { id: a }); delete m.change_id; send(m, d.said); },
    yes() { const d = ui.dialog; send(d.kind === 'ask' ? Object.assign({}, d.message, { confirm: true }) : d.message, d.said); },
    close() { ui.dialog = null; }, 'notice-ok'() { ui.notice = null; },
    'scan-close'() { keepClosed(state && state.Relearn ? scanKey(state.Relearn) : ''); }, 'scan-show'() { keepClosed(''); ui.slot = ui.id = null; },
    none() {},
  };
  function keepClosed(key) { closed = key; try { localStorage.setItem(ClosedKey, key); } catch (e) {} }
  // While a change waits for its answer, only looking around is possible.
  const Free = ['view', 'filter', 'slot', 'show-slot', 'mask', 'deselect', 'place-cancel', 'scan-close', 'scan-show', 'notice-ok', 'ask-again', 'none'];
  function act(name, arg) {
    if (!Object.prototype.hasOwnProperty.call(Acts, name) || (pending && (!Free.includes(name) || (name === 'slot' && ui.placing)))) return;
    look = false;
    Acts[name](arg === undefined || arg === null ? '' : String(arg));
    draw();
  }
  // The only text field, the name of a new design. While it has the focus, Escape does nothing in both pages, so it never
  // gets the focus by itself, and Enter lets go of it.
  function typed(ev) {
    const d = ui.dialog, e = ev.target;
    if (!e || !e.dataset || e.dataset.live !== 'name' || !d || d.kind !== 'new' || d.step !== 'name') return;
    d.name = e.value.trim();
    const line = box.querySelector('[data-part="name"]'), next = box.querySelector('[data-pn="new-named"]');
    if (line) line.innerHTML = nameLine(state, d.name);
    if (next) next.disabled = !state || !!pending || !polarityOf(state, d.name);
    drawn.set(box, dialog(view()));           // the box shows this now: drawing it again would take the field away under the fingers
  }

  // ---------------------------------------------------------------- the page
  let root = null, box = null, look = false, covered = false;
  const drawn = new Map();
  const inPanels = e => !!((root && root.contains && root.contains(e)) || (box && box.contains && box.contains(e)));

  // Replace an element's content only when it is another one, and keep the scroll positions, the focus and the caret.
  function fill(e, html) {
    if (!e || drawn.get(e) === html) return;
    const kept = {}, had = typeof document !== 'undefined' && document.activeElement, name = had && e.contains && e.contains(had) && had.dataset ? had.dataset : null;
    e.querySelectorAll('[data-keep]').forEach(k => { kept[k.dataset.keep] = k.scrollTop; });
    const at = name && name.pn !== undefined ? [name.pn, name.arg] : null, field = name && name.live ? [name.live, had.selectionStart, had.selectionEnd] : null;
    drawn.set(e, html);
    e.innerHTML = html;
    e.querySelectorAll('[data-keep]').forEach(k => { if (kept[k.dataset.keep]) k.scrollTop = kept[k.dataset.keep]; });
    if (field) { const again = e.querySelector('[data-live="' + field[0] + '"]'); if (again) { again.focus({ preventScroll: true }); again.setSelectionRange(field[1], field[2]); } }
    if (at) { const again = [...e.querySelectorAll('[data-pn]')].find(b => b.dataset.pn === at[0] && b.dataset.arg === at[1] && !b.disabled); if (again) again.focus({ preventScroll: true }); else if (e === root && root.focus) root.focus({ preventScroll: true }); }
  }
  // Everything behind a dialog is out of reach, except the header with the E-STOP.
  function cover(on) {
    if (on === covered) return;
    covered = on;
    [...document.body.children].forEach(e => { if (e.matches && !e.matches('header, script, style, #pnDialog, [id^="toast"]')) e.inert = on; });
  }
  function draw() {
    if (!root || !open) { if (box) fill(box, ''); if (covered) cover(false); return; }
    let page = '', over = '';
    try { const v = view(); page = masksPage(v); over = dialog(v); }
    catch (e) {      // a state that this page cannot draw: say so, and never leave the page locked behind a dialog
      console.error('rmrPanels', e);
      ui.dialog = ui.notice = null; over = '';
      page = say('err', 'This page cannot show the list.', 'The Pi sent something that the page does not know. The page and the bridge may be of different versions. The rest of the page works.', '<div class="pn-bar">' + button('Ask again', 'ask-again', '') + '</div>');
    }
    const up = !!(ui.dialog || ui.notice);
    fill(root, page);
    fill(box, over);
    if (up !== covered) {
      cover(up);
      const to = up ? box.querySelector('.pn-dialog .body') : root;      // never a button: a key must not answer a question by itself
      if (to && to.focus) to.focus({ preventScroll: true });
    } else if (up && box.contains && !box.contains(document.activeElement) && !(document.activeElement && document.activeElement.closest && document.activeElement.closest('header'))) { const to = box.querySelector('.pn-dialog .body'); if (to) to.focus({ preventScroll: true }); }
    if (look && !up) { const e = root.querySelector('.pn-side'); if (e && e.scrollIntoView) e.scrollIntoView({ block: 'nearest' }); look = false; }
  }
  function measure() {
    const h = document.querySelector('header'), px = h && h.getBoundingClientRect ? Math.ceil(h.getBoundingClientRect().height) : 0;
    if (px && document.documentElement.style.setProperty) document.documentElement.style.setProperty('--pn-head', px + 'px');
  }
  // name: a tab of this file that opens now, or null when another tab opens.
  function show(name) {
    open = name || null;
    if (!open) { ui.notice = null; if (ui.dialog && ui.dialog.kind !== 'ask' && ui.dialog.kind !== 'choose') ui.dialog = null; }      // a question of the Pi waits for its answer
    document.body.classList.toggle('pn-open', !!open);
    if (open) { measure(); if (host && host.link() === 'on' && !state && !asking) ask(); }
    draw();
    if (open && !covered && root && root.focus) root.focus({ preventScroll: true });   // so that the arrow and page keys scroll here
  }
  function guarded(f) { return (...a) => { try { return f(...a); } catch (e) { console.error('rmrPanels', e); } }; }
  function tapped(ev) {
    const b = ev.target && ev.target.closest ? ev.target.closest('[data-pn]') : null;
    if (b && !b.disabled) act(b.dataset.pn, b.dataset.arg);
  }
  function attach(h) {
    host = h;
    root = document.getElementById('pnMasks'); box = document.getElementById('pnDialog');
    try { closed = localStorage.getItem(ClosedKey) || ''; } catch (e) {}
    [root, box].forEach(e => { if (e) e.addEventListener('click', guarded(tapped)); });
    if (box) {
      box.addEventListener('input', guarded(typed));
      box.addEventListener('keydown', guarded(ev => { if (ev.key === 'Enter' && ev.target && ev.target.dataset && ev.target.dataset.live) ev.target.blur(); }));
    }
    const again = guarded(() => { if (open) measure(); }), header = document.querySelector('header');
    window.addEventListener('resize', again);
    if (header && typeof ResizeObserver !== 'undefined') new ResizeObserver(again).observe(header);       // its buttons can wrap into a second row
    draw();
  }

  return {
    attach, show, greeted, linkChanged, message, act, typed,
    dialogOpen: () => !!open && !!(ui.dialog || ui.notice),
    // for the tests: the drawing functions, and what is on the screen
    masksPage, dialog, view, get ui() { return ui; }, get state() { return state; }, get acts() { return Object.keys(Acts); },
  };
})();
if (typeof window !== 'undefined' && window.rmrPanelsHost) { try { rmrPanels.attach(window.rmrPanelsHost); } catch (e) { console.error('rmrPanels attach', e); } }
