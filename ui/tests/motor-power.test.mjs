// Issues #569 and #545: what the pages do with the lines of a build that needs motor power
// (RMR_MOTOR_POWER_REQUIRED, off until pin 43 is wired), and with the X home that a Gripper-B build
// refuses until its X switch has been checked (#636). claude.md gotchas 2, 3 and 16.
//   - echo:Move refused: no motor power (...)                       G0/G1
//   - echo:Home refused: no motor power (...)                       G28, before anything moves
//   - echo:Home refused: X switch not checked for Gripper-B (...)   G28; the other axes home (#545)
//   - echo:SPIN ERR: SPIN_NO_POWER -- no motor power (...)          M750, M752, before they start
//   - echo:Lid refused: no motor power (...); lid left at <n> deg   M280 P1
//   - echo:UV refused: no motor power (...)                         M42 on the lamp pin, unless it is OFF
//   - echo:Motor power not seen on pin 43: ...                      once, about 2 s after boot
// Each refusal still gets its 'ok', so the sender's block or program must fail on the line itself.
//
// A fake Marlin with motor power on or off answers every written command in order.
//
//   node ui/tests/motor-power.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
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
const events = ev('globalThis.__events = []');
ev('{ const re = rlEvent; rlEvent = (k, d) => { globalThis.__events.push(k); return re(k, d); }; }');
ev('homeQuery = () => {}');   // the M756 follow-ups are home-report.test.mjs's
const rx = line => ev('processLine')(line);
const status = () => String(el('seqStatus').innerHTML);
const lit = id => el(id).classList.contains('on');
const UV_ON = TOUCH ? 'fabUvOn' : 'uvOnBtn', UV_OFF = TOUCH ? 'fabUvOff' : 'uvOffBtn', SOL_ON = TOUCH ? 'fabSolOn' : 'solOnBtn';
const has = re => msgs.some(x => re.test(x.m));
const fault = () => String(ev('seqFaultReason') || '');

const WHY = 'no motor power (E-stop, contactor or the wire to pin 43)';
const L = {
  move: 'echo:Move refused: ' + WHY,
  home: 'echo:Home refused: ' + WHY,
  spin: 'echo:SPIN ERR: SPIN_NO_POWER -- ' + WHY,
  lid:  'echo:Lid refused: ' + WHY + '; lid left at ',
  uv:   'echo:UV refused: ' + WHY,
  boot: 'echo:Motor power not seen on pin 43: moves, G28, spins and the UV lamp are refused until it is',
  back: 'echo:Motor power restored — re-home (G28) before moving',
  lost: 'echo:MOTOR POWER LOST — motion halted; re-home (G28) required',
  xsw:  'echo:Home refused: X switch not checked for Gripper-B (it must click with 5 mm or more between head and frame, then set RMR_X_SWITCH_MOVED)',
};

// Fake Marlin. power: motor power present; xSwitch: false = a Gripper-B build with no X home.
const fw = { power: true, xSwitch: true, lid: 115, lamp: false };
function execute(cmd) {
  let m;
  if (/^G28(?!\d)/.test(cmd)) {
    if (!fw.power) return rx(L.home);
    const axes = cmd.slice(3).match(/[XYZABCU]/g) || [];
    fw.lid = 30;
    if (!fw.xSwitch && (!axes.length || axes.includes('X'))) rx(L.xsw);
  }
  else if (/^G[01](?!\d)/.test(cmd)) { if (!fw.power) rx(L.move); }
  else if ((m = /^M280 P1 S(\d+)/.exec(cmd))) { if (!fw.power) rx(L.lid + fw.lid + ' deg'); else fw.lid = +m[1]; }
  else if (/^M750\b/.test(cmd)) { if (!fw.power) rx(L.spin); else ['echo:SPIN STATE:CONNECTING', 'echo:SPIN STATE:STOPPED', 'echo:SPIN OK: CYCLE_COMPLETE'].forEach(rx); }
  else if (cmd === 'M752') { if (!fw.power) rx(L.spin); else ['echo:SPIN STATE:HOMING', 'echo:SPIN OK: INDEX_COMPLETE'].forEach(rx); }
  else if ((m = /^M42 P4 S(\d+)/.exec(cmd))) { if (!fw.power && m[1] !== '0') rx(L.uv); else fw.lamp = m[1] !== '0'; }
  else if ((m = /^M118 (.*)/.exec(cmd))) rx(m[1]);
  else if (cmd === 'M114') rx('X:0.00 Y:0.00 Z:0.00 A:0.00 B:0.00 C:10.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0');
}
let answered = 0, answering = true;
(async () => {
  for (;;) {
    if (answering && answered < wire.length) { const c = wire[answered++]; if (c[0] !== '{') { execute(c); rx('ok'); } }
    else await sleep(2);
  }
})();

function fresh(state = {}) {
  Object.assign(fw, { power: true, xSwitch: true, lid: 115, lamp: false }, state);
  wire.length = 0; answered = 0; answering = true;
  ev('isConnected = true; useWS = false; ws = null');
  ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  ev('wsOwnPending = []'); ev('okLedgerReset')();
  ev('seqRunning = false; seqAbort = false; seqFaultReason = null; uvInterlockMsg = null; progRunning = false; zCrashSkipMarker = false');
  if (TOUCH) ev('homeXRefused = false');
  ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test');
  ev('lidLastDeg = ' + fw.lid);
  ev('relayMark')('uv', 0); ev('relayMark')('sol', 0);
  el('seqSpinRPM').value = '1000'; el('progWaitOk').checked = true;
  el('uvTime').value = '0.1'; el('uvLid').checked = false; el('uvArgon').checked = false; el('uvSeqPin').value = '4';
  toast.length = msgs.length = phase.length = events.length = 0;
}
// Another client on the bridge sends cmd; this page has a run and a program going.
function other(cmd) {
  fresh(); answering = false;
  ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }');
  ev('seqRunning = true; progRunning = true');
  ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd, source: 'ws' }));
}
const onlyWarned = re => fault() === '' && ev('progRunning') === true && toast.some(([k, t]) => k === 'warn' && re.test(t)) && !toast.some(([k]) => k === 'error');
async function block(id) {
  ev('seqRunBlock')(id);
  await waitFor(() => !ev('seqRunning'), 10000); await sleep(20);
  return insideHold([...wire]);
}
async function quiet() { let n = -1; for (let i = 0; i < 100 && n !== wire.length; i++) { n = wire.length; await sleep(30); } return [...wire]; }
async function program(...lines) { el('progTextarea').value = lines.join('\n'); ev('progRun')(); return quiet(); }
const haltedAfter = (c, first, re) => c.length === 1 && c[0] === first && ev('progRunning') === false && has(re);

// == 1 ==
console.log("\n1  the lines and their order are the firmware's");
{
  const here = dirname(fileURLToPath(import.meta.url));
  const src = f => readFileSync(join(here, '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin', f), 'utf8').replace(/\r\n/g, '\n');
  const cfg = src('Configuration_adv.h'), g28 = src('src/gcode/calibrate/G28.cpp'), g1 = src('src/gcode/motion/G0_G1.cpp'),
        guards = src('src/feature/rmr_guards.cpp'), m42 = src('src/gcode/control/M42.cpp'), mp = src('src/feature/motor_power.cpp'), mph = src('src/feature/motor_power.h');
  const pin = /#define\s+MOTOR_POWER_SENSE_PIN\s+(\d+)/.exec(cfg)[1];
  const why = /#define RMR_NO_POWER_WHY "([^"]*)" STRINGIFY\(MOTOR_POWER_SENSE_PIN\) "([^"]*)"/.exec(mph);
  ok('the reason', why && why[1] + pin + why[2] === WHY, why);
  const boot = /"(Motor power not seen on pin )" STRINGIFY\(MOTOR_POWER_SENSE_PIN\) "([^"]*)"/.exec(mp);
  ok('the boot line', boot && 'echo:' + boot[1] + pin + boot[2] === L.boot, boot);
  ok('each refusal prints it', g1.includes('SERIAL_ECHO_MSG("Move refused: " RMR_NO_POWER_WHY)') && g28.includes('SERIAL_ECHO_MSG("Home refused: " RMR_NO_POWER_WHY)') &&
     m42.includes('SERIAL_ECHO_MSG("UV refused: " RMR_NO_POWER_WHY)') && guards.includes('"echo:SPIN ERR: SPIN_NO_POWER -- "') && guards.includes('SERIAL_ECHOPGM(RMR_NO_POWER_WHY)'));
  ok('the X switch line', g28.includes('SERIAL_ECHO_MSG("' + L.xsw.slice(5) + '")'));
  const inOrder = (text, ...parts) => { let at = -1; return parts.every(p => { at = text.indexOf(p, at + 1); return at >= 0; }); };
  ok('G0/G1: after the wait for a free block, ahead of the re-home refusal', inOrder(g1, 'while (planner.is_full()) idle();', '!motor_power::ok()', 'motor_power::needs_rehome()'));
  ok('G28: after the G28 O return, before and after the wait, and a kill on a loss before a lock clears',
     inOrder(g28, "parser.seen_test('O')", 'if (noMotorPower()) return;', 'zcrashTripsBefore = z_crash::tripCount()', 'planner.synchronize();', 'if (noMotorPower()) {', 'homeaxis(Z_AXIS)',
             'motor_power::task();', 'motor_power::loss_count() != lossesAtStart) kill(', 'motor_power::clear_rehome()'));
  ok('G28, Gripper-B: the X switch refusal, the syringe check otherwise, and servo 0 only with Gripper-A',
     inOrder(g28, '#if G28_NO_X_HOME', 'xHomeRefused = true;', '#else', 'syringe_guard::refusesXHome()', '#if HAS_SERVOS && RMR_HEAD == RMR_HEAD_GRIPPER_A', 'servo[0].move(90)', 'homeaxis(X_AXIS)', '!(G28_NO_X_HOME && xHomeRefused)')
     && g28.split('servo[0]').length === 2);
}

// == 2 ==
console.log('\n2  G0/G1 without motor power');
fresh({ power: false }); ev('sendCmd')('G1 X10'); await quiet();
ok('a jog: an error toast, no homed flag cleared', toast.some(([k, t]) => k === 'error' && /Move refused: no motor power/.test(t)) && ev('seqHomed') === true && ev('seqCHome') === 'homed', [toast, ev('seqHomed')]);
fresh({ power: false });
ok('a program halts before its next line', haltedAfter(await program('G1 X10', 'M42 P42 S1'), 'G1 X10', /Program halted: .*no motor power/), wire);
fresh({ power: false });
{
  let err = null;
  ev('seqBegin')(); await ev('seqCmd')('G1 X10').catch(e => { err = e.message; }); ev('seqEnd')('');
  ok("a sequencer step fails on the line, not on its 'ok'", /no motor power/.test(err || ''), err);
}
other('G1 X10'); rx(L.move);
ok("another client's move only warns", onlyWarned(/Another client's move refused: no motor power/), [fault(), toast]);

// == 3 ==
console.log('\n3  G28 without motor power');
fresh({ power: false });
ev('sendCmd')('G28'); await quiet();   // sends its M118 marker too
ok('the full-home flag is off, and the marker behind it does not set it', ev('seqHomed') === false && has(/marker ignored/), [ev('seqHomed'), msgs]);
ok('the lid is tracked where it was, not at 30', ev('lidLastDeg') === 115, ev('lidLastDeg'));
ok('an error toast', toast.some(([k, t]) => k === 'error' && /G28 refused: no motor power/.test(t)), toast);
ok("no 'Homing complete'", !toast.some(([, t]) => /Homing complete/.test(t)), toast);
fw.power = true; toast.length = 0;
ev('sendCmd')('G28'); await quiet();
ok('with the power back, the next G28 unlocks again', ev('seqHomed') === true && ev('lidLastDeg') === 30, [ev('seqHomed'), ev('lidLastDeg')]);
if (TOUCH) ok("...and shows 'Homing complete'", toast.some(([, t]) => /Homing complete/.test(t)), toast);
fresh({ power: false }); el('homeAll').checked = true; if (el('homeSpin')) el('homeSpin').checked = false;
{
  const c = await block('homing');
  ok('the Homing block fails and sends no marker', /Error:/.test(status()) && /no motor power/.test(status()) && c.length === 1, [c, status()]);
}
fresh({ power: false });
ok('a program halts before its next line', haltedAfter(await program('G28', 'M42 P42 S1'), 'G28', /Program halted: .*refused G28: no motor power/), wire);
fresh({ power: false });
ev('sendCmd')('G28 O'); await quiet();
ok("a refused G28 O leaves the tracked lid angle alone", ev('lidLastDeg') === 115, ev('lidLastDeg'));
other('G28');
{
  const sent = ev('lidLastDeg');
  rx(L.home); rx('ok'); rx('echo:RMR:HOMED_ALL');
  ok("another client's G28: this page's run carries on, but flag, lid angle and marker follow",
     onlyWarned(/Another client's G28 refused: no motor power/) && sent === 30 && ev('lidLastDeg') === 115 && ev('seqHomed') === false, [sent, ev('lidLastDeg'), ev('seqHomed'), fault(), toast]);
}

// == 4 ==
console.log('\n4  G28 on a Gripper-B build whose X switch is not checked (#545)');
fresh({ xSwitch: false }); ev('seqSetHomed')(false, 'test');
ev('sendCmd')('G28'); await quiet();
ok('the flag stays off and the marker is ignored', ev('seqHomed') === false && has(/marker ignored/), [ev('seqHomed'), msgs]);
ok('the lid follows the G28, since the other axes homed', ev('lidLastDeg') === 30, ev('lidLastDeg'));
ok('an error toast names the switch', toast.some(([k, t]) => k === 'error' && /X home refused: X switch not checked for Gripper-B/.test(t)), toast);
fresh({ xSwitch: false }); el('homeAll').checked = true;
await block('homing');
ok('the Homing block fails', /Error:/.test(status()) && /X switch not checked/.test(status()), status());
fresh({ xSwitch: false });
ok('a program halts before its next line', haltedAfter(await program('G28', 'G1 X10'), 'G28', /Program halted: .*X switch not checked/), wire);
other('G28'); rx(L.xsw);
ok("another client's only warns", onlyWarned(/Another client's X home refused: X switch not checked/), [fault(), toast]);

// == 5 ==
console.log('\n5  M750 and M752 without motor power');
for (const rpm of [100, 120]) {
  fresh({ power: false }); el('seqSpinRPM').value = String(rpm);
  const c = await block('spin');
  ok(`Spin Coater block at ${rpm} RPM, which moves no lid: it fails on the refusal`, c.length === 1 && /ERR: SPIN_NO_POWER/.test(status()) && /did not turn/.test(status()), [c, status()]);
}
ok('the panel shows it, with one error toast', phase.some(([s, t]) => s === 'error' && t === 'Spin refused: no motor power') && toast.filter(([k, t]) => k === 'error' && /Spin refused/.test(t)).length === 1, [phase, toast]);
fresh({ power: false });
{
  const c = await block('spin');
  ok('at 1000 RPM the refused lid move stops it before the M750', !c.some(x => /^M750/.test(x)) && /refused a lid move: no motor power/.test(status()) && ev('lidLastDeg') === 115, [c, status()]);
}
fresh({ power: false });
{
  let err = null;
  await ev('seqIndexHome')('Homing', '').catch(e => { err = e.message; });
  ok('an M752 step fails and names the cause', /SPIN_NO_POWER/.test(err || '') && /pin 43/.test(err || ''), err);
}
fresh({ power: false });
ok('a program halts before its next line', haltedAfter(await program('M750 S100', 'M42 P42 S1'), 'M750 S100', /Program halted: .*SPIN_NO_POWER/), wire);
other('M750 S100'); rx(L.spin);
ok("another client's only warns", onlyWarned(/Another client's spin refused: no motor power/), [fault(), toast]);

// == 6 ==
console.log('\n6  the UV lamp without motor power');
fresh({ power: false }); ev('relayCmd')('sol', 1); ev('relayCmd')('uv', 1); await quiet();
ok('the UV button drops to OFF, the valve pair keeps its state', !lit(UV_ON) && lit(UV_OFF) && lit(SOL_ON), [lit(UV_ON), lit(UV_OFF), lit(SOL_ON)]);
ok('one error toast', toast.filter(([k, t]) => k === 'error' && /UV lamp refused: no motor power/.test(t)).length === 1, toast);
fresh({ power: false }); el('uvTime').value = '30';
{
  const t0 = Date.now(), c = await block('uv');
  ok('the UV block fails at once, before any cure is counted', Date.now() - t0 < 5000 && /refused to turn the UV lamp on: no motor power/.test(status()) && !events.includes('uv.on'), [c, status(), events]);
  ok('it still sends the lamp-off, which the firmware takes', c.at(-1) === 'M42 P4 S0' && toast.filter(([k]) => k === 'error').length === 1, [c, toast]);
}
fresh({ power: false });
ok('a program halts instead of waiting out a dark cure', haltedAfter(await program('M42 P4 S1', 'G4 S480', 'M42 P4 S0'), 'M42 P4 S1', /Program halted: .*UV lamp on: no motor power/), wire);
other('M42 P4 S1'); ev('relayMark')('uv', 1); rx(L.uv);
ok("another client's: the pair goes to OFF here too, and this page's run carries on", !lit(UV_ON) && lit(UV_OFF) && onlyWarned(/Another client's UV lamp refused/), [lit(UV_ON), fault(), toast]);

// == 7 ==
console.log('\n7  the boot line, the loss and the return');
fresh(); ev('seqRunning = true; progRunning = true');
rx(L.boot);
ok('the boot line: one warn toast and a console line, and it faults nothing', toast.length === 1 && toast[0][0] === 'warn' && has(/Motor power not seen on pin 43/) && fault() === '' && ev('progRunning') === true, [toast, fault()]);
toast.length = 0; rx(L.back);
ok('the restored line changes nothing', toast.length === 0 && fault() === '' && ev('seqHomed') === true, [toast, fault()]);
rx(L.lost);
ok('MOTOR POWER LOST still faults the run and clears the flag', /MOTOR POWER LOST/.test(fault()) && ev('seqHomed') === false && ev('seqCHome') === 'no', [fault(), ev('seqHomed')]);
ev('seqRunning = false; progRunning = false');

// == 8 ==
console.log('\n8  Run Log: a refusal opens no layer and flags none');
{
  const log = ev('rmrLog');
  log.createDevice({ id: 'F-569', material: 'test', thicknessUm: 70, targetLayers: 3, rpm: 100, holdS: 50, cureS: 30, dispenseMl: 0.05, firstElectrode: 'P' });
  log.setLogging(true);
  const layers = () => log.device.rows.filter(r => r.kind === 'layer');
  fresh({ power: false }); el('seqSpinRPM').value = '100'; await block('spin');
  ok('a refused spin opens no layer', layers().length === 0, layers());
  fresh(); el('seqSpinRPM').value = '100'; await block('spin'); await block('uv');
  const flags = () => (layers().at(-1).flags || []).filter(f => /^fault/.test(f));
  ok('setup: one finished layer, no flag', layers().length === 1 && !!layers()[0].cure.offAt && flags().length === 0, layers());
  const before = JSON.stringify(layers()[0].cure);
  fresh({ power: false }); el('seqSpinRPM').value = '100'; await block('spin');
  fresh({ power: false }); await block('uv');
  fresh({ power: false }); el('homeAll').checked = true; await block('homing');
  ok('a refused spin, lamp and G28 leave it as it was', layers().length === 1 && flags().length === 0 && JSON.stringify(layers()[0].cure) === before, [layers(), before]);
  log.setLogging(false);
}

if (ev('autoReportInterval')) clearInterval(ev('autoReportInterval'));
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
