// Issue #595: how long argon flows before the UV lamp comes on.
//
// The lead started at 5 s, while one filling of the bowl under the lid takes about 40 s at 5 L/min, so the film cured
// mostly in air. The default is now three fillings, 120 s. A shorter lead than one filling only warns, because the
// operator may want it; a lead outside the field's range is refused, because numv() ignores an input's min and max.
//
//   node ui/tests/argon-lead.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { readFileSync } from 'fs';
import { loadUI, insideHold } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const LAMP_ON = 'M42 P4 S1', LAMP_OFF = 'M42 P4 S0', OPEN = 'M42 P42 S1', CLOSE = 'M42 P42 S0';

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const html = readFileSync(FILE, 'utf8').replace(/\r\n/g, '\n');
  const { ev, el } = loadUI(FILE);
  const wire = ev('globalThis.__wire = []'), errs = ev('globalThis.__errs = []');
  ev('writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }');
  ev('isConnected = true; useWS = false; showToast = () => {}; homeQuery = () => {}; homeAllToggle = () => {}; { const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }');
  let answered = 0;
  const marlin = setInterval(() => { while (answered < wire.length) { answered++; ev('processLine')('ok'); } }, 1);
  const warn = () => (el('uvArgonLeadWarn').hidden ? null : el('uvArgonLeadWarn').textContent);
  const said = () => errs.filter(e => /less than one filling/.test(e));
  const set = (lead, ticked = true, lag = 3) => { el('uvArgon').checked = ticked; el('uvArgonLead').value = String(lead); el('uvArgonLag').value = String(lag); errs.length = 0; ev('uvArgonPreview')(); };
  async function runBlock(how = () => ev('seqRunBlock')('uv')) {
    wire.length = 0; answered = 0; errs.length = 0; ev('okLedgerReset')(); ev('seqSetHomed')(true, 'test');
    how();
    for (let i = 0; i < 1000 && ev('seqRunning'); i++) await sleep(5);
    await sleep(10);
    return insideHold([...wire]);
  }
  el('uvTime').value = '0.1'; el('uvLid').checked = false; if (el('uvSpinHome')) el('uvSpinHome').checked = false;

  const field = (/<input\b[^>]*\bid="uvArgonLead"[^>]*>/.exec(html) || [''])[0];
  ok('the default lead is 120 s, from -600 to 600', /value="120"/.test(field) && /min="-600"/.test(field) && /max="600"/.test(field), field);
  ok('it is three fillings of 3.2 L at 5 L/min, each rounded up to 40 s',
     same(ev('[ARGON_BOWL_L, ARGON_FLOW_LPM, ARGON_FILLS, ARGON_FILL_S, ARGON_LEAD_S, ARGON_LEAD_MAX_S]'), [3.2, 5, 3, 40, 120, 600]));
  ok('the hint says how it comes about', html.includes('About three fillings of the bowl: 120 s at 5 L/min, 300 s at 2 L/min. Negative = open after UV turns on.'));
  ok('argon starts unticked, and closes 3 s after the lamp', !/id="uvArgon"[^>]*\bchecked/.test(html) && /id="uvArgonLag" value="3"/.test(html));

  set(5, false);
  ok('5 s with argon unticked: no warning', warn() === null, warn());
  set(5);
  ok('5 s with argon ticked: the warning under the field, while typing', warn() === 'Argon lead 5 s is less than one filling of the bowl (about 40 s at 5 L/min): the film cures partly in air.', warn());
  ev('uvArgonToggle')();
  ok('...and in the console on the tick', said().length === 1, errs);
  set(5); ev('rmrLogHost.seqRefresh')();
  ok('...and after a preset is applied', said().length === 1 && warn() !== null, errs);
  for (const [lead, w] of [[39.5, true], [40, false], [120, false], [0, true], [-2, true]]) { set(lead); ev('uvArgonToggle')(); ok(`${lead} s ${w ? 'warns' : 'does not warn'}`, (warn() !== null) === w && (said().length === 1) === w, [warn(), errs]); }

  set(0.1, true, 0.1);
  { const c = await runBlock(); ok('a short lead still runs, with one console warning', same(c, [LAMP_OFF, OPEN, LAMP_ON, LAMP_OFF, CLOSE]) && said().length === 1, [c, errs]); }
  set(-0.1, true, 0.4); el('uvTime').value = '0.3';
  { const c = await runBlock(); ok('a negative lead opens the valve after the lamp', same(c, [LAMP_OFF, LAMP_ON, OPEN, LAMP_OFF, CLOSE]), c); }
  el('uvTime').value = '0.1';
  ev('seqIsEnabled = id => id === "uv"');
  for (const lead of [600.5, -601]) {
    set(lead, true, 700);
    ok(`${lead} s: the timeline names the range`, /outside -600 to 600 s/.test(el('uvArgonPreview').textContent), el('uvArgonPreview').textContent);
    let c = await runBlock();
    ok(`${lead} s: the block refuses it before the lamp or the valve`, c.length === 0 && errs.some(e => /outside -600 to 600 s/.test(e)), [c, errs]);
    c = await runBlock(() => ev('seqRunAll')());
    ok(`${lead} s: Run All does not start`, wire.length === 0 && errs.some(e => /Run All blocked: .*outside -600 to 600 s/.test(e)), [wire, errs]);
    set(lead, false); ok(`${lead} s with argon unticked does not matter`, ev('uvArgonLeadBlock')(ev('uvArgonPlan')()) === null);
  }
  for (const lead of [600, -600]) { set(lead, true, 700); ok(`${lead} s is accepted`, ev('uvArgonLeadBlock')(ev('uvArgonPlan')()) === null); }
  clearInterval(marlin);
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
