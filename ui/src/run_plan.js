// Device presets and the run plan (issue #566): what a run of N devices needs before it starts.
//
// A plain script: no import, no export, no DOM, no storage, and it never sends G-code. Both pages must
// work the plan out with the same code and must stay single files, so tools/sync_panels.py pastes this text
// into them, in front of the Run Log, which takes its P and N order from here. It defines one global, rmrPlan.
//
// PRESET, format 'rmr-device-preset', version 1. Today's Run Log preset with more fields: material,
// thicknessUm, targetLayers, firstElectrode, dispenseMl and the rest keep their names and meaning, and
// so does `sequencer`, the snapshot of the Process Sequencer's inputs by element id. New fields:
//   format, formatVersion   'rmr-device-preset', 1
//   name, revision          a changed preset is a new revision (revise)
//   description             short text
//   electrodeLayers         default: targetLayers - 1. Electrode layer k lies on dielectric layer k
//   maskOrder               [{design, revision, polarity}], names as in the mask library (#564, #565).
//                           Electrode layer k uses entry (k - 1) mod length. Without it: firstElectrode
//                           after odd layers, the other one after even layers. polarity ('P' or 'N') is
//                           optional; it lets a page without the library know the order.
//   devicesPerMask          one press makes this many devices
//   spots                   [{x, y}], mm from the substrate's center, one stamp each. X is to the right and Y to
//                           the rear, seen from above. Optional, all three or none: pressX, pressY (where the head
//                           presses, mm from the chuck's center) and chuckTurn (degrees, counter-clockwise). x and y
//                           are then the place on the substrate at chuck turn 0, as spot() works it out. Without
//                           them the head presses at x, y with chuck turn 0
//   filter                  {cntBlend, concentration, volumeMl, spares}: two texts, mL per filter, count
//   purge                   {each, primeMl}. each: 'start' (once per syringe) or 'layer' (before every
//                           dose). primeMl: total to prime one syringe. A purge is sequencer.syrPurgeVol
//   margin                  {elastomerPct}: extra elastomer to prepare, in percent
// A field that is null or absent is "not set": the plan says so and does not guess. A 0 also means "not
// set" where today's presets use it so: targetLayers, dispenseMl, calMl, syrStroke, syrMaxDose,
// syrMaxRetract, syrIdleLimit, uvTime and seqSpinDur.
//
// LIBRARY: the mask library's own record (format 'rmr-mask-library', version 1: Designs, Masks) or the
// state that its service sends, or null when there is none.
// MACHINE: {stackSize, strokeMm, frames}: cartridges in a full stack, the barrel's stroke, and the mask
// frames that fit as [[name, version], ...]; the library service's own list counts when frames is absent.
// What is absent is not checked, and the plan says so.
// CONFIRMED: {elastomerMl, filters, masks}: what the operator says is ready. The amounts are compared
// with the plan, so an old answer does not cover a larger run. masks: true is asked for only when the
// masks could not be checked.
const rmrPlan = (function () {
  'use strict';
  const FORMAT = 'rmr-device-preset', FORMAT_VERSION = 1;
  const LIBRARY_FORMAT = 'rmr-mask-library', LIBRARY_VERSION = 1;
  const MAX_DEVICES = 1000;
  const SUBSTRATE_MAX_MM = 203.2;     // the largest substrate, 8 in across
  const SPOT_PLAY_MM = 0.05;          // x and y of a spot may differ by this much from its press place and turn
  const PLAY_MM = 0.02;     // kept free at the end of the stroke: the page reads the plunger's place to 0.01 mm
  const NEW_FIELDS = ['electrodeLayers', 'maskOrder', 'devicesPerMask', 'spots', 'filter', 'purge', 'margin'];

  // ---- small helpers ----
  const isObj = v => !!v && typeof v === 'object' && !Array.isArray(v);
  const part = v => isObj(v) ? v : {};
  const unset = v => v === undefined || v === null || (typeof v === 'string' && v.trim() === '');
  const clone = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
  const show = v => { const s = JSON.stringify(v); return s === undefined ? String(v) : s.length > 40 ? s.slice(0, 37) + '...' : s; };
  const round = v => Math.round(v * 1e6) / 1e6;
  const fmt = v => String(Math.round(v * 100) / 100);
  const up = v => Math.ceil(v * 100 - 1e-6) / 100;      // amounts to prepare are shown rounded up
  const count = (n, one, many) => n + ' ' + (n === 1 ? one : (many || one + 's'));
  const same = (a, b) => String(a).toLowerCase() === String(b).toLowerCase();     // library names ignore case
  const title = m => m.design + ' r' + m.revision;
  function toNumber(v) {     // numbers, and the strings that an input's value gives; anything else is NaN
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    if (typeof v !== 'string' || unset(v)) return NaN;
    const n = Number(v);
    return isFinite(n) ? n : NaN;
  }

  // ---- the preset's numbers: one table for the check and for the plan ----
  const seq = p => part(p.sequencer);
  const RULES = {
    targetLayers: { what: 'The number of dielectric layers', at: p => p.targetLayers, whole: true, min: 1, max: 1000, zeroUnset: true },
    electrodeLayers: { what: 'The number of electrode layers', at: p => p.electrodeLayers, whole: true, min: 1, max: 1000 },
    devicesPerMask: { what: 'The number of devices per mask', at: p => p.devicesPerMask, whole: true, min: 1, max: 100 },
    volumeMl: { what: 'The volume per filter in mL', at: p => part(p.filter).volumeMl, above: 0, max: 10000 },
    spares: { what: 'The number of spare filters', at: p => part(p.filter).spares, whole: true, min: 0, max: 1000 },
    primeMl: { what: 'The volume to prime one syringe in mL', at: p => part(p.purge).primeMl, min: 0, max: 1000 },
    elastomerPct: { what: 'The elastomer margin in percent', at: p => part(p.margin).elastomerPct, min: 0, max: 1000 },
    specDose: { what: 'The dose per layer in mL (dispenseMl)', at: p => p.dispenseMl, above: 0, max: 1000, zeroUnset: true },
    seqDose: { what: 'The dispense volume in the sequencer settings (syrVol)', at: p => seq(p).syrVol, above: 0, max: 1000 },
    calMm: { what: 'The syringe calibration in mm (calMm)', at: p => seq(p).calMm, above: 0, max: 10000 },
    calMl: { what: 'The syringe calibration in mL (calMl)', at: p => seq(p).calMl, above: 0, max: 10000, zeroUnset: true },
    strokeMm: { what: 'The barrel stroke in the sequencer settings (syrStroke)', at: p => seq(p).syrStroke, above: 0, max: 1000, zeroUnset: true },
    purgeMl: { what: 'The purge volume in the sequencer settings (syrPurgeVol)', at: p => seq(p).syrPurgeVol, min: 0, max: 1000 },
    pressMl: { what: 'The prime volume per press in the sequencer settings (syrPrimeVol)', at: p => seq(p).syrPrimeVol, min: 0, max: 1000 },
    maxDoseMm: { what: 'The largest dose in the sequencer settings (syrMaxDose)', at: p => seq(p).syrMaxDose, above: 0, max: 1000, zeroUnset: true },
    pullMl: { what: 'The pullback in the sequencer settings (syrPull)', at: p => seq(p).syrPull, min: 0, max: 1000 },
    maxPullMm: { what: 'The largest retract in the sequencer settings (syrMaxRetract)', at: p => seq(p).syrMaxRetract, above: 0, max: 1000, zeroUnset: true },
    spinS: { what: 'The spin time in the sequencer settings (seqSpinDur)', at: p => seq(p).seqSpinDur, above: 0, max: 1e6, zeroUnset: true },
    idleS: { what: 'The idle limit in the sequencer settings (syrIdleLimit)', at: p => seq(p).syrIdleLimit, above: 0, max: 1e6, zeroUnset: true },
    cureS: { what: 'The cure time in the sequencer settings (uvTime)', at: p => seq(p).uvTime, above: 0, max: 1e6, zeroUnset: true },
  };
  // {set, ok, v}: v is the number, or null when it is not set or not usable
  function read(p, key) {
    const r = RULES[key], raw = r.at(p);
    if (unset(raw)) return { set: false, ok: true, v: null };
    const n = toNumber(raw);
    if (n === 0 && r.zeroUnset) return { set: false, ok: true, v: null };
    const ok = !isNaN(n) && (!r.whole || Math.floor(n) === n) && (r.min === undefined || n >= r.min) &&
      (r.above === undefined || n > r.above) && n <= r.max;
    return { set: true, ok, v: ok ? n : null };
  }
  const val = (p, key) => read(p, key).v;
  function limits(r) {
    return 'must be a ' + (r.whole ? 'whole number' : 'number') + ' ' +
      (r.above === undefined ? 'from ' + r.min + ' to ' : 'above ' + r.above + ' and at most ') + r.max;
  }

  // ---- presets: load, new revision, the copy that a run keeps ----
  // A copy in this format. What an old preset does not know becomes null, and nothing it says is changed.
  // name: an old preset is stored under its name and does not carry it.
  function load(raw, name) {
    if (!isObj(raw)) return null;
    const p = clone(raw);
    if (p.format === undefined && p.formatVersion === undefined) {
      p.format = FORMAT; p.formatVersion = FORMAT_VERSION;
      if (unset(p.revision)) p.revision = 1;
    }
    if (unset(p.name)) p.name = unset(name) ? '' : String(name);
    if (unset(p.description)) p.description = '';
    NEW_FIELDS.forEach(k => { if (p[k] === undefined) p[k] = null; });
    return p;
  }
  function deepFreeze(o) {
    if (o && typeof o === 'object') { Object.keys(o).forEach(k => deepFreeze(o[k])); Object.freeze(o); }
    return o;
  }
  // The copy a run keeps: later edits of the preset, or of what it was made from, do not reach it.
  const freeze = preset => deepFreeze(load(preset));
  function sorted(v) {
    if (Array.isArray(v)) return v.map(sorted);
    if (!isObj(v)) return v;
    const o = {};
    Object.keys(v).sort().forEach(k => { o[k] = sorted(v[k]); });
    return o;
  }
  const content = p => { const c = load(p); delete c.revision; return JSON.stringify(sorted(c)); };
  // The preset with these fields changed, as the next revision. A change that changes nothing keeps the revision.
  // A group such as sequencer is replaced as a whole: pass all of its fields.
  function revise(preset, changes) {
    if (!isObj(preset)) return null;
    const before = load(preset), after = load(Object.assign({}, before, clone(changes)));
    after.revision = content(before) === content(after) ? before.revision : (toNumber(before.revision) || 0) + 1;
    return after;
  }

  // ---- stamp spots ----
  // The spot that a press at pressX, pressY makes with the chuck turned by chuckTurn. x and y: its place on the substrate.
  function spot(pressX, pressY, chuckTurn) {
    const t = chuckTurn * Math.PI / 180, cent = v => Math.round(v * 100) / 100 + 0;      // + 0: never -0
    return { x: cent(pressX * Math.cos(t) + pressY * Math.sin(t)), y: cent(-pressX * Math.sin(t) + pressY * Math.cos(t)), pressX, pressY, chuckTurn };
  }
  const isNumber = v => typeof v === 'number' && isFinite(v);
  // What is wrong with one spot, or ''. Typed numbers only: a spot is a place to press, so nothing is read into a text.
  function spotFault(s) {
    if (!isObj(s) || !isNumber(s.x) || !isNumber(s.y)) return 'needs x and y in mm.';
    const three = [s.pressX, s.pressY, s.chuckTurn], given = three.filter(v => !unset(v)).length;
    if (given) {
      if (given < 3) return 'needs all three of pressX, pressY and chuckTurn, or none of them.';
      if (!three.every(isNumber)) return 'needs its press place in mm and its chuck turn in degrees.';
      if (s.chuckTurn < 0 || s.chuckTurn >= 360) return 'needs a chuck turn from 0 to below 360 degrees, not ' + fmt(s.chuckTurn) + '.';
      const at = spot(s.pressX, s.pressY, s.chuckTurn);
      if (Math.abs(at.x - s.x) > SPOT_PLAY_MM + 1e-9 || Math.abs(at.y - s.y) > SPOT_PLAY_MM + 1e-9) return 'is at ' + fmt(s.x) + ', ' + fmt(s.y) + ', but its press place and chuck turn give ' + fmt(at.x) + ', ' + fmt(at.y) + '.';
    }
    const far = Math.sqrt(s.x * s.x + s.y * s.y);
    return far > SUBSTRATE_MAX_MM / 2 + 1e-9 ? 'is ' + fmt(far) + ' mm from the center. The substrate ends at ' + fmt(SUBSTRATE_MAX_MM / 2) + ' mm.' : '';
  }
  // Whether the stamps need a chuck turn or a second press place, which the sequencer does not have.
  function manyPlaces(spots) {
    const places = spots.map(s => (unset(s.pressX) ? { x: s.x, y: s.y, turn: 0 } : { x: s.pressX, y: s.pressY, turn: s.chuckTurn }));
    return places.some(p => p.turn !== 0 || p.x !== places[0].x || p.y !== places[0].y);
  }

  // ---- check: every problem of the preset itself, in plain words. An empty list means that it is fine ----
  function check(preset) {
    if (!isObj(preset)) return ['This is not a device preset.'];
    const p = load(preset), out = [];
    if (p.format !== FORMAT) return ['This is not a device preset: its format is ' + show(p.format) + '.'];
    if (p.formatVersion !== FORMAT_VERSION) return ['This preset has format version ' + show(p.formatVersion) + '. This page knows version ' + FORMAT_VERSION + '.'];
    if (preset.format !== undefined && (typeof p.name !== 'string' || !p.name.trim())) out.push('The preset has no name.');
    if (typeof p.revision !== 'number' || !(p.revision >= 1) || Math.floor(p.revision) !== p.revision) out.push('The preset\'s revision must be a whole number from 1, not ' + show(p.revision) + '.');
    if (!unset(p.sequencer) && !isObj(p.sequencer)) out.push('The sequencer settings are not a list of fields.');
    ['filter', 'purge', 'margin'].forEach(k => { if (!unset(p[k]) && !isObj(p[k])) out.push('The field ' + k + ' must be a group of fields, not ' + show(p[k]) + '.'); });
    Object.keys(RULES).forEach(k => {
      const r = read(p, k);
      if (r.set && !r.ok) out.push(RULES[k].what + ' ' + limits(RULES[k]) + ', not ' + show(RULES[k].at(p)) + '.');
    });
    if (!unset(p.firstElectrode) && p.firstElectrode !== 'P' && p.firstElectrode !== 'N') out.push('The first electrode must be P or N, not ' + show(p.firstElectrode) + '.');
    const layers = val(p, 'targetLayers'), electrodes = val(p, 'electrodeLayers');
    if (layers && electrodes > layers) out.push('There are ' + electrodes + ' electrode layers but only ' + count(layers, 'dielectric layer') + ' to put them on.');
    if (!unset(p.maskOrder)) {
      if (!Array.isArray(p.maskOrder)) out.push('The mask order must be a list.');
      else p.maskOrder.forEach((m, i) => {
        const which = 'Entry ' + (i + 1) + ' of the mask order';
        if (!isObj(m)) { out.push(which + ' is not a mask design.'); return; }
        if (typeof m.design !== 'string' || !m.design.trim()) out.push(which + ' has no design name.');
        if (typeof m.revision !== 'number' || !(m.revision >= 1) || Math.floor(m.revision) !== m.revision) out.push(which + ' needs a design revision, a whole number from 1, not ' + show(m.revision) + '.');
        if (!unset(m.polarity) && m.polarity !== 'P' && m.polarity !== 'N') out.push(which + ' has the polarity ' + show(m.polarity) + '. It must be P or N.');
        else if (!unset(m.polarity) && p.maskOrder.slice(0, i).some(o => isObj(o) && !unset(o.polarity) && same(o.design, m.design) && o.polarity !== m.polarity)) out.push(which + ' gives ' + show(m.design) + ' another polarity than an entry before it.');
      });
    }
    if (!unset(p.spots)) {
      if (!Array.isArray(p.spots)) out.push('The stamp spots must be a list.');
      else {
        const seen = {};
        p.spots.forEach((s, i) => {
          const fault = spotFault(s);
          if (fault) { out.push('Stamp spot ' + (i + 1) + ' ' + fault); return; }
          const at = fmt(s.x) + ', ' + fmt(s.y);
          if (seen[at]) out.push('Stamp spots ' + seen[at] + ' and ' + (i + 1) + ' are the same place (' + at + ').');
          else seen[at] = i + 1;
        });
      }
    }
    const each = part(p.purge).each;
    if (!unset(each) && each !== 'start' && each !== 'layer') out.push('The purge must be set to "start" or "layer", not ' + show(each) + '.');
    if (each === 'layer' && read(p, 'purgeMl').ok && !val(p, 'purgeMl')) out.push('The preset asks for a purge before every dose, but the purge volume is ' + (read(p, 'purgeMl').set ? '0.' : 'not set.'));
    const s = syringe(p);
    if (s.dose && s.mmPerMl && val(p, 'maxDoseMm') && s.dose * s.mmPerMl > val(p, 'maxDoseMm') + 1e-9) {
      out.push('One dose is ' + fmt(s.dose * s.mmPerMl) + ' mm of plunger. The sequencer refuses more than ' + fmt(val(p, 'maxDoseMm')) + ' mm (syrMaxDose).');
    }
    if (s.mmPerMl && val(p, 'maxPullMm') && val(p, 'pullMl') * s.mmPerMl > val(p, 'maxPullMm') + 1e-9) {
      out.push('The retract is ' + fmt(val(p, 'pullMl') * s.mmPerMl) + ' mm of plunger. The sequencer refuses more than ' + fmt(val(p, 'maxPullMm')) + ' mm (syrMaxRetract).');
    }
    return out;
  }

  // ---- parts of the plan ----
  function syringe(p) {
    const calMm = val(p, 'calMm'), calMl = read(p, 'calMl');
    return {
      // the machine doses what the sequencer says; the spec counts only when the sequencer has no volume
      dose: read(p, 'seqDose').set ? val(p, 'seqDose') : val(p, 'specDose'),
      mmPerMl: calMm && calMl.ok ? calMm / (calMl.v || 1) : null,      // no calMl counts as 1, as in the page
    };
  }
  function electrodeCount(p) {
    const own = read(p, 'electrodeLayers'), layers = val(p, 'targetLayers');
    return own.set ? own.v : (layers ? layers - 1 : null);
  }
  const orderOf = p => Array.isArray(p.maskOrder) ? p.maskOrder.filter(m => isObj(m) && !unset(m.design)) : [];
  // Why the library cannot be used, or ''
  function libraryFault(library) {
    if (library === null || library === undefined) return 'There is no mask library here.';
    if (!isObj(library) || !Array.isArray(library.Masks) || !Array.isArray(library.Designs)) return 'The mask library cannot be read.';
    if ((library.Format !== undefined && library.Format !== LIBRARY_FORMAT) ||
        (library.FormatVersion !== undefined && library.FormatVersion !== LIBRARY_VERSION)) return 'The mask library has a format that this page does not know.';
    return '';
  }
  const isOf = (record, m) => isObj(record) && same(record.Design, m.design) && record.Revision === m.revision;
  function libraryPolarity(m, library) {
    if (libraryFault(library)) return null;
    const r = library.Designs.find(d => isOf(d, m)) || library.Masks.find(k => isOf(k, m));
    return r && (r.Polarity === 'P' || r.Polarity === 'N') ? r.Polarity : null;
  }
  // Electrode layer k (from 1) of a preset: {layer, polarity, design, revision}. polarity is null when nothing tells it.
  function electrode(preset, k, library) {
    if (!isObj(preset) || !(k >= 1) || Math.floor(k) !== k) return null;
    const order = orderOf(preset);
    if (order.length) {
      const m = order[(k - 1) % order.length];
      return { layer: k, polarity: libraryPolarity(m, library) || (m.polarity === 'P' || m.polarity === 'N' ? m.polarity : null), design: m.design, revision: m.revision };
    }
    const first = preset.firstElectrode === 'N' ? 'N' : 'P';     // as the Run Log does
    return { layer: k, polarity: k % 2 === 1 ? first : (first === 'P' ? 'N' : 'P'), design: null, revision: null };
  }

  // How the devices spread over substrates; null when the preset does not say it.
  function spread(p, devices) {
    const perMask = val(p, 'devicesPerMask'), spots = Array.isArray(p.spots) ? p.spots.length : 0;
    if (!perMask || !spots || !devices) return null;
    const list = [];
    for (let left = devices; left > 0; left -= spots * perMask) list.push(Math.ceil(Math.min(left, spots * perMask) / perMask));
    const stamps = list.reduce((a, b) => a + b, 0);
    return { substrates: list.length, spots, devicesPerMask: perMask, stampsPerLayer: list, stampsPerLayerTotal: stamps,
             devicesMade: stamps * perMask, extraDevices: stamps * perMask - devices, emptySpots: list.length * spots - stamps };
  }

  // Where the cartridge stack is refilled. The substrates are made one after the other, and a refill is a full stack.
  // A refill between two substrates is named after the last electrode layer of the first one.
  function refills(stampsPerLayer, electrodeLayers, stack) {
    const out = [];
    let left = stack;
    stampsPerLayer.forEach((stamps, s) => {
      for (let k = 1; k <= electrodeLayers; k++) {
        if (stamps <= stack) {
          if (left < stamps) {
            out.push(k > 1 ? { substrate: s + 1, layer: k - 1, afterStamp: null } : { substrate: s, layer: electrodeLayers, afterStamp: null });
            left = stack;
          }
          left -= stamps;
          continue;
        }
        for (let n = 0; n < stamps; n++) {       // one layer is more than a full stack: a refill inside it cannot be avoided
          if (left === 0) {
            out.push(n ? { substrate: s + 1, layer: k, afterStamp: n } :
              k > 1 ? { substrate: s + 1, layer: k - 1, afterStamp: null } : { substrate: s, layer: electrodeLayers, afterStamp: null });
            left = stack;
          }
          left--;
        }
      }
    });
    return out;
  }

  // One way to purge. The first dose of a syringe follows the prime and the start purge; each later one follows
  // `between` mL. A dose is never split. The retract after a dose is ignored: it gives a little travel back.
  function doseOut(doses, dose, start, between, mmPerMl, strokeMm) {
    const list = [];
    let done = 0;
    while (done < doses) {
      let n = doses - done;
      if (mmPerMl && strokeMm) {
        const room = strokeMm - PLAY_MM - (start + dose) * mmPerMl;
        if (room < 0) return null;                                       // not even one dose fits
        n = Math.min(n, 1 + Math.floor(room / ((between + dose) * mmPerMl)));
      }
      const ml = round(start + n * dose + (n - 1) * between);
      list.push({ doses: n, ml, mm: mmPerMl ? round(ml * mmPerMl) : null });
      done += n;
    }
    return list;
  }

  function elastomer(p, machine, substrates) {
    const s = syringe(p), layers = val(p, 'targetLayers');
    if (!s.dose || !layers) return null;
    const purge = val(p, 'purgeMl') || 0, own = read(p, 'primeMl'), prime = (own.set ? own.v : val(p, 'pressMl')) || 0;
    const each = part(p.purge).each === 'start' || part(p.purge).each === 'layer' ? part(p.purge).each : null;
    const strokes = [toNumber(machine.strokeMm), val(p, 'strokeMm')].filter(v => v > 0);
    const strokeMm = strokes.length ? Math.min.apply(null, strokes) : null;     // the page refuses past its own stroke setting
    const doses = layers * (substrates || 1), pct = val(p, 'elastomerPct') || 0;
    const place = n => ({ substrate: Math.ceil(n / layers), layer: (n - 1) % layers + 1 });
    const ways = (each ? [each] : purge > 0 ? ['start', 'layer'] : ['start']).map(way => {
      const syringes = doseOut(doses, s.dose, prime + purge, way === 'layer' ? purge : 0, s.mmPerMl, strokeMm);
      if (!syringes) return { each: way, fits: false, syringes: [], changes: [], ml: null, prepareMl: null, mm: null };
      const ml = round(syringes.reduce((a, b) => a + b.ml, 0)), changes = [];
      syringes.slice(0, -1).reduce((n, y) => { changes.push(place(n + y.doses)); return n + y.doses; }, 0);
      return { each: way, fits: true, syringes, changes, ml, prepareMl: round(ml * (1 + pct / 100)), mm: s.mmPerMl ? round(ml * s.mmPerMl) : null };
    });
    return { each: each || (purge > 0 ? null : 'start'), doses, doseMl: s.dose, dosesMl: round(doses * s.dose), primeMl: prime, purgeMl: purge, marginPct: pct,
             substrates: substrates || null, strokeMm, mmPerMl: s.mmPerMl, ways };
  }

  // ---- masks ----
  // {status, why} of one mask record: 'loaded', 'notLoaded' or 'notUsable'. State, Place and Slot are read apart:
  // a retired mask can still lie in a slot.
  function maskStatus(m, frames, crowded, ids, polarity) {
    const why = [];
    if (unset(m.Id)) why.push('Its record has no ID.');
    else if (ids[m.Id] > 1) why.push('The records hold this ID more than once.');
    if (polarity && !unset(m.Polarity) && m.Polarity !== polarity) why.push('Its record says ' + m.Polarity + ', but the design is ' + polarity + '.');
    if (m.State !== 'printed') why.push(m.State === 'designed' ? 'It is not marked as printed.' : m.State === 'void' ? 'It is void: the print failed.' :
      m.State === 'retired' ? 'It is retired.' : 'Its state is not known.');
    if (frames && !frames.some(f => Array.isArray(f) && f[0] === m.FrameName && f[1] === m.FrameVersion)) why.push('Its frame (' + m.FrameName + ' version ' + m.FrameVersion + ') does not fit this machine.');
    if (m.Turned) why.push('It lies turned in its slot.');
    if (m.Place === 'library' && !unset(m.Slot) && crowded[String(m.Slot).toLowerCase()] > 1) why.push('The records show more than one mask in slot ' + m.Slot + '.');
    if (why.length) return { status: 'notUsable', why: why.join(' ') };
    if (m.Place !== 'library') return { status: 'notLoaded', why: m.Place === 'fork' ? 'It is on the fork.' : m.Place === 'head' ? 'It is on the head.' :
      m.Place === 'out' ? 'It is out of the machine.' : 'The records do not say where it is.' };
    if (unset(m.Slot)) return { status: 'notLoaded', why: 'Its slot is not recorded.' };
    // the library's service adds what only it can see, such as a slot that the machine does not have
    if (Array.isArray(m.NotUsable) ? m.NotUsable.length : m.NotUsable) return { status: 'notUsable', why: [].concat(m.NotUsable).join(' ') };
    return { status: 'loaded', why: '' };
  }

  const framesOf = (library, machine) => Array.isArray(machine.frames) ? machine.frames : !libraryFault(library) && Array.isArray(library.Frames) ? library.Frames : null;
  // What the run needs of each design and revision, and whether it is there. used: the electrode layers' entries, or the
  // whole mask order (counted false) when the number of electrode layers is not known.
  function masks(used, counted, stampsPerLayer, library, machine) {
    const needed = [];
    used.forEach(e => {
      if (e.design === null) return;
      let n = needed.find(x => same(x.design, e.design) && x.revision === e.revision);
      if (!n) { n = { design: e.design, revision: e.revision, polarity: e.polarity, layers: 0 }; needed.push(n); }
      n.layers++;
    });
    const fault = libraryFault(library), frames = framesOf(library, machine), crowded = Object.create(null), ids = Object.create(null);
    if (!fault) library.Masks.forEach(m => { if (isObj(m) && m.Place === 'library' && !unset(m.Slot)) { const k = String(m.Slot).toLowerCase(); crowded[k] = (crowded[k] || 0) + 1; } });
    if (!fault) library.Masks.forEach(m => { if (isObj(m) && !unset(m.Id)) ids[m.Id] = (ids[m.Id] || 0) + 1; });
    return needed.map(n => {
      const r = Object.assign(n, { layers: counted ? n.layers : null, stamps: !counted || stampsPerLayer === null ? null : n.layers * stampsPerLayer, status: 'notChecked', id: null, slot: null, spares: [], masks: [], text: '' });
      if (fault) { r.text = title(r) + ': not checked. ' + fault; return r; }
      r.masks = library.Masks.filter(m => isOf(m, r)).map(m => Object.assign({ id: unset(m.Id) ? 'A mask without ID' : m.Id, slot: unset(m.Slot) ? null : m.Slot, stampsSoFar: toNumber(m.Stamps) || 0 }, maskStatus(m, frames, crowded, ids, libraryPolarity(r, library))));
      const by = status => r.masks.filter(m => m.status === status).sort((a, b) => a.stampsSoFar - b.stampsSoFar || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
      const loaded = by('loaded'), away = by('notLoaded'), bad = by('notUsable');
      const say = list => list.map(m => m.id + ': ' + m.why).join(' ');
      if (loaded.length) {
        r.status = 'loaded'; r.id = loaded[0].id; r.slot = loaded[0].slot;
        r.spares = loaded.slice(1).map(m => ({ id: m.id, slot: m.slot, stampsSoFar: m.stampsSoFar }));
        r.text = title(r) + ': loaded, mask ' + r.id + ' in slot ' + r.slot + '.' +
          (r.spares.length ? ' Spare: ' + r.spares.map(m => m.id + ' in slot ' + m.slot).join(', ') + '.' : '');
      } else if (away.length) {
        r.status = 'notLoaded'; r.id = away[0].id;
        r.text = title(r) + ': made, but not loaded. ' + say(away);
      } else if (bad.length) {
        r.status = 'notUsable';
        r.text = title(r) + ': no usable mask. ' + say(bad);
      } else {
        r.status = 'notMade';
        r.text = title(r) + ': not made yet. ' + (library.Designs.some(d => isOf(d, r)) ? 'The design is in the library.' : 'The library does not know this design and revision.');
      }
      return r;
    });
  }

  // ---- the plan ----
  function plan(preset, devices, library, machine, confirmed) {
    const p = part(load(preset)), m = part(machine), yes = part(confirmed);
    const reasons = [], notSet = [], notices = [];
    const stop = (code, text) => reasons.push({ code, text });
    check(preset).forEach(text => stop('check', text));

    const asked = toNumber(devices), wanted = asked >= 1 && asked <= MAX_DEVICES && Math.floor(asked) === asked ? asked : null;
    if (!wanted) stop('devices', 'The number of devices must be a whole number from 1 to ' + MAX_DEVICES + ', not ' + show(devices) + '.');

    // substrates and stamps
    const layers = val(p, 'targetLayers'), electrodeLayers = electrodeCount(p);
    if (!read(p, 'targetLayers').set) { notSet.push('The number of dielectric layers'); stop('layers', 'The number of dielectric layers is not set, so there is nothing to plan.'); }
    if (!read(p, 'devicesPerMask').set) notSet.push('The number of devices per mask');
    if (unset(p.spots) || (Array.isArray(p.spots) && !p.spots.length)) notSet.push('The stamp spots');
    else if (Array.isArray(p.spots) && !p.spots.some(spotFault) && manyPlaces(p.spots)) notices.push('The sequencer cannot turn the chuck or change the press place between stamps. Do this by hand.');
    const stamps = spread(p, wanted), perMask = val(p, 'devicesPerMask');
    const stampsPerLayer = perMask && wanted ? Math.ceil(wanted / perMask) : null;      // over all substrates; does not need the spots

    // electrode order and masks
    const electrodes = [];
    for (let k = 1; k <= (electrodeLayers || 0); k++) electrodes.push(electrode(p, k, library));
    const order = orderOf(p);
    const entries = electrodeLayers === null ? order.map((o, i) => electrode(p, i + 1, library)) : electrodes;
    if (!order.length) notSet.push('The masks');
    if (electrodeLayers && order.length > electrodeLayers) notices.push('The mask order has ' + order.length + ' entries, but there are only ' + count(electrodeLayers, 'electrode layer') + '. The last ones are not used.');
    const twice = electrodes.find((e, i) => i && e.polarity && e.polarity === electrodes[i - 1].polarity);
    if (twice) notices.push('Electrode layers ' + (twice.layer - 1) + ' and ' + twice.layer + ' are both ' + twice.polarity + '. The dielectric between them will not be driven.');
    if (twice && seq(p)['enable.stamp'] === true && (seq(p).stampSide || 'alt') === 'alt') notices.push('The Stamp block of the sequencer settings alternates left and right, but the mask order does not alternate P and N.');
    if (order.length && electrodes.length && electrodes[0].polarity && (p.firstElectrode === 'P' || p.firstElectrode === 'N') && electrodes[0].polarity !== p.firstElectrode) {
      notices.push('The mask order starts with ' + electrodes[0].polarity + ', but the preset\'s first electrode is ' + p.firstElectrode + '. The mask order counts.');
    }
    const need = masks(entries, electrodeLayers !== null, stampsPerLayer, library, m);
    need.forEach(n => {
      if (!n.polarity) notSet.push('The polarity of ' + title(n));
      if (n.status !== 'loaded' && n.status !== 'notChecked') stop('mask', n.text);
      if (libraryFault(library)) return;
      const has = libraryPolarity(n, library);
      if (order.some(o => same(o.design, n.design) && o.revision === n.revision && !unset(o.polarity) && has && o.polarity !== has)) stop('polarity', title(n) + ' is ' + has + ' in the mask library, but the preset says the other polarity.');
      const newest = library.Designs.reduce((a, d) => isObj(d) && same(d.Design, n.design) && d.Revision > a ? d.Revision : a, n.revision);
      if (newest > n.revision) notices.push(n.design + ' has a newer revision, r' + newest + '. This preset keeps r' + n.revision + '.');
    });
    const unchecked = !need.length ? '' : libraryFault(library) || (framesOf(library, m) ? '' : 'The frames that fit this machine are not known here.');
    if (unchecked && yes.masks !== true) stop('masksNotChecked', unchecked + ' Check the masks by hand and confirm them.');

    if (need.length && !libraryFault(library)) {      // the state of the library's service also says when no mask may be moved
      if (!unset(library.Blocked)) stop('library', String(library.Blocked));
      const scan = part(library.Relearn).State;
      if (scan === 'running' || scan === 'stopping') stop('library', 'The machine is reading its masks again. Wait until that has ended.');
    }

    // filters
    const spares = read(p, 'spares'), f = part(p.filter), volumeMl = val(p, 'volumeMl');
    if (unset(f.cntBlend)) notSet.push('The CNT blend');
    if (unset(f.concentration)) notSet.push('The CNT concentration');
    if (!read(p, 'volumeMl').set) notSet.push('The volume per filter');
    if (!spares.set) notSet.push('The number of spare filters');
    let filters = null;
    if (stampsPerLayer && electrodeLayers !== null) {
      const used = electrodeLayers * stampsPerLayer, total = used + (spares.v || 0), size = toNumber(m.stackSize), known = size >= 1;
      const stack = known ? Math.floor(size) : null;
      filters = { used, spares: spares.v || 0, total, cntBlend: unset(f.cntBlend) ? null : f.cntBlend, concentration: unset(f.concentration) ? null : f.concentration,
                  volumeMl, cntMl: volumeMl ? round(total * volumeMl) : null, stackSize: stack, refills: known && stamps ? refills(stamps.stampsPerLayer, electrodeLayers, stack) : null };
      if (!filters.refills) notices.push('The refills of the cartridge stack are not worked out: ' + (known ? 'the stamp spots are not set.' : 'its size is not known here.'));
      const most = stamps ? Math.max.apply(null, stamps.stampsPerLayer) : 0;
      if (known && most > stack) notices.push('One electrode layer needs ' + most + ' filters, more than a full stack of ' + stack + '. The stack is refilled inside a layer.');
    }
    // without the devices per mask, one filter per electrode layer is the least that can be right
    const least = filters ? filters.total : (electrodeLayers || 0) + (spares.v || 0);
    if (electrodeLayers !== 0 && !(toNumber(yes.filters) >= Math.max(least, 1))) {
      stop('filters', filters ? 'Confirm that ' + count(filters.total, 'filter') + (filters.total === 1 ? ' is' : ' are') + ' ready.' :
        'The number of filters cannot be worked out' + (least ? '; it is at least ' + least : '') + '. Confirm how many are ready.');
    }

    // elastomer
    const e = elastomer(p, m, stamps && stamps.substrates);
    if (!syringe(p).dose) {
      notSet.push('The dose per layer');
      if (read(p, 'seqDose').ok && read(p, 'specDose').ok) stop('dose', 'The dose per layer is not set.');
    }
    if (!syringe(p).mmPerMl) notSet.push('The syringe calibration');
    if (!read(p, 'purgeMl').set) notSet.push('The purge volume');
    if (!read(p, 'primeMl').set) notSet.push('The volume to prime one syringe');
    if (!read(p, 'elastomerPct').set) notSet.push('The elastomer margin');
    let prepareMl = null;
    if (e) {
      if (!stamps) notices.push('The elastomer is for one substrate, because the number of substrates is not known.');
      if (e.ways.some(w => !w.fits)) stop('syringe', 'One dose with the prime and the purge does not fit in the syringe (' + fmt(e.strokeMm) + ' mm of travel).');
      else prepareMl = Math.max.apply(null, e.ways.map(w => w.prepareMl));
      if (!e.mmPerMl || !e.strokeMm) notices.push('Whether the elastomer fits in one syringe is not checked: the ' + (e.mmPerMl ? 'barrel stroke' : 'syringe calibration') + ' is not set. The prime and the purge are counted for one syringe.');
      else if (!(toNumber(m.strokeMm) > 0)) notices.push('The machine\'s own stroke is not known here. The barrel stroke of the preset counts (' + fmt(e.strokeMm) + ' mm).');
      if (Object.keys(seq(p)).length && !read(p, 'seqDose').set) notices.push('The sequencer settings have no dispense volume. The machine then doses what the page holds, not the preset\'s ' + fmt(e.doseMl) + ' mL.');
      if (e.each === null) {
        notSet.push('When to purge');
        notices.push('The preset does not say when to purge: once per syringe ("start") or before every dose ("layer"). Both volumes are shown. The drain test decides.');
      }
      if (!read(p, 'primeMl').set) notices.push(val(p, 'pressMl') === null ? 'The prime is counted as 0 mL, because its volume is not set.' :
        'The prime is counted as ' + fmt(e.primeMl) + ' mL per syringe, one press of the prime button. More presses need more elastomer.');
      if (!read(p, 'purgeMl').set) notices.push('The purge is counted as 0 mL, because its volume is not set.');
      const waitS = (val(p, 'cureS') || 0) + (val(p, 'spinS') || 0), idleS = val(p, 'idleS');
      if (e.each !== 'layer' && idleS && waitS > idleS) notices.push('Spin and cure take ' + fmt(waitS) + ' s, longer than the idle limit (' + fmt(idleS) + ' s), so the page advises a purge before every dose.');
      if (val(p, 'pullMl')) notices.push('The retract after each dose is not counted. A syringe lasts longer than the plan says.');
    }
    const have = toNumber(yes.elastomerMl);
    if (!(have > 0 && (prepareMl === null || have >= prepareMl))) {
      stop('elastomer', prepareMl === null ? 'The elastomer volume cannot be worked out. Confirm how much is ready.' : 'Confirm that ' + fmt(up(prepareMl)) + ' mL of elastomer is ready' + (stamps ? '.' : ' for every substrate. The number of substrates is not known.'));
    }

    // the specs beside the sequencer settings: the machine does what the sequencer says
    [['dose', 'mL', p.dispenseMl, seq(p).syrVol], ['spin speed', 'RPM', p.rpm, seq(p).seqSpinRPM], ['spin time', 's', p.holdS, seq(p).seqSpinDur], ['cure time', 's', p.cureS, seq(p).uvTime]].forEach(([what, unit, spec, does]) => {
      const a = toNumber(spec), b = toNumber(does);
      if (a > 0 && b > 0 && a !== b) notices.push('The preset\'s ' + what + ' is ' + fmt(a) + ' ' + unit + ', but its sequencer settings say ' + fmt(b) + ' ' + unit + '. The machine does what the sequencer says.');
    });

    const result = { preset: { name: p.name === undefined ? '' : p.name, revision: p.revision === undefined ? null : p.revision }, devices: wanted, layers, electrodeLayers, electrodes,
                     stamps, masks: need, filters, elastomer: e, prepareMl, notSet, notices, canStart: reasons.length === 0, reasons };
    result.lines = lines(result);
    return result;
  }

  // The plan as sentences, the same on every screen.
  function lines(r) {
    const out = [], s = r.stamps, f = r.filters, e = r.elastomer;
    const where = (c, what) => what + ' ' + c.layer + (s && s.substrates > 1 ? ' of substrate ' + c.substrate : '');
    if (s) {
      out.push(count(s.substrates, 'substrate') + ', ' + count(s.stampsPerLayerTotal, 'stamp') + ' per electrode layer' + (s.substrates > 1 ? ' over all of them' : '') + '.');
      if (s.extraDevices) out.push(count(s.extraDevices, 'device') + ' more than asked for.');
      if (s.emptySpots) out.push(count(s.emptySpots, 'stamp spot') + (s.emptySpots === 1 ? ' stays' : ' stay') + ' empty.');
    }
    r.masks.forEach(m => out.push('Mask ' + m.text));
    if (f) {
      out.push('Filters: ' + f.total + (f.spares ? ' (' + f.used + ' and ' + count(f.spares, 'spare') + ')' : '') + '.' + (f.cntMl ? ' CNT suspension: ' + fmt(up(f.cntMl)) + ' mL.' : ''));
      if (f.refills) out.push(f.refills.length ? 'Refill the cartridge stack after ' + f.refills.map(c => c.afterStamp === null ? where(c, 'electrode layer') : 'stamp ' + c.afterStamp + ' of ' + where(c, 'electrode layer')).join(', ') + '.' : 'One cartridge stack is enough.');
    }
    if (e) e.ways.filter(w => w.fits).forEach(w => {
      out.push('Elastomer' + (e.each === null ? (w.each === 'layer' ? ', with a purge before every dose' : ', with a purge once per syringe') : '') + ': prepare ' + fmt(up(w.prepareMl)) + ' mL. ' +
        (!e.strokeMm || !e.mmPerMl ? 'The number of syringes is not known.' : w.changes.length ? count(w.syringes.length, 'syringe') + ', change after ' + w.changes.map(c => where(c, 'layer')).join(', ') + '.' : 'One syringe is enough.'));
    });
    r.notSet.forEach(what => out.push(what + ': not set.'));
    return out;
  }

  return { FORMAT, FORMAT_VERSION, MAX_DEVICES, SUBSTRATE_MAX_MM, load, revise, freeze, check, spot, electrode, plan };
})();
