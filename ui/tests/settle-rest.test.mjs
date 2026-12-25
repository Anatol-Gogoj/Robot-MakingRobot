// Issue #616: the angle at rest after the return to the zero angle, in both UIs. The lines come from doIndexHome()
// (spincoater.cpp); tools/spincoater_host_test.py shows when it prints which.
//
//   node ui/tests/settle-rest.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// 1  The lines are the firmware's, and none of them reads as another token (gotcha 17).
// 2  An M752 step with one of the new WARN: lines still passes. The line is in the warning row with that verdict.
// 3  A spin with H1 ends as complete, and the Run Log takes HomeSettleErr, or leaves the cell empty when no angle was readable.
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', 'feature', 'spincoater.cpp'), 'utf8');

const ERR = deg => 'echo:SPIN DATA: HomeSettleErr=' + deg + ' deg';
// name, the lines between STATE:HOME_SETTLE and the verdict, HomeSettleErr, the text of the warning row, link dead
const ENDS = [
  ['rests on the zero', [ERR('0.05')], 0.05, ''],
  ['rests off the zero', [ERR('0.90'), 'echo:SPIN WARN: Chuck rests 0.90 deg from the zero angle (goal 0.18)'], 0.9, 'Chuck rests 0.90 deg'],
  ['not at rest yet', [ERR('0.07'), 'echo:SPIN WARN: Chuck not at rest yet, last read 0.07 deg from the zero angle'], 0.07, 'not at rest yet'],
  ['not readable', ['echo:SPIN WARN: Angle at rest not readable'], null, 'Angle at rest not readable'],
  // With the link already dead when the motor goes off, forceIdle() prints its ERR: first. The pages show that as an
  // error, as they did before #616, and the verdict that follows still counts.
  ['link dead', ['echo:SPIN ERR: Could not confirm ODrive IDLE -- axis may still be executing', 'echo:SPIN WARN: Angle at rest not readable'],
   null, 'Angle at rest not readable', true],
];
const TELEM = 'echo:SPIN TELEM: RPM=0.00 POS=3.25 DEG=0.90';

console.log('\n1  the firmware\'s texts');
ok('spincoater.cpp prints them', ['"echo:SPIN DATA: HomeSettleErr="', '"echo:SPIN WARN: Chuck rests "', '" deg from the zero angle (goal "',
   '"echo:SPIN WARN: Chuck not at rest yet, last read "', '" deg from the zero angle"', '"echo:SPIN WARN: Angle at rest not readable"']
   .every(t => src.split(t).length === 2));
{
  const at = t => src.indexOf(t);
  ok('in the order: angle, warning, TELEM, marker', at('DATA: HomeSettleErr=') < at('WARN: Chuck rests ')
     && at('WARN: Angle at rest') < at('"echo:SPIN TELEM: RPM=') && at('"echo:SPIN TELEM: RPM=') < at('"echo:SPIN OK: INDEX_COMPLETE'));
}

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE), TOUCH = /Touch/.test(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const phase = ev('globalThis.__phase = []'), toast = ev('globalThis.__toast = []'), wire = ev('globalThis.__wire = []');
  ev('{ const f = spinSetPhase; spinSetPhase = (s, t) => { globalThis.__phase.push([s, t]); return f(s, t); }; }');
  ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
  ev('isConnected = true; useWS = false; writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
  const rx = l => ev('processLine')(l);
  const log = ev('rmrLog');
  log.createDevice({ id: 'T-616', material: 'x', thicknessUm: 70, targetLayers: 9, rpm: 1000, holdS: 50, cureS: 5, dispenseMl: 0.05, firstElectrode: 'P', electrodeNote: '' });
  log.setLogging(true);

  for (const [name, lines, deg, row, dead] of ENDS) {
    console.log('\n   ' + name);
    const shown = () => el('spinWarn').textContent;
    const rowOk = () => row ? shown().includes(row) && !el('spinWarn').hidden : shown() === '';

    // 2  M752 as a sequencer step
    ev('okLedgerReset')(); ev('seqBegin')();
    wire.length = phase.length = toast.length = 0;
    const s = { done: false, err: null };
    ev('seqIndexHome')('Test', '').then(() => { s.done = true; }, e => { s.err = e.message; });
    await sleep(2);
    ['STATE:HOMING', 'STATE:INDEX_SEARCH_ACTIVE', 'STATE:HOME_SETTLE'].forEach(t => rx('echo:SPIN ' + t));
    const before = phase.length;
    lines.forEach(rx); if (!dead) rx(TELEM);
    if (dead) ok('the ERR: shows as an error', phase.slice(before).some(p => p[0] === 'error'), phase.slice(before));
    else ok('no line of it changes the verdict on screen', phase.length === before, phase.slice(before));
    rx('echo:SPIN OK: INDEX_COMPLETE'); rx('ok');
    await sleep(2);
    ok('the M752 step passes', wire.at(-1) === 'M752' && s.done && !s.err, [wire, s]);
    ok('it ends as done, not as an error', phase.at(-1)[1] === 'Index search done' && (dead || !phase.some(p => p[0] === 'error')), phase);
    ok(row ? 'the warning row shows it' : 'the warning row stays empty', rowOk(), shown());
    if (TOUCH && row) ok('a warn toast', toast.some(([k, t]) => k === 'warn' && t.includes(row)), toast);
    if (!dead) ok('no error toast', !toast.some(([k]) => k === 'error'), toast);
    ev('seqEnd')('');

    // 3  M750 with H1, captured by the Run Log
    log.event('spin.start', { rpm: 1000, dur: 10, rise: 3, sink: 3, home: 1 });
    phase.length = 0;
    ['STATE:CONNECTING', 'STATE:MEASURING', 'DATA: MeanRPM=1009.88', 'DATA: StdDevRPM=4.47', 'DATA: Samples=99', 'STATE:STOPPED', 'STATE:HOMING',
     'STATE:INDEX_SEARCH_ACTIVE', 'STATE:HOME_SETTLE'].forEach(t => rx('echo:SPIN ' + t));
    lines.forEach(rx); if (!dead) rx(TELEM); rx('echo:SPIN OK: INDEX_COMPLETE');
    ok('the Run Log still waits for the cycle\'s end', !!log.capture);
    rx('echo:SPIN OK: CYCLE_COMPLETE');
    log.event('spin.done', { aborted: false, fault: null });
    const spin = log.device.rows.at(-1).spin;
    ok('the cycle reads as complete', phase.at(-1)[1] === 'Cycle complete', phase);
    ok('the Run Log calls the spin ok', spin.result === 'ok', spin);
    ok(deg === null ? 'and leaves HomeSettleErr empty' : 'and takes HomeSettleErr', (spin.homeSettleErr == null ? null : spin.homeSettleErr) === deg, spin.homeSettleErr);
    if (row) ok('its journal has the warning', JSON.stringify(log.device).includes(row));
    ok(row ? 'the row keeps the warning' : 'the row stays empty', rowOk(), shown());
    log.mark('press');   // closes the layer, so the next one starts with empty cells
  }
}
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
