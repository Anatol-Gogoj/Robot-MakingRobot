// Issue #398: the pages' override fields (M92, M203, M201) against the firmware.
//
// The Z steps/mm field held 1280 where the firmware has 320, so one press of Apply M92 made every Z move four times too
// long, and the cartridge tower's acceleration started at 150 where the firmware has 50. A steps/mm field now has no
// default at all, and every other default must equal Configuration.h, which this reads.
//
//   node ui/tests/override-defaults.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const flush = () => new Promise(r => setTimeout(r, 0));
const cfg = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'Configuration.h'), 'utf8');
const AXES = ['X', 'Y', 'Z', 'A', 'B', 'C', 'U'];   // Marlin's X Y Z I J K U
const fw = name => {
  const m = new RegExp('^[ \\t]*#define[ \\t]+' + name + '[ \\t]+\\{([^}]*)\\}', 'm').exec(cfg), v = m ? m[1].split(',').map(Number) : [];
  return v.length === 7 && v.every(x => x > 0) ? Object.fromEntries(AXES.map((a, i) => [a, v[i]])) : null;
};
const STEPS = fw('DEFAULT_AXIS_STEPS_PER_UNIT'), FEED = fw('DEFAULT_MAX_FEEDRATE'), ACCEL = fw('DEFAULT_MAX_ACCELERATION');
ok('Configuration.h gives seven values for each of the three', STEPS && FEED && ACCEL, [STEPS, FEED, ACCEL]);
const ID = { X: 'X', Y: 'Y', Z: 'Z', A: 'A', B: 'B', C: 'E' };   // the C fields keep the old E ids

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const html = readFileSync(FILE, 'utf8');
  const { ev, el } = loadUI(FILE);
  const TOUCH = /Touch/.test(FILE);
  const attr = (id, a) => { const t = new RegExp('<input\\b[^>]*\\bid="' + id + '"[^>]*>').exec(html), m = t && new RegExp('\\b' + a + '="([^"]*)"').exec(t[0]); return t ? (m ? m[1] : null) : undefined; };
  const span = id => { const m = new RegExp('id="' + id + '">([^<]*)<').exec(html); return m ? m[1] : undefined; };
  const accKinds = TOUCH ? ['accel'] : ['acc', 'accel'];

  for (const [a, id] of Object.entries(ID)) {
    ok(`${a}: the steps/mm field starts empty and says whose value holds`, attr('steps' + id, 'value') === '' && attr('steps' + id, 'placeholder') === 'firmware', [attr('steps' + id, 'value'), attr('steps' + id, 'placeholder')]);
    ok(`${a}: the max feedrate default is the firmware's ${FEED[a]}`, Number(attr('fr' + id, 'value')) === FEED[a], attr('fr' + id, 'value'));
    for (const k of accKinds) ok(`${a}: the ${k}${id} default is the firmware's ${ACCEL[a]}`, Number(attr(k + id, 'value')) === ACCEL[a], attr(k + id, 'value'));
    ok(`${a}: the number beside the acceleration slider too, and the slider can show it`, Number(span('accel' + id + 'Val')) === ACCEL[a] && (ACCEL[a] - attr('accel' + id, 'min')) % attr('accel' + id, 'step') === 0, [span('accel' + id + 'Val'), attr('accel' + id, 'min'), attr('accel' + id, 'step')]);
  }

  const wire = ev('globalThis.__wire = []'), logs = ev('globalThis.__logs = []');
  ev('writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
  ev('isConnected = true; useWS = false; showToast = (t) => { globalThis.__logs.push(String(t)); }; logErr = m => { globalThis.__logs.push(String(m)); }');
  const fields = k => Object.values(ID).map(id => String(el(k + id).value));

  ev('applySteps')(); await flush();
  ok('Apply M92 with every field empty sends nothing and says to press Steps/mm first', wire.length === 0 && logs.some(l => /every field is empty.*Steps\/mm/i.test(l)) && !logs.some(l => /updated/.test(l)), [wire, logs]);

  const line = (code, v) => `${code} ` + AXES.map(a => a + v[a].toFixed(2)).join(' ');   // M92.cpp / M200-M205.cpp, two decimals
  const rep = v => Object.keys(ID).map(a => String(Number(v[a].toFixed(2))));
  ok('the page has a Steps/mm button, which sends a bare M92', /onclick="sendCmd\('M92'\)">Steps\/mm</.test(html));
  for (const [form, pre] of [["a bare M92's report", ''], ["M503's report", 'echo:  ']]) {
    for (const id of Object.values(ID)) for (const k of ['steps', 'fr', ...accKinds]) el(k + id).value = '';
    ev('processLine')(pre + line('M92', STEPS));
    ok(`${form} fills the six steps/mm fields and nothing else`, same(fields('steps'), rep(STEPS)) && fields('fr').every(v => v === ''), [fields('steps'), fields('fr')]);
    ev('processLine')(pre + line('M203', FEED)); ev('processLine')(pre + line('M201', ACCEL));
    ok(`...M203 and M201 in the same form fill theirs`, same(fields('fr'), rep(FEED)) && accKinds.every(k => same(fields(k), rep(ACCEL))) && Object.values(ID).every(id => String(el('accel' + id + 'Val').textContent) === el('accel' + id).value.toString()), [fields('fr'), fields('accel')]);
  }
  ev('applySteps')(); await flush();
  ok('Apply M92 then sends the reported values: Z320', /^M92 /.test(wire.at(-1)) && /X57\.14\b/.test(wire.at(-1)) && /Z320\b/.test(wire.at(-1)) && /A666\.67\b/.test(wire.at(-1)), wire);
  for (const id of Object.values(ID)) el('steps' + id).value = '';
  el('stepsZ').value = '321';
  ev('applySteps')(); await flush();
  ok('one filled field goes out alone', wire.at(-1) === 'M92 Z321', wire.at(-1));
  for (const l of ['echo:Unknown command: "M92 X1"', '>> M92 Z5', 'echo:; Steps per unit:', 'M920 Z5', 'M92 Z5 (mm)']) ev('processLine')(l);
  ok('no other line touches the fields', el('stepsZ').value === '321' && el('stepsX').value === '', [el('stepsX').value, el('stepsZ').value]);
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
