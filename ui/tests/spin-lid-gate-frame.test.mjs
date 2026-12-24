// Issue #286: what the UIs do with the firmware's lid gate (#192) and with ADR-0026's new M752 marker.
//
// 1. The lid gate. Since #192, M750 refuses a target above 120 RPM unless servo 1 was last commanded
//    to LID_CLOSED_MIN_ANGLE (110 deg) or past it: it prints
//    `echo:SPIN ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at <n> deg); send M280 P1 S115 first`
//    before boot() and any ODrive traffic, and no terminal marker. The Spin Coater block must fail
//    saying the spin was refused before it started (the chuck did not turn, the lid stays where it
//    is), not that "nothing shows the chuck stopped", and must not reopen the lid. Start Spin and a
//    typed M750 get the same console line.
// 2. The UV block's lid-close angle is what the Spin Coater block and Start Spin close the lid to.
//    Below 110 deg the firmware refuses every spin above 120 RPM, so the page warns under the field
//    and in the console before such a spin. LID_CLOSED_MIN_DEG must equal the firmware's constant.
// 3. seqIndexHome() (the Homing block's Spincoater index, the UV block's M752) passes on
//    OK: INDEX_COMPLETE or, after #45, OK: FRAME_REFERENCED, the latter with a no-datum warning, and
//    fails on ERR: INDEX_HOME_FAILED or no marker.
//
// These checks drive the real functions through the real ok ledger. A fake Marlin answers every
// written command in order, printing the lines the firmware prints for it first.
//
//   node ui/tests/spin-lid-gate-frame.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
//
// Given several pages, it runs itself once per page, each in its own process.
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import { readFileSync } from 'fs';
import { dirname, join } from 'path';
import { loadUI, insideHold } from './harness.mjs';

const FILES = process.argv.slice(2);
if (FILES.length > 1) {
  let bad = 0;
  for (const f of FILES) {
    const r = spawnSync(process.execPath, [fileURLToPath(import.meta.url), f], { encoding: 'utf8' });
    process.stdout.write((r.stdout || '') + (r.stderr || ''));
    if (r.status !== 0) bad++;
  }
  process.exit(bad ? 1 : 0);
}
const FILE = FILES[0];
const { ev, el } = loadUI(FILE);
let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const waitFor = async (pred, ms = 3000) => { for (let i = 0; i < ms / 5 && !pred(); i++) await sleep(5); return pred(); };

console.log(`\n=== ${FILE.split(/[\/]/).pop()} ===`);
ev('globalThis.__toast = []');
if (ev('typeof showToast') === 'function') ev('showToast = (t, k) => { globalThis.__toast.push([k, String(t)]); }');
const toast = ev('__toast');
ev('isConnected = true');
ev('globalThis.__wire = []');
ev(`writer = { write: async (b) => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
const wire = ev('__wire');
// Console lines, with how many commands had been written when each was logged.
ev(`globalThis.__msgs = []; globalThis.__li = logInfo; globalThis.__le = logErr;
    logInfo = m => { globalThis.__msgs.push({ m: String(m), at: globalThis.__wire.length }); return globalThis.__li(m); };
    logErr  = m => { globalThis.__msgs.push({ m: String(m), at: globalThis.__wire.length, err: true }); return globalThis.__le(m); }`);
const msgs = ev('__msgs');
ev('globalThis.__phase = []; globalThis.__spOrig = spinSetPhase; spinSetPhase = (s, t) => { globalThis.__phase.push([s, t]); return globalThis.__spOrig(s, t); }');
const phase = ev('__phase');
const rx = line => ev('processLine')(line);
const status = () => String(el('seqStatus').innerHTML);
const has = re => msgs.some(x => re.test(x.m));

// The refusal, verbatim from M750.cpp (#192) for the angle the lid was last commanded to.
const refusal = deg => 'echo:SPIN ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at ' + deg + ' deg); send M280 P1 S115 first';
const INDEX_OK = ['echo:SPIN STATE:HOMING', 'echo:SPIN STATE:INDEX_SEARCH_ACTIVE', 'echo:SPIN STATE:HOME_SETTLE',
                  'echo:SPIN DATA: HomeSettleErr=0.22 deg', 'echo:SPIN OK: INDEX_COMPLETE'];
// After #45 (ADR-0026's token table): a first M752 with no datum in RAM or EEPROM.
const INDEX_REFERENCED = ['echo:SPIN STATE:BOOTING', 'echo:SPIN STATE:WAITING_ODRIVE', 'echo:SPIN DATA: Vbus=24.07V',
  'echo:SPIN OK: READY', 'echo:SPIN STATE:HOMING', 'echo:SPIN STATE:INDEX_SEARCH_ACTIVE', 'echo:SPIN DATA: RezeroTurns=0',
  'echo:SPIN WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero', 'echo:SPIN OK: FRAME_REFERENCED'];
const INDEX_FAILED = ['echo:SPIN STATE:HOMING', 'echo:SPIN STATE:INDEX_SEARCH_ACTIVE', 'echo:SPIN DATA: HomeSettle timeout (8s)',
  'echo:SPIN ERR: INDEX_INCOMPLETE -- datum not reached', 'echo:SPIN ERR: INDEX_HOME_FAILED'];

// Fake Marlin. An M750 prints the refusal for the angle last commanded to servo 1 (tracked from the
// wire) when it asks for more than 120 RPM and that angle is below 110, else `m750`; an M752 prints `m752`.
function marlin({ m750 = null, m752 = INDEX_OK, lidAtBoot = 93 } = {}) {
  let answered = 0, stop = false, lid = lidAtBoot;
  (async () => {
    while (!stop) {
      if (answered < wire.length) {
        const cmd = wire[answered];
        const p = /^M280 P1 S(\d+)/.exec(cmd);
        if (p) lid = +p[1];
        if (/^M750\b/.test(cmd)) {
          const s = /S(\d+)/.exec(cmd.slice(4));
          const rpm = s ? +s[1] : 1000;
          if (m750) m750.forEach(rx);
          else if (rpm > 120 && lid < 110) rx(refusal(lid));
        }
        if (cmd === 'M752') m752.forEach(rx);
        rx('ok');
        answered++;
      } else await sleep(2);
    }
  })();
  return () => { stop = true; };
}
function reset() {
  wire.length = 0; msgs.length = 0; phase.length = 0; toast.length = 0;
  ev('okLedgerReset')(); ev('wsOwnPending = []');
  ev('seqAbort = false; seqFaultReason = null');
}
async function runBlock(id, opts) {
  reset();
  const stopMarlin = marlin(opts);
  ev('seqRunBlock')(id);
  await waitFor(() => !ev('seqRunning'), 10000);
  await sleep(20);
  stopMarlin();
  return insideHold([...wire]);
}
async function runManual(fn, opts) {
  reset();
  const stopMarlin = marlin(opts);
  ev(fn)();
  let n = -1;
  for (let i = 0; i < 200 && n !== wire.length; i++) { n = wire.length; await sleep(30); }
  stopMarlin();
  return [...wire];
}

// == 0: the threshold is the firmware's ==
console.log('\n0  LID_CLOSED_MIN_DEG equals LID_CLOSED_MIN_ANGLE in Configuration_adv.h');
{
  const here = dirname(fileURLToPath(import.meta.url));
  const src = readFileSync(join(here, '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'src', 'gcode', 'control', 'M750.cpp'), 'utf8');
  const cfg = readFileSync(join(here, '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', 'Configuration_adv.h'), 'utf8');   // since #567
  const m = /#define\s+LID_CLOSED_MIN_ANGLE\s+(\d+)/.exec(cfg);
  ok('Configuration_adv.h defines LID_CLOSED_MIN_ANGLE', !!m, null);
  ok('the page uses the same angle', m && ev('LID_CLOSED_MIN_DEG') === +m[1], [m && m[1], ev('LID_CLOSED_MIN_DEG')]);
  const g = /#define\s+SPINCOATER_LID_MAX_OPEN_RPM\s+(\d+)/.exec(src);
  ok('and the same RPM threshold', g && ev('SPIN_LID_RPM') === +g[1], [g && g[1], ev('SPIN_LID_RPM')]);
}

// == 1: the uvLidClose warning ==
console.log('\n1  a lid-close angle below 110 deg is warned under the UV field');
{
  const w = () => ({ hidden: el('uvLidCloseWarn').hidden, text: String(el('uvLidCloseWarn').textContent) });
  for (const [v, warn] of [['100', true], ['109', true], ['110', false], ['115', false]]) {
    el('uvLidClose').value = v;
    ev('uvLidCloseCheck')();
    ok(`uvLidClose ${v}: warning ${warn ? 'shown' : 'hidden'}`, w().hidden === !warn, w());
    if (warn) ok(`uvLidClose ${v}: it names 110 deg, 120 RPM and the refusal`, /110 deg/.test(w().text) && /120 RPM/.test(w().text) && /SPIN_LID_OPEN/.test(w().text), w());
  }
  // A preset or device apply sets the field, then calls seqRefresh(). homeAllToggle() needs a
  // closest() the stub DOM does not have; it is not under test here.
  ev('homeAllToggle = () => {}');
  el('uvLidClose').value = '100';
  ev('rmrLogHost').seqRefresh();
  ok('seqRefresh() (preset apply) updates the warning', w().hidden === false, w());
  el('uvLidClose').value = '115';
  ev('rmrLogHost').seqRefresh();
  ok('and clears it again', w().hidden === true, w());
}

// == 2: the Spin Coater block, refused by the firmware ==
console.log('\n2  Spin Coater block at 1000 RPM with uvLidClose 100: refused before it started');
el('seqSpinRPM').value = '1000';
el('uvLidClose').value = '100';
{
  const cmds = await runBlock('spin');
  ok('M400, M280 P1 S100 T800, then the M750', cmds.length === 3 && cmds[0] === 'M400' && cmds[1] === 'M280 P1 S100 T800' && /^M750 S1000\b/.test(cmds[2]), cmds);
  ok('the lid is not reopened after the refusal', !cmds.slice(2).some(c => /^M280 P1/.test(c)), cmds);
  ok('the low angle was warned before anything but the X and Y hold was sent', msgs.some(x => x.err && x.at === 1 && /below the firmware's closed threshold of 110 deg/.test(x.m)), msgs);
  ok('the block failed', ev('seqRunning') === false && /Error:/.test(status()), status());
  ok('it says the spin was refused before it started and the chuck did not turn',
     /refused the spin before it started \(ERR: SPIN_LID_OPEN\)/.test(status()) && /chuck did not turn/.test(status()), status());
  ok('it says the lid stays where it is and names the 100 deg setting', /lid stays where it is/.test(status()) && /closed it to 100 deg, below the firmware's 110 deg/.test(status()), status());
  ok('no "nothing shows the chuck stopped" text', !/nothing shows the chuck stopped/.test(status()) && !has(/nothing shows the chuck stopped|before the firmware showed the chuck stopped/), [status(), msgs]);
  ok('the spin panel shows the refusal label', phase.some(([s, t]) => s === 'error' && t === 'Spin refused: lid not closed'), phase);
  ok('the console line names the angle the firmware read', has(/refused by the firmware before it started.*last commanded to 100 deg/), msgs);
  ok('no verdict watch left armed', ev('spinLidVerdict') === null, ev('spinLidVerdict'));
  ok('the lid is still tracked as closed (100 deg)', ev('lidLastDeg') === 100, ev('lidLastDeg'));
}

console.log('\n2b a refusal although the block closed the lid to 115 (another client moved it, say)');
el('uvLidClose').value = '115';
{
  const cmds = await runBlock('spin', { m750: [refusal(30)] });
  ok('no reopen after the refusal', cmds.length === 3 && !cmds.slice(2).some(c => /^M280 P1/.test(c)), cmds);
  ok('no low-angle warning at 115', !msgs.some(x => /below the firmware's closed threshold/.test(x.m)), msgs);
  ok('the block failed, saying the firmware still read the lid as not closed',
     /refused the spin before it started/.test(status()) && /still read the lid as not closed/.test(status()), status());
}

console.log('\n2c the normal path is unchanged: 115 deg, OK: CYCLE_COMPLETE, the lid reopens');
{
  const cmds = await runBlock('spin', { m750: ['echo:SPIN STATE:CONNECTING', 'echo:SPIN STATE:STOPPED', 'echo:SPIN OK: CYCLE_COMPLETE'] });
  ok('M400, close, M750, reopen', cmds.length === 4 && cmds[1] === 'M280 P1 S115 T800' && cmds[3] === 'M280 P1 S30 T800', cmds);
  ok('the block completed', ev('seqRunning') === false && !/Error:/.test(status()), status());
}

// == 3: Start Spin and a typed M750 ==
console.log('\n3  Start Spin at 1000 RPM with uvLidClose 100, and a typed M750 after a reset');
el('spinRPM').value = '1000';
el('uvLidClose').value = '100';
{
  const cmds = await runManual('spinStart');
  ok('M400, M280 P1 S100 T800, M750 S1000', cmds.length === 3 && cmds[1] === 'M280 P1 S100 T800' && /^M750 S1000\b/.test(cmds[2]), cmds);
  ok('Start Spin warned about the low angle first', msgs.some(x => x.err && x.at === 0 && /below the firmware's closed threshold/.test(x.m)), msgs);
  ok('the panel shows the refusal label', phase.some(([s, t]) => s === 'error' && t === 'Spin refused: lid not closed'), phase);
  ok('the console says it was refused before it started, the chuck did not turn', has(/refused by the firmware before it started.*chuck did not turn/), msgs);
  ok('its advice is to raise the UV lid closed angle, not to close the lid and retry',
     has(/refused by the firmware.*set the UV block's Lid closed angle \(now 100 deg\) to 110 deg or more/) && !has(/refused by the firmware.*close it with the Lid button/), msgs);
  if (/Touch/.test(FILE)) ok('the Touch page toasts it', toast.some(([k, t]) => k === 'error' && t === 'Spin refused: lid not closed'), toast);
}
el('uvLidClose').value = '115';
{
  reset();
  // A typed M750 after a reset: the lid servo reads 93 deg (the Servo constructor's 1500 us).
  rx(refusal(93));
  ok('a typed M750: refusal label', phase.at(-1) && phase.at(-1)[1] === 'Spin refused: lid not closed', phase);
  ok('a typed M750: the console line names 93 deg', has(/last commanded to 93 deg/), msgs);
  ok('a typed M750 with the UV angle at 115: the advice is the Lid button', has(/refused by the firmware.*close it with the Lid button/), msgs);
}

// == 4: seqIndexHome() ==
console.log('\n4  seqIndexHome(): INDEX_COMPLETE, FRAME_REFERENCED, INDEX_HOME_FAILED, no marker');
async function indexHome(m752) {
  reset();
  const stopMarlin = marlin({ m752 });
  let err = null;
  try { await ev('seqIndexHome')('Homing', ''); } catch (e) { err = e; }
  await sleep(10);
  stopMarlin();
  return err;
}
{
  let err = await indexHome(INDEX_OK);
  ok('INDEX_COMPLETE: passes', err === null, err && err.message);
  ok('INDEX_COMPLETE: logs the datum pass', has(/^Homing: spincoater at its datum \(OK: INDEX_COMPLETE\)/), msgs);
  ok('INDEX_COMPLETE: no no-datum warning', !has(/no datum is set/) && !toast.some(([k]) => k === 'warn'), [msgs, toast]);

  err = await indexHome(INDEX_REFERENCED);
  ok('FRAME_REFERENCED: passes', err === null, err && err.message);
  ok('FRAME_REFERENCED: warns that no datum is set until M751', has(/^Homing: .*no datum is set \(OK: FRAME_REFERENCED\).*not registered until M751/), msgs);
  ok('FRAME_REFERENCED: a warn toast says so', toast.some(([k, t]) => k === 'warn' && /M751/.test(t)), toast);
  ok('FRAME_REFERENCED: the panel shows its warn phase', phase.some(([s, t]) => s === 'warn' && t === 'Frame referenced, no datum: run M751'), phase);
  ok('FRAME_REFERENCED: the warning row holds the firmware WARN', /Frame referenced, no datum/.test(String(el('spinWarn').textContent)), el('spinWarn').textContent);

  err = await indexHome(INDEX_FAILED);
  ok('INDEX_HOME_FAILED: fails, naming it', err && /INDEX_HOME_FAILED/.test(err.message), err && err.message);

  err = await indexHome([]);
  ok('no marker: fails', err && /M752 ended without OK: INDEX_COMPLETE, OK: FRAME_REFERENCED or ERR: INDEX_HOME_FAILED/.test(err.message), err && err.message);

  // An earlier M752's FRAME_REFERENCED, then this one failing, is this one's failure.
  err = await indexHome(['echo:SPIN OK: FRAME_REFERENCED', ...INDEX_FAILED]);
  ok("an earlier marker, then this M752's failure: fails", err && /INDEX_HOME_FAILED/.test(err.message), err && err.message);
  ok('no verdict watch left armed', ev('uvIndexVerdict') === null, ev('uvIndexVerdict'));
}

if (ev('autoReportInterval')) clearInterval(ev('autoReportInterval'));
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
