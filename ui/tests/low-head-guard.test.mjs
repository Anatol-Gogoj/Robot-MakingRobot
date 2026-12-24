// Issue #567: what the UIs do with the firmware's guards (rmr_guards.cpp, M750.cpp; claude.md gotcha 33).
//   - echo:Lid refused: <why>; lid left at <n> deg       M280 P1 with the head low or Z not homed,
//                                                        or opening over a turning chuck (#576)
//   - echo:SPIN WARN: LID_CHUCK_UNKNOWN: ...             M280 P1 opens the lid, chuck speed unreadable (#576)
//   - echo:SPIN ERR: SPIN_HEAD_LOW -- <why>              M750 and M752, the same rule
//   - echo:SPIN ERR: SPIN_RPM_MAX -- ...                 M750 above SPINCOATER_MAX_RPM
//   - echo:SPIN WARN: G28_LID_HELD: ...; lid left at <n> deg   a G28 that kept the lid
//   - echo:UV LAMP OFF: time limit (600 s) / lid opening  the firmware turned a lit lamp off
// Each refusal still gets its 'ok', so the page must fail the sender's block or program itself. The
// lamp must never stay shown as on. The pages' own limits must equal Configuration_adv.h.
//
// A fake Marlin with the same rules (Z homed and at Z <= 0.5, lid gate, speed limit, lamp off before
// the lid opens) answers every written command in order. The last part is a whole Run All on it.
//
//   node ui/tests/low-head-guard.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// Given several pages, it runs itself once per page, each in its own process.
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { loadUI, insideHold } from './harness.mjs';

const FILES = process.argv.slice(2);
if (FILES.length > 1) {
  const runs = await Promise.all(FILES.map(f => new Promise(res => {
    let out = '';
    const p = spawn(process.execPath, [fileURLToPath(import.meta.url), f]);
    p.stdout.on('data', d => { out += d; }); p.stderr.on('data', d => { out += d; });
    p.on('close', code => res({ code, out }));
  })));
  runs.forEach(r => process.stdout.write(r.out));
  process.exit(runs.some(r => r.code !== 0) ? 1 : 0);
}
const FILE = FILES[0];
const TOUCH = /Touch/.test(FILE);
const { ev, el } = loadUI(FILE);
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const waitFor = async (pred, ms = 5000) => { for (let i = 0; i < ms / 5 && !pred(); i++) await sleep(5); return pred(); };

console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
ev('globalThis.WebSocket = { OPEN: 1 }');
const toast = ev('globalThis.__toast = []');
ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
const wire = ev('globalThis.__wire = []');
const msgs = ev('globalThis.__msgs = []');
ev(`{ const li = logInfo, le = logErr;
      logInfo = m => { globalThis.__msgs.push({ m: String(m) }); return li(m); };
      logErr  = m => { globalThis.__msgs.push({ m: String(m), err: true }); return le(m); }; }`);
const phase = ev('globalThis.__phase = []');
ev('{ const sp = spinSetPhase; spinSetPhase = (s, t) => { globalThis.__phase.push([s, t]); return sp(s, t); }; }');
ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
const rx = line => ev('processLine')(line);
const status = () => String(el('seqStatus').innerHTML);
const lit = id => el(id).classList.contains('on');
const UV_ON = TOUCH ? 'fabUvOn' : 'uvOnBtn', UV_OFF = TOUCH ? 'fabUvOff' : 'uvOffBtn';
const has = re => msgs.some(x => re.test(x.m));

// The firmware's limits, from the source.
const here = dirname(fileURLToPath(import.meta.url));
const CFG = readFileSync(join(here, '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'Configuration_adv.h'), 'utf8');
const def = n => { const m = new RegExp('^\\s*#define\\s+' + n + '\\s+([\\d.]+)', 'm').exec(CFG); return m ? +m[1] : null; };
const MAX_RPM = def('SPINCOATER_MAX_RPM'), DEF_RPM = def('SPINCOATER_DEFAULT_RPM'), LAMP_S = def('UV_LAMP_MAX_ON_S');

// Fake Marlin: the guards' rules on a small machine state.
// chuck: 'stopped', 'turning' (still turning after the wait), 'coasting' (stops during the wait),
// 'stop' (an M410 ends the wait), 'lost' (turning, then no reading) or 'unreadable'. waitMs: how long M280 P1 waits for it (#576).
const fw = { zHomed: false, z: 0, lid: 93, lamp: false, trail: [], chuck: 'stopped', waitMs: 0 };
const LID_LINES = {   // as rmr_guards.cpp and spincoater.cpp print them; checked against the source below
  wait:    'echo:Lid: chuck turning at 803.12 RPM; waiting up to 30 s for it to stop before the lid opens',
  turning: 'echo:Lid refused: chuck still turning at 41.50 RPM after 30 s; lid left at ',
  stop:    'echo:Lid refused: stopped while waiting for the chuck (M410); lid left at ',
  lost:    'echo:Lid refused: chuck speed lost while it was turning; look at the chuck, then send it again; lid left at ',
  unknown: 'echo:SPIN WARN: LID_CHUCK_UNKNOWN: chuck speed unreadable; the lid opens anyway. Look at the chuck',
};
function why() {
  if (!fw.zHomed) return 'Z not homed, home first (G28)';
  if (fw.z > 0.5) return 'head low (Z ' + fw.z.toFixed(2) + ', limit 0.50), raise it first (G1 Z0)';
  return null;
}
function lampOffForLid() { if (fw.lamp) { fw.lamp = false; rx('echo:UV LAMP OFF: lid opening'); } }
async function chuckRefusesLid() {   // waitForChuckStop() and what refusesLid() makes of it (#576)
  if (fw.chuck === 'stopped') return false;
  if (fw.chuck === 'unreadable') { rx(LID_LINES.unknown); return false; }
  rx(LID_LINES.wait);
  await sleep(fw.waitMs);
  if (fw.chuck === 'coasting') { fw.chuck = 'stopped'; return false; }
  rx(LID_LINES[fw.chuck] + fw.lid + ' deg');
  return true;
}
async function execute(cmd) {
  let m;
  if (/^G28(?!\d)/.test(cmd)) {
    const axes = cmd.slice(3).match(/[XYZABCU]/g) || [];
    if (!axes.length || axes.includes('Z')) { fw.zHomed = true; fw.z = 0; }
    if (why()) rx('echo:SPIN WARN: G28_LID_HELD: ' + why() + '; lid left at ' + fw.lid + ' deg');
    else { lampOffForLid(); fw.lid = 30; }
  }
  else if ((m = /^G1\b.*\bZ([\d.]+)/.exec(cmd))) fw.z = +m[1];
  else if ((m = /^M280 P1 S(\d+)/.exec(cmd))) {
    if (why()) rx('echo:Lid refused: ' + why() + '; lid left at ' + fw.lid + ' deg');
    else if (+m[1] < 110 && await chuckRefusesLid()) return;
    else { if (+m[1] < 110) lampOffForLid(); fw.lid = +m[1]; fw.trail.push('lid ' + m[1] + (fw.lamp ? ' lamp on' : '')); }
  }
  else if (/^M750\b/.test(cmd)) {
    const s = /S(\d+)/.exec(cmd.slice(4)), rpm = s ? +s[1] : DEF_RPM;
    if (rpm > MAX_RPM) rx('echo:SPIN ERR: SPIN_RPM_MAX -- target ' + rpm + ' RPM is above the limit of ' + MAX_RPM + ' RPM');
    else if (why()) rx('echo:SPIN ERR: SPIN_HEAD_LOW -- ' + why());
    else if (rpm > 120 && fw.lid < 110) rx('echo:SPIN ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at ' + fw.lid + ' deg); send M280 P1 S115 first');
    else { ['echo:SPIN STATE:CONNECTING', 'echo:SPIN STATE:STOPPED', 'echo:SPIN OK: CYCLE_COMPLETE'].forEach(rx); fw.trail.push('spin ' + rpm); }
  }
  else if (cmd === 'M752') {
    if (why()) rx('echo:SPIN ERR: SPIN_HEAD_LOW -- ' + why());
    else ['echo:SPIN STATE:HOMING', 'echo:SPIN OK: INDEX_COMPLETE'].forEach(rx);
  }
  else if ((m = /^M42 P4 S([01])/.exec(cmd))) { fw.lamp = m[1] === '1'; fw.trail.push('lamp ' + m[1]); }
  else if ((m = /^M118 (.*)/.exec(cmd))) rx(m[1]);
  else if (cmd === 'M114') rx('X:0.00 Y:0.00 Z:' + fw.z.toFixed(2) + ' A:0.00 B:0.00 C:10.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0');
}
let answered = 0, answering = true;
(async () => {
  for (;;) {
    if (answering && answered < wire.length) { const c = wire[answered++]; if (c[0] !== '{') { await execute(c); rx('ok'); } }
    else await sleep(2);
  }
})();

function fresh(state = {}) {
  Object.assign(fw, { zHomed: true, z: 0, lid: 30, lamp: false, trail: [], chuck: 'stopped', waitMs: 0 }, state);
  wire.length = 0; answered = 0; answering = true;
  ev('isConnected = true; useWS = false; ws = null');
  ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  ev('wsOwnPending = []'); ev('okLedgerReset')();
  ev('seqRunning = false; seqAbort = false; seqFaultReason = null; uvInterlockMsg = null');
  ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test');
  ev('lidLastDeg = ' + (fw.lid === 93 ? 'null' : fw.lid));
  ev('relayMark')('uv', 0);
  el('seqSpinRPM').value = '1000'; el('spinRPM').value = '1000';
  el('uvTime').value = '0.1'; el('uvLid').checked = true; el('uvArgon').checked = false;
  el('uvLidClose').value = '115'; el('uvLidOpen').value = '30'; el('uvSeqPin').value = '4';
  toast.length = msgs.length = phase.length = 0;
}
async function block(id, during) {
  ev('seqRunBlock')(id);
  if (during) await during();
  await waitFor(() => !ev('seqRunning'), 10000);
  await sleep(20);
  return insideHold([...wire]);
}
async function quiet() { let n = -1; for (let i = 0; i < 100 && n !== wire.length; i++) { n = wire.length; await sleep(30); } return [...wire]; }

// == 1 ==
console.log("\n1  the pages' limits are the firmware's");
ok('the firmware defines the four limits', MAX_RPM === 1500 && DEF_RPM === 1000 && LAMP_S === 600 && def('LID_CLOSED_MIN_ANGLE') === 110, [MAX_RPM, DEF_RPM, LAMP_S]);
ok('SPIN_MAX_RPM and SPIN_DEFAULT_RPM', ev('SPIN_MAX_RPM') === MAX_RPM && ev('SPIN_DEFAULT_RPM') === DEF_RPM, [ev('SPIN_MAX_RPM'), ev('SPIN_DEFAULT_RPM')]);
ok('UV_LAMP_MAX_ON_S, and the longest cure ends before it', ev('UV_LAMP_MAX_ON_S') === LAMP_S && ev('UV_CURE_MAX_S') < LAMP_S, [ev('UV_LAMP_MAX_ON_S'), ev('UV_CURE_MAX_S')]);
{
  const html = readFileSync(FILE, 'utf8');
  const field = (id, attr) => { const t = new RegExp('<input[^>]*id="' + id + '"[^>]*>').exec(html); const m = t && new RegExp(attr + '="([^"]*)"').exec(t[0]); return m ? +m[1] : null; };
  for (const id of ['spinRPM', 'seqSpinRPM']) ok(`#${id}: default ${DEF_RPM}, max ${MAX_RPM}`, field(id, 'value') === DEF_RPM && field(id, 'max') === MAX_RPM, [field(id, 'value'), field(id, 'max')]);
  ok('#uvTime max is the longest cure', field('uvTime', 'max') === ev('UV_CURE_MAX_S'), field('uvTime', 'max'));
}

// == 2 ==
console.log('\n2  Z not homed (after a reset) or the head low: no lid move, no spin, no lamp');
fresh({ zHomed: false, lid: 93 });
{
  const c = await block('spin');
  ok('Spin Coater block: stops at the refused lid move, no M750', c.length === 2 && c[0] === 'M400' && /^M280 P1 S115/.test(c[1]), c);
  ok('the block failed and names the reason', /Error:/.test(status()) && /refused a lid move/.test(status()) && /Z not homed/.test(status()), status());
  ok('an error toast', toast.some(([k, t]) => k === 'error' && /Lid move refused/.test(t)), toast);
  ok('the lid angle is unknown again, not 115 (93 deg is the reset value)', ev('lidLastDeg') === null, ev('lidLastDeg'));
}
fresh({ z: 75, lid: 30 });
{
  const c = await block('uv');
  ok('UV block with the head at Z 75: the lamp is never turned on', !c.includes('M42 P4 S1') && fw.lamp === false, c);
  ok('the block failed and names the head', /head low \(Z 75\.00/.test(status()), status());
  ok('the lid is still tracked open (30 deg)', ev('lidLastDeg') === 30, ev('lidLastDeg'));
}
fresh({ z: 75, lid: 115 });
el('seqSpinRPM').value = '100';   // at or below 120 RPM the block moves no lid, so M750 itself is refused
{
  const c = await block('spin');
  ok('a 100 RPM spin: the M750 is refused and the block fails on it', c.length === 1 && /ERR: SPIN_HEAD_LOW/.test(status()) && /did not turn/.test(status()), [c, status()]);
  ok('the panel shows the refusal label', phase.some(([s, t]) => s === 'error' && t === 'Spin refused: head low or Z not homed'), phase);
}
fresh({ z: 75, lid: 30 });
{
  ev('spinStart')();
  const c = await quiet();
  ok('Start Spin: no M750 after the refused lid move', c.length === 2 && /^M280 P1/.test(c[1]) && has(/Spin: not started, the firmware refused the lid move/), [c, msgs]);
}
fresh({ z: 75, lid: 115 });
{
  let err = null;
  try { await ev('seqIndexHome')('Homing', ''); } catch (e) { err = e; }
  ok('a refused M752 fails its step, naming the head', err && /SPIN_HEAD_LOW/.test(err.message), err && err.message);
  ok('no verdict watch left armed', ev('uvIndexVerdict') === null && ev('spinLidVerdict') === null, [ev('uvIndexVerdict'), ev('spinLidVerdict')]);
}
if (TOUCH) {
  fresh({ z: 75, lid: 30 });
  ev('lidClose')(); await quiet();
  ok('the lid buttons go back to OPEN after a refused CLOSE', lit('fabLidOpen') && !lit('fabLidClose'), [lit('fabLidOpen'), lit('fabLidClose')]);
}

// == 2b ==
console.log('\n2b the lid opens only over a stopped chuck (#576)');
{
  const src = ['rmr_guards.cpp', 'spincoater.cpp'].map(f => readFileSync(join(here, '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', 'feature', f), 'utf8')).join('\n');
  // Each piece of a line that the firmware prints around its numbers must be in the source.
  const pieces = ['": chuck turning at "', '": chuck speed lost, last read "', '" RPM"', '"; waiting up to "', '" s for it to stop before the lid "', '"opens"', '"echo:Lid"',
    '"Lid refused: chuck still turning at "', '" RPM after "', '" s; lid left at "',
    '"Lid refused: stopped while waiting for the chuck (M410); lid left at "', '"' + LID_LINES.lost.slice(5) + '"', '"' + LID_LINES.unknown + '"'];
  ok("the lines of this test are the firmware's", pieces.every(p => src.includes(p)), pieces.filter(p => !src.includes(p)));
}
for (const [chuck, re] of [['turning', /chuck still turning at 41\.50 RPM after 30 s/], ['stop', /stopped while waiting for the chuck \(M410\)/],
                          ['lost', /chuck speed lost while it was turning/]]) {
  fresh({ lid: 115, chuck });
  const c = await block('uv');   // its last step reopens the lid
  ok(`${chuck}: the UV block fails on the refused reopening, after a whole cure`, /Error:/.test(status()) && re.test(status()) && c.at(-1).startsWith('M280 P1 S30') && c.includes('M42 P4 S0') && !fw.lamp, [c, status()]);
  ok(`${chuck}: the lid is tracked closed again`, ev('lidLastDeg') === 115 && fw.lid === 115, ev('lidLastDeg'));
  if (TOUCH) {
    fresh({ lid: 115, chuck }); ev('lidOpen')(); await quiet();
    ok(`${chuck}: the lid buttons go back to CLOSE after a refused OPEN`, !lit('fabLidOpen') && lit('fabLidClose'), [lit('fabLidOpen'), lit('fabLidClose')]);
  }
  fresh({ lid: 115, chuck });
  el('progWaitOk').checked = true; el('progTextarea').value = 'M280 P1 S30\nG1 B250';
  ev('progRun')();
  ok(`${chuck}: a program halts before its next line`, (await quiet()).join() === 'M280 P1 S30' && ev('progRunning') === false && has(re), wire);
  // Another client's refused opening on the bridge.
  fresh({ lid: 115 }); answering = false;
  ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }');
  ev('seqRunning = true; progRunning = true');
  ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'M280 P1 S30' }));
  const tracked = ev('lidLastDeg');
  rx(LID_LINES.wait); rx(LID_LINES[chuck] + '115 deg');
  ok(`${chuck}: another client's refusal only warns, and the angle follows`, tracked === 30 && ev('lidLastDeg') === 115 && ev('seqFaultReason') === null && ev('progRunning') === true && toast.some(([k]) => k === 'warn') && !toast.some(([k]) => k === 'error'), [tracked, ev('lidLastDeg'), ev('seqFaultReason'), toast]);
  ev('seqRunning = false; progRunning = false'); ev('okLedgerReset')();
}
fresh({ lid: 115, chuck: 'unreadable' });
{
  ev('spinWarnLines = []; spinWarnClosed = false');
  const c = await block('uv');
  ok('unreadable: the lid opens, the block completes, nothing is refused', c.at(-1).startsWith('M280 P1 S30') && fw.lid === 30 && ev('lidLastDeg') === 30 && !/Error:/.test(status()) && !has(/refused/), [c, status()]);
  ok('unreadable: the warning row shows it' + (TOUCH ? ', and a warn toast' : ''), /LID_CHUCK_UNKNOWN: chuck speed unreadable/.test(el('spinWarn').textContent) && (!TOUCH || toast.some(([k, t]) => k === 'warn' && /LID_CHUCK_UNKNOWN/.test(t))) && !toast.some(([k]) => k === 'error'), [el('spinWarn').textContent, toast]);
  fresh({ lid: 115, chuck: 'unreadable' });
  el('progWaitOk').checked = true; el('progTextarea').value = 'M280 P1 S30\nG4 S1';
  ev('progRun')();
  ok('unreadable: a program runs on', (await quiet()).length === 2 && !has(/Program halted/), wire);
}
{ // Speed lost while the chuck turned: refused; the same command again finds no reading at the start and opens.
  fresh({ lid: 115, chuck: 'lost' });
  ev('sendCmd')('M280 P1 S30'); await quiet();
  const first = [fw.lid, ev('lidLastDeg'), has(/chuck speed lost while it was turning/)];
  fw.chuck = 'unreadable';
  ev('sendCmd')('M280 P1 S30'); await quiet();
  ok('lost, then sent again: refused at 115, then open at 30 with the warning', first.join() === '115,115,true' && fw.lid === 30 && ev('lidLastDeg') === 30 && /LID_CHUCK_UNKNOWN/.test(el('spinWarn').textContent), [first, fw.lid, ev('lidLastDeg')]);
}
{ // Speed lost and back as stopped, or a normal coast-down: the page sees a wait line and an ok.
  fresh({ lid: 115, chuck: 'coasting', waitMs: 40 });
  const c = await block('uv');
  ok('a chuck that stops during the wait: the block completes with the lid open', !/Error:/.test(status()) && fw.lid === 30 && ev('lidLastDeg') === 30 && c.at(-1).startsWith('M280 P1 S30'), [c, status()]);
}
{ // A Stop during the very first read: the refusal comes with no wait line before it.
  fresh({ lid: 115 }); answering = false;
  ev('sendCmd')('M280 P1 S30'); await sleep(5);
  const sent = ev('lidLastDeg');
  rx(LID_LINES.stop + '115 deg'); rx('ok');
  ok('a Stop during the first read: tracked closed again', sent === 30 && ev('lidLastDeg') === 115, [sent, ev('lidLastDeg')]);
}
{ // The wait line alone means nothing to the page.
  fresh({ lid: 115 }); ev('seqRunning = true; progRunning = true');
  const before = JSON.stringify([ev('lidLastDeg'), phase.length, toast.length, el('spinWarn').textContent]);
  rx(LID_LINES.wait);
  ok('the wait line faults, warns and marks nothing', ev('seqFaultReason') === null && ev('progRunning') === true && JSON.stringify([ev('lidLastDeg'), phase.length, toast.length, el('spinWarn').textContent]) === before, [before, ev('lidLastDeg'), toast]);
  ev('seqRunning = false; progRunning = false');
}
{ // 30 s of waiting and the 2 s servo move must fit the step's 90 s. Long timers run 100 times faster here.
  ev(`globalThis.__st = setTimeout; setTimeout = (f, ms, ...a) => globalThis.__st(f, ms >= 30000 ? ms / 100 : ms, ...a)`);
  fresh({ lid: 115, chuck: 'coasting', waitMs: 330 });
  const c = await block('uv');
  ok('33 s until the lid is open: the step waits for it', !/Error:/.test(status()) && fw.lid === 30 && c.at(-1).startsWith('M280 P1 S30'), [c, status()]);
  fresh({ lid: 115, chuck: 'coasting', waitMs: 1200 });
  await block('uv'); await sleep(400);
  ok('control: 120 s would time the step out', /no "ok" for "M280 P1 S30/.test(status()), status());
  ev('setTimeout = globalThis.__st');
}

// == 3 ==
console.log('\n3  the speed limit');
fresh();
el('seqSpinRPM').value = '1501';
{
  const c = await block('spin');
  ok('Spin Coater block at 1501 RPM: nothing sent, the block fails', c.length === 0 && /above the firmware's limit of 1500 RPM/.test(status()), [c, status()]);
}
fresh(); el('spinRPM').value = '5000';
ev('spinStart')();
ok('Start Spin at 5000 RPM: nothing sent, an error toast', (await quiet()).length === 0 && toast.some(([k]) => k === 'error'), [wire, toast]);
fresh(); el('seqSpinRPM').value = '1500';
{
  const c = await block('spin');
  ok('1500 RPM runs', c.length === 4 && /^M750 S1500\b/.test(c[2]) && !/Error:/.test(status()), [c, status()]);
}
fresh();
rx('echo:SPIN ERR: SPIN_RPM_MAX -- target 5000 RPM is above the limit of 1500 RPM');
ok('a typed M750 S5000: the refusal label and a console line', phase.some(([s, t]) => s === 'error' && t === 'Spin refused: above the speed limit') && has(/SPIN_RPM_MAX\): target 5000 RPM/), [phase, msgs]);

// == 4 ==
console.log('\n4  the lamp limit');
fresh(); el('uvTime').value = '591';
{
  const c = await block('uv');
  ok('a 591 s cure: nothing sent, the block fails', c.length === 0 && /above the longest cure of 590 s/.test(status()), [c, status()]);
  ev('uvArgonPreview')();
  ok('the preview says so', /above the longest cure/.test(String(el('uvArgonPreview').textContent)), el('uvArgonPreview').textContent);
  ok('590 s is allowed', ev('uvCureBlock')(590) === null, ev('uvCureBlock')(590));
}
fresh(); el('uvTime').value = '30';
{
  const c = await block('uv', async () => {
    await waitFor(() => fw.lamp && !ev('okLedger.length'));
    fw.lamp = false; rx('echo:UV LAMP OFF: time limit (600 s)');
  });
  ok('the progress no longer reads "curing"', el('uvPhase').textContent === 'cure cut short, lamp off', el('uvPhase').textContent);
  ok('the limit during a cure: the block fails at once and still sends the lamp-off', /turned the UV lamp off: time limit/.test(status()) && c.includes('M42 P4 S0'), [c, status()]);
  ok('the lid is not reopened', !c.some(x => /^M280 P1 S30/.test(x)), c);
  ok('no cure is left marked as lit', ev('uvCureLit') === false, ev('uvCureLit'));
}
fresh();
ev('relayCmd')('uv', 1); await quiet();
ok('a manual UV ON is highlighted', lit(UV_ON), lit(UV_ON));
rx('echo:UV LAMP OFF: time limit (600 s)');
ok('the limit drops the highlight to OFF, with a toast', !lit(UV_ON) && lit(UV_OFF) && toast.some(([, t]) => /UV lamp turned off/.test(t)), [lit(UV_ON), toast]);
fresh();
ev('relayCmd')('uv', 1); await quiet();
ev('sendCmd')('G28'); await quiet();
ok('a G28 with the lamp on: the firmware turns it off and the page shows it off', fw.lamp === false && !lit(UV_ON) && lit(UV_OFF), [fw.lamp, lit(UV_ON)]);
fresh(); el('uvTime').value = '0.1';
{
  const c = await block('uv');
  ok('a normal cure prints no lamp line and completes', !has(/turned the UV lamp off/) && !/Error:/.test(status()) && c.at(-1).startsWith('M280 P1 S30'), [c, msgs]);
}

// The lamp must be dark before a cure: the firmware's limit runs from when it came on.
fresh();
ev('relayCmd')('uv', 1); await quiet(); wire.length = 0; answered = 0;
{
  const at = {}; const seen = setInterval(() => wire.forEach((c, i) => { if (!(i in at)) at[i] = Date.now(); }), 1);
  el('uvLid').checked = false;
  const c = await block('uv');
  clearInterval(seen);
  ok('a lamp left on by hand: turned off first, dark for 200 ms, then the cure', c.join(' | ') === 'M42 P4 S0 | M42 P4 S1 | M42 P4 S0' && at[2] - at[1] >= 180   /* wire index 0 is the X and Y hold */, [c, at]);
  ok('and the ON button does not stay highlighted', !lit(UV_ON) && lit(UV_OFF), [lit(UV_ON), lit(UV_OFF)]);
}
// An ON that waits behind the command that turned the lamp off lights it again.
fresh(); answering = false;
ev('relayCmd')('uv', 1); rx('ok');
await ev('sendCmd')('G28'); ev('relayCmd')('uv', 1);
rx('echo:UV LAMP OFF: lid opening');
ok('an M42 S1 still waiting: the highlight stays ON, as the lamp will be', lit(UV_ON) && !lit(UV_OFF), [lit(UV_ON), lit(UV_OFF)]);
fresh(); answering = false;
ev('relayCmd')('uv', 1); rx('ok');
await ev('sendCmd')('G28'); ev('relayCmd')('uv', 1); ev('relayCmd')('uv', 0);
rx('echo:UV LAMP OFF: lid opening');
ok('ON then OFF waiting: OFF', !lit(UV_ON) && lit(UV_OFF), [lit(UV_ON), lit(UV_OFF)]);
// Only a cure of this page on the firmware's lamp pin is failed by the line.
fresh(); el('uvTime').value = '30'; el('uvSeqPin').value = '5'; el('uvLid').checked = false;
await block('uv', async () => {
  await waitFor(() => wire.includes('M42 P5 S1') && !ev('okLedger.length'));
  rx('echo:UV LAMP OFF: lid opening'); await sleep(150);
  ok('a cure on another pin is not failed', ev('seqRunning') === true && ev('seqFaultReason') === null, ev('seqFaultReason'));
  ev('seqStop')();
});
fresh(); el('uvLid').checked = false; el('uvArgon').checked = true; el('uvArgonLead').value = '0'; el('uvArgonLag').value = '1'; el('uvArgonPin').value = '42';
await block('uv', async () => {
  await waitFor(() => wire.filter(c => c === 'M42 P4 S0').length === 2 && !ev('okLedger.length'));
  rx('echo:UV LAMP OFF: lid opening');
  ok('a line during the argon post-purge does not fail the finished cure', ev('seqFaultReason') === null, ev('seqFaultReason'));
});
fresh(); ev('seqRunning = true');
rx('echo:UV LAMP OFF: time limit (600 s)');
ok('a run that has no cure going is not failed', ev('seqFaultReason') === null, ev('seqFaultReason'));
ev('seqRunning = false');
// The lid must be known closed before the lamp comes on, whatever happened to the refusal.
fresh();
{
  const orig = ev('lidRefusedRx'); ev('globalThis.__lr = lidRefusedRx; lidRefusedRx = line => { lidLeftAtRx(line); }');
  fw.z = 75;
  const c = await block('uv');
  ev('lidRefusedRx = globalThis.__lr');
  ok('lid not known closed after its move: no lamp', orig && !c.includes('M42 P4 S1') && /not known to be closed/.test(status()), [c, status()]);
}

// == 5 ==
console.log('\n5  Program Runner: halted before the refused line\'s ok');
el('progWaitOk').checked = true;
for (const [name, lines, state, re] of [
  ['a refused lid move', ['M280 P1 S115', 'M42 P4 S1'], { z: 75 }, /Lid refused|lid move/],
  ['a spin under a low head', ['M750 S1000', 'M42 P4 S1'], { z: 75, lid: 115 }, /SPIN_HEAD_LOW/],
  ['a spin above the limit', ['M750 S5000', 'M42 P4 S1'], { lid: 115 }, /SPIN_RPM_MAX/],
]) {
  fresh(state);
  el('progTextarea').value = lines.join('\n');
  ev('progRun')();
  const c = await quiet();
  ok(name + ': the next line is not sent', c.length === 1 && c[0] === lines[0] && ev('progRunning') === false && has(re), [c, ev('progRunning')]);
}

// The lamp cut during a program's own cure halts it; a program that turned the lamp off itself runs on.
fresh({ lid: 115 }); answering = false;
el('progTextarea').value = 'M42 P4 S1\nG4 S700\nM42 P4 S0';
ev('progRun')(); await sleep(5); rx('ok'); await sleep(5);
rx('echo:UV LAMP OFF: time limit (600 s)'); rx('ok'); await sleep(10);
ok('the lamp cut during its cure: halted, nothing more sent', ev('progRunning') === false && wire.length === 2 && has(/Program halted: .*time limit/), [wire, ev('progRunning')]);
fresh({ lid: 115 }); answering = false;
el('progTextarea').value = 'M42 P4 S1\nM42 P4 S0\nG4 S1\nG4 S2';
ev('progRun')(); for (let i = 0; i < 2; i++) { await sleep(5); rx('ok'); } await sleep(5);
rx('echo:UV LAMP OFF: lid opening');
ok('after its own lamp-off it runs on', ev('progRunning') === true, ev('progRunning'));
ev('progStop')();

// == 6 ==
console.log("\n6  another client's refusal on the Pi bridge");
fresh({ z: 75 }); answering = false;
ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }');
ev('seqRunning = true');
ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'M280 P1 S115' }));
rx('echo:Lid refused: head low (Z 75.00, limit 0.50), raise it first (G1 Z0); lid left at 30 deg');
ok("this page's run carries on, with a warning", ev('seqFaultReason') === null && toast.some(([k, t]) => k === 'warn' && /Another client's lid move/.test(t)), [ev('seqFaultReason'), toast]);
ok('the tracked lid angle follows the line on every page', ev('lidLastDeg') === 30, ev('lidLastDeg'));
ev('okLedgerReset')(); toast.length = 0;
ev('progRunning = true');
ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'M750 S5000' }));
rx('echo:SPIN ERR: SPIN_RPM_MAX -- target 5000 RPM is above the limit of 1500 RPM');
ok("another client's refused spin: this page's program carries on, with a warning and no error toast",
   ev('progRunning') === true && toast.some(([k, t]) => k === 'warn' && /Another client's spin/.test(t)) && !toast.some(([k]) => k === 'error'), [ev('progRunning'), toast]);
ev('progRunning = false'); ev('okLedgerReset')();
// This page's own, on the bridge: its echo makes the entry its own.
await ev('sendCmd')('M280 P1 S115');
ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'M280 P1 S115', source: 'ws' }));
rx('echo:Lid refused: Z not homed, home first (G28); lid left at 30 deg');
ok("this page's own refusal on the bridge fails its run", /refused a lid move/.test(String(ev('seqFaultReason'))), ev('seqFaultReason'));
ev('seqRunning = false; seqFaultReason = null'); ev('okLedgerReset')();
// Another client's G28 turns the lamp off in this page's cure: the cure is lost, whoever sent it.
ev('seqRunning = true; uvCureLit = true');
ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd: 'G28' }));
rx('echo:UV LAMP OFF: lid opening');
ok("another client's G28 during this page's cure fails the cure", /cut short/.test(String(ev('seqFaultReason'))), ev('seqFaultReason'));
ev('seqRunning = false; seqFaultReason = null; uvCureLit = false');

// == 7 ==
console.log('\n7  G28_LID_HELD: the lid stays where the line says');
fresh({ zHomed: false, lid: 115 }); ev('sendCmd')('G28 X'); await quiet();
ok('a G28 X with Z not homed: tracked at 115, not at 30', ev('lidLastDeg') === 115, ev('lidLastDeg'));
fresh({ zHomed: false, lid: 115 }); answering = false;
await ev('sendCmd')('G28 X'); await ev('sendCmd')('M280 P1 S115');
rx('echo:SPIN WARN: G28_LID_HELD: Z not homed, home first (G28); lid left at 60 deg');
ok('a later lid command already on its way is not overwritten', ev('lidLastDeg') === 115, ev('lidLastDeg'));

// == 8 ==
console.log('\n8  Run Log: a refusal does not flag a finished layer, a cut cure does');
{
  const log = ev('rmrLog');
  log.createDevice({ id: 'F-567', material: 'test', thicknessUm: 70, targetLayers: 3, rpm: 1000, holdS: 50, cureS: 30, dispenseMl: 0.05, firstElectrode: 'P' });
  log.setLogging(true);
  const layer = () => log.device.rows.filter(r => r.kind === 'layer').at(-1);
  const flags = () => (layer().flags || []).filter(f => /^fault/.test(f));
  fresh(); await block('uv');
  ok('setup: a finished cure', layer().cure.offAt && flags().length === 0, layer());
  fresh(); el('seqSpinRPM').value = '5000'; await block('spin');
  fresh(); el('uvTime').value = '900'; await block('uv');
  fresh({ z: 75 }); await block('spin');
  fresh({ z: 75 }); await block('uv');
  ok('too fast, too long, and two refused lid moves: no fault flag', flags().length === 0, layer().flags);
  fresh(); el('uvTime').value = '30';
  await block('uv', async () => { await waitFor(() => fw.lamp && !ev('okLedger.length')); fw.lamp = false; rx('echo:UV LAMP OFF: time limit (600 s)'); });
  ok('a cure the firmware cut is flagged', flags().length > 0 && layer().cure.aborted === true, [layer().flags, layer().cure]);
  log.setLogging(false);
}

// == 9 ==
console.log('\n9  Run All');
const enable = ids => { ev('seqIsEnabled = id => ' + JSON.stringify(ids) + '.includes(id)'); };
el('syrDwell').value = '0.02'; el('stampGrabDelay').value = '0'; el('stampHold').value = '0'; el('homeAll').checked = true;
enable(['homing', 'syringe', 'spin', 'uv', 'stamp']);
for (const [id, v, re] of [['seqSpinRPM', '3000', /limit of 1500 RPM/], ['uvTime', '900', /longest cure of 590 s/]]) {
  fresh(); el(id).value = v;
  await ev('seqRunAll')();
  ok(`${id} ${v}: refused before anything is sent`, wire.length === 0 && has(re), [wire, msgs]);
}
fresh({ zHomed: false, lid: 93 }); ev('seqSetHomed')(false, 'test');
if (el('homeSpin')) el('homeSpin').checked = false;
await ev('seqRunAll')();
ok('after a reset, a Run All that starts with the Homing block completes', !/Error:/.test(status()) && insideHold([...wire])[0] === 'G28' && !has(/refused/), [status(), msgs.filter(x => x.err)]);
ok('it spun and cured under a closed lid, and never opened the lid over a lit lamp',
   fw.trail.join(', ') === Array(3).fill('lid 115, spin 1000, lid 30, lamp 0, lid 115, lamp 1, lamp 0, lid 30').join(', '), fw.trail);   // the device above has 3 layers
ok('the head ends at the top, so the next cycle is not refused', fw.z <= 0.5, fw.z);

if (ev('autoReportInterval')) clearInterval(ev('autoReportInterval'));
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
