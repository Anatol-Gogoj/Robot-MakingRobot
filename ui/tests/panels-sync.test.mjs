// The shared panels (issues #564 and #566) have one source: ui/src/panels.css, panels.js and run_plan.js. This check fails when a page
// carries anything else (run `python tools/sync_panels.py` to fix), when a page lost its glue, and when a page or the
// source breaks one of the rules that only the text shows.
import { readFileSync } from 'fs';
import { dirname, join } from 'path';

const [CONTROLLER, TOUCH] = process.argv.slice(2);
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const read = f => readFileSync(f, 'utf8').replace(/\r\n/g, '\n');   // each page keeps its own line endings
const src = join(dirname(CONTROLLER), 'src');
const css = read(join(src, 'panels.css')).trim(), js = read(join(src, 'panels.js')).trim(), plan = read(join(src, 'run_plan.js')).trim();
const PLAN = /<!-- RMR-RUNPLAN:BEGIN -->[\s\S]*?<!-- RMR-RUNPLAN:END -->/g;
const BLOCK = /<!-- RMR-PANELS:BEGIN -->[\s\S]*?<!-- RMR-PANELS:END -->/g;

for (const [name, html, tabs] of [
  ['Controller', read(CONTROLLER), /switchTab\('runlog'\)">Run Log<\/button>\s*<button class="tab-btn" id="tabbtn-plan" onclick="switchTab\('plan'\)">Plan<\/button>\s*<button class="tab-btn" id="tabbtn-masks" onclick="switchTab\('masks'\)">Masks<\/button>/],
  ['Touch', read(TOUCH), /switchTab\('jog'\)">Jog<\/button>\s*<button class="tab-btn" onclick="switchTab\('plan'\)">Plan<\/button>\s*<button class="tab-btn" onclick="switchTab\('masks'\)">Masks<\/button>/]]) {
  const blocks = html.match(BLOCK) || [], b = blocks[0] || '', count = re => (html.match(re) || []).length;
  ok(`${name}: exactly one RMR-PANELS block`, blocks.length === 1, blocks.length);
  ok(`${name}: it carries ui/src/panels.css`, b.includes('<style>\n' + css + '\n</style>'));
  ok(`${name}: it carries ui/src/panels.js`, b.includes('<script>\n' + js + '\n</script>'));
  const rest = b.replace(css, () => '').replace(js, () => '').replace(/<!--[^>]*-->/g, '').replace(/\s+/g, '');
  ok(`${name}: nothing else is in it`, rest === '<style></style><divid="pnDialog"></div><script></script>', rest.slice(0, 200));
  ok(`${name}: the block comes after the host object`, html.indexOf('window.rmrPanelsHost = {') > 0 && html.indexOf('window.rmrPanelsHost = {') < html.indexOf('<!-- RMR-PANELS:BEGIN -->'));
  ok(`${name}: one host, one #pnMasks, one #pnPlan, one #pnDialog`, count(/window\.rmrPanelsHost = \{/g) === 1 && count(/id="pnMasks"/g) === 1 && count(/id="pnPlan"/g) === 1 && count(/id="pnDialog"/g) === 1);
  // run_plan.js has a block of its own in front of the Run Log, which draws an open device while the page loads.
  const plans = html.match(PLAN) || [], p = plans[0] || '';
  ok(`${name}: exactly one RMR-RUNPLAN block, in front of the Run Log`, plans.length === 1 && html.indexOf('<!-- RMR-RUNPLAN:BEGIN -->') < html.indexOf('<!-- RMR-RUNLOG:BEGIN -->'), plans.length);
  ok(`${name}: it carries ui/src/run_plan.js and nothing else`, p.includes('<script>\n' + plan + '\n</script>') && p.replace(plan, () => '').replace(/<!--[^>]*-->/g, '').replace(/\s+/g, '') === '<script></script>');
  ok(`${name}: the Plan and the Masks tab`, tabs.test(html) && /id="tab-plan" class="tab-page"|class="tab-page" id="tab-plan"/.test(html) && /id="tab-masks" class="tab-page"|class="tab-page" id="tab-masks"/.test(html));
  ok(`${name}: the page calls the panels only inside a try`, count(/rmrPanels[.[]/g) - (b.match(/rmrPanels[.[]/g) || []).length === 1 && /function panelsCall\(name, \.\.\.args\) \{ try \{/.test(html));
  // A page's own style for a bare class or element name would reach into the panels.
  const own = (html.slice(0, html.indexOf('<!-- RMR-PANELS:BEGIN -->')).match(/<style>[\s\S]*?<\/style>/g) || []).join('\n').replace(/\/\*[\s\S]*?\*\//g, '');
  const used = new Set([...js.matchAll(/class="([^"]*)"/g)].flatMap(m => m[1].match(/[a-zA-Z][\w-]*/g) || []).concat([...css.matchAll(/\.([a-zA-Z][\w-]*)/g)].map(m => m[1])).filter(c => !['toast', 'tab-content', 'pn-open'].includes(c)));
  const clash = [...own.matchAll(/(?:^|[{},])\s*\.([\w-]+)(?:[:[][^{},]*)?\s*(?=[,{])/gm)].map(m => m[1]).filter(c => used.has(c));
  ok(`${name}: no style of the page reaches a class of the panels`, !clash.length, clash);
  const header = +(/^\s*(?:\.top-bar|header)\s*\{[^}]*z-index:\s*(\d+)/m.exec(html) || [])[1];
  if (name === 'Touch') ok('Touch: the header stands above the dialogs', header > 25 || /body\.pn-open header \{[^}]*z-index: 30/.test(b), header);
}

ok('the header is sticky while a panel is open, above the dialogs', /body\.pn-open header \{ position: sticky; top: 0; z-index: 30; \}/.test(css) && /\.pn-over \{ position: fixed; inset: var\(--pn-head, 64px\) 0 0;[^}]*z-index: 25;/.test(css));
const colors = css.replace(/\/\*[\s\S]*?\*\//g, '').match(/#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/gi);
ok('the styles name no color of their own', !colors, colors);
const code = js.split('\n').filter(l => !l.trim().startsWith('//')).join('\n');
ok('the module has no way to the serial port', !/sendCmd|writer|\bws\b|serial\.|M112|G1 |G28/.test(code), code.match(/sendCmd|writer|\bws\b|serial\.|M112|G1 |G28/g));
ok('the module does not handle Escape', !/Escape/.test(code));
ok('the module names no slot, rack or frame', !/['"][A-F]\d{1,2}['"]|[Rr]ack [A-Z0-9]\b/.test(code), code.match(/['"][A-F]\d{1,2}['"]/g));
ok('the module holds no number of the machine and no second substrate size', !/203|101\.6/.test(code), code.match(/203|101\.6/g));
ok('ASCII only', /^[\x00-\x7f]*$/.test(js + css));

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
