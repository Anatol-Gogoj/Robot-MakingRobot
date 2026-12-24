// Drives the Stamp block in either UI. Since #394 the filter feeder is retired: A is the cartridge
// tower, which moves only after G28 A and a stack count (M758 A, #393), so the Stamp block sends no A
// word at all, and the stack-height field, the feeder feed and the feeder jog are gone from the page
// and from the Run Log's sequencer snapshot. The pick / transit / press / dispose cycle is unchanged:
// the gripper opens only after an M400 with the arm over the pick, the alternating side flips per
// pick, and the lift-Z guard refuses a post-press lift at or below the press / approach depth before
// anything is sent.
import { readFileSync } from 'fs';
import { loadUI } from './harness.mjs';

const FILE = process.argv[2];
const { ev, el, document } = loadUI(FILE);
const html = readFileSync(FILE, 'utf8');
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));

console.log(`\n=== ${FILE.split(/[\/]/).pop()} ===`);
if (ev('typeof showToast') === 'function') ev('showToast = () => {}');
ev('isConnected = true');
ev('lidLastDeg = 30');   // the block needs a lid commanded open (#568)
ev('globalThis.__sent = []');
ev(`writer = { write: async (b) => { const c = new TextDecoder().decode(b).trim(); globalThis.__sent.push(c);
  if (c === 'M114') processLine('X:0.00 Y:0.00 Z:0.00 A:0.00 B:0.00 C:0.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0'); } }`);   // the block asks where the head is (#568)
const sent = ev('__sent');

// drive an async block: feed one 'ok' per pending command until it settles (the dispose step has a fixed 500 ms browser-side sleep)
async function drive(fnName, ...args) {
  sent.length = 0;
  let done = false, err = null;
  ev(fnName)(...args).then(() => { done = true; }, e => { done = true; err = e; });
  for (let i = 0; i < 800 && !done; i++) { await sleep(5); ev('processLine')('ok'); }
  await sleep(5);
  return { done, err, cmds: [...sent] };
}
const setSide = v => { document.querySelector('input[name="stampSide"][value="' + v + '"]').checked = true; };
const aWords = cmds => cmds.filter(c => /^G[01]\b.*\bA-?\d/.test(c));

// no dwells, so a run settles inside the drive budget
el('stampGrabDelay').value = '0'; el('stampHold').value = '0';

// 0 -- the retired feeder controls are gone (#394)
for (const id of ['stampStack', 'stAF', 'feedJogMm', 'feedJogFeed'])
  ok(`no #${id} input on the page`, !new RegExp('id="' + id + '"').test(html));
ok('no feederJog helper', ev('typeof feederJog') === 'undefined' && !/feederJog/.test(html));
ok('no once-per-pair feed counter (stampAltPick)', ev('typeof stampAltPick') === 'undefined');
ok("the Run Log's sequencer ids hold no retired input", !/'stampStack'|'stAF'/.test(html));

// 1 -- defaults
ok('the field says that it serves both directions, and the block names #583 and #572', /Z for the Y move under the syringe, in and out/.test(html) && /Do not run this block on the machine until[^<]*#583[^<]*#572/.test(html));
ok('defaults: press Z167, approach Z150, lift Z75, alternating',
   el('stampForce').value == 167 && el('stApproachZ').value == 150 && el('stampLiftZ').value == 75 && document.querySelector('input[name="stampSide"]:checked').value === 'alt',
   [el('stampForce').value, el('stApproachZ').value, el('stampLiftZ').value]);

// 2 -- left only: exact order, no A move
setSide('left');
{
  const r = await drive('runStampBlock');
  ok('left-only run completed', r.done && !r.err, r.err && r.err.message);
  const head = ['M756', 'G90', 'M114', 'G1 Z0 F3000', 'M400', 'G1 B0 F' + el('syrPosFeed').value, 'G1 X607 F24000', 'G1 Y143 F24000', 'M400', 'M280 P0 S170',
                'M400', 'G1 Z41 F3000', 'M400', 'M280 P0 S90',
                'G1 Z0 F3000', 'G1 Y0 F24000', 'G1 X111 F24000', 'G1 Z75.000 F3000', 'G1 Y23 F24000', 'G1 Z150 F3000', 'G1 Z167 F300', 'M400',
                'G90', 'G1 Z75.000 F3000', 'G1 Y0 F24000', 'G1 Z0 F3000'];
  ok('exact order through the retreat: travel · M400 · open · descend · grab · to X with Y at the rear · down to Z75 · Y in · press · the same way out',
     JSON.stringify(r.cmds.slice(0, head.length)) === JSON.stringify(head), r.cmds);
  const tail = r.cmds.slice(head.length);
  ok('dispose tail: X to the bin · down · M400 · open · up',
     JSON.stringify(tail) === JSON.stringify(['G1 X674 F24000', 'G1 Z15 F3000', 'M400', 'M280 P0 S170', 'G1 Z0 F3000']), tail);
  ok('no A word and no relative mode in the cycle', aWords(r.cmds).length === 0 && !r.cmds.includes('G91'), r.cmds);
  const iOpen = r.cmds.indexOf('M280 P0 S170');
  ok('the gripper opens only after the arm is over the pick, with an M400 first',
     iOpen === r.cmds.indexOf('G1 Y143 F24000') + 2 && r.cmds[iOpen - 1] === 'M400', r.cmds.slice(0, 8));
}

// 3 -- right only: the right pick point
setSide('right');
{
  const r = await drive('runStampBlock');
  ok('right-only picks at the right stack, no A move',
     r.done && !r.err && r.cmds.includes('G1 X747 F24000') && r.cmds.includes('G1 Z43 F3000') && aWords(r.cmds).length === 0,
     r.err ? r.err.message : r.cmds.slice(0, 12));
  const chuck = ['G1 Z0 F3000', 'G1 Y0 F24000', 'G1 X111 F24000', 'G1 Z75.000 F3000', 'G1 Y23 F24000', 'G1 Z150 F3000', 'G1 Z167 F300', 'M400',
                 'G90', 'G1 Z75.000 F3000', 'G1 Y0 F24000', 'G1 Z0 F3000', 'G1 X674 F24000'];
  const at = r.cmds.indexOf('M280 P0 S90') + 1;
  ok('...and goes to the chuck and back under the syringe by the same path (#539)', JSON.stringify(r.cmds.slice(at, at + chuck.length)) === JSON.stringify(chuck), r.cmds.slice(at));
}
// the rear end is the page's own Y limit (30 with #542), and a changed Z serves both directions
{
  ev('KEEPOUT.limits.Y[0] = 30'); el('stampLiftZ').value = '80';
  const r = await drive('runStampBlock');
  ev('KEEPOUT.limits.Y[0] = 0'); el('stampLiftZ').value = '75';
  const ys = r.cmds.filter(c => /^G1 (Y|Z80)/.test(c));
  ok('rear end Y30 and Z80: used on the way in and out, no fixed Y0', JSON.stringify(ys) === JSON.stringify(['G1 Y143 F24000', 'G1 Y30 F24000', 'G1 Z80.000 F3000', 'G1 Y23 F24000', 'G1 Z80.000 F3000', 'G1 Y30 F24000']), ys);
}

// 4 -- alternating: L, R, L, R, and never an A move
setSide('alt');
ev('stampAltNext = "left"');
{
  const xs = [];
  for (let i = 0; i < 4; i++) {
    const r = await drive('runStampBlock');
    xs.push(r.cmds.includes('G1 X607 F24000') ? 'L' : r.cmds.includes('G1 X747 F24000') ? 'R' : '?');
    if (aWords(r.cmds).length) xs.push('A!');
  }
  ok('alternating picks L R L R with no A move', xs.join('') === 'LRLR', xs);
  ok('next-pick indicator is back to Left', el('stampNext').textContent === 'Left', el('stampNext').textContent);
}

// 5 -- the lift-Z guard refuses before anything is sent (numv ignores the input's max)
const altBefore = ev('stampAltNext');
el('stampLiftZ').value = '175';   // a typo for 75: at or below the press it would drive Z deeper at the fast feed
{
  const r = await drive('runStampBlock');
  ok('lift Z below the press is refused with nothing sent, and the message names both directions', r.err && /Z for the Y move under the syringe.*press Z.*in to the chuck and out again/.test(r.err.message) && r.cmds.length === 0, [r.err && r.err.message, r.cmds]);
  ok('a refused run does not consume the alternating side', ev('stampAltNext') === altBefore, ev('stampAltNext'));
}
el('stampLiftZ').value = '167';   // equal to the press depth
{ const r = await drive('runStampBlock'); ok('lift Z equal to the press is refused', r.err && /press Z/.test(r.err.message) && r.cmds.length === 0, r.err && r.err.message); }
el('stampLiftZ').value = '150';   // equal to the approach
{ const r = await drive('runStampBlock'); ok('lift Z equal to the approach is refused', r.err && /approach Z/.test(r.err.message) && r.cmds.length === 0, r.err && r.err.message); }
for (const v of ['0', '-5']) {   // at or above the safe Z: Y would go forward at the height of the raised syringe
  el('stampLiftZ').value = v;
  const r = await drive('runStampBlock');
  ok(`Z ${v} for the Y move is refused with nothing sent`, r.err && /is not below the safe Z/.test(r.err.message) && r.cmds.length === 0, [r.err && r.err.message, r.cmds]);
}
el('stampLiftZ').value = '149';
setSide('left');
{ const r = await drive('runStampBlock'); ok('lift Z just above the approach runs and lifts to it', r.done && !r.err && r.cmds.includes('G1 Z149.000 F3000'), r.err ? r.err.message : r.cmds); }
el('stampLiftZ').value = '75';

// 6 -- the manual A jog is the cartridge tower, its feed capped at 20 mm/s
ok('the A jog feed slider tops out at 1200 mm/min (20 mm/s)', /id="aFeed"[^>]*max="1200"/.test(html) && !/id="aFeed"[^>]*max="2000"/.test(html));
ok('the A axis is labelled the cartridge tower', /Cart(\.|ridge) tower/.test(html) && !/Filter Feed|A \(Filter\)|>Filter<\/span>/.test(html));

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
