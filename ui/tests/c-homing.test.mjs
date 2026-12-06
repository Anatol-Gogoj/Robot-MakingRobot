// Issue #284: a bare G28 no longer homes C, and C has its own three-valued UI state.
//
// Drives the shipped pages, both from one row. The full-home gate means X Y Z B (#394). The C state
// (seqCHome) is 'homed' on the 'ok' of a G28 that names C, whoever sent it; 'no' only on firmware
// evidence that K is unhomed (the 'start' banner, a Web Serial connect, echo:MOTOR POWER LOST, the
// kill() line, the firmware's own C refusal); 'unknown' on page load, a bridge connect, an M112 and
// the physical E-stop event. M18/M84, M999, a disconnect and the re-home refusal leave it alone.
// Only 'no' makes the Syringe block refuse dispense, purge, prime and the plunger jog; 'unknown'
// lets the firmware decide. The firmware's refusal line ("Move refused: C not homed (G28 C)",
// G0_G1.cpp) is shown as an error and fails a running sequencer step or halts the Program Runner
// before the refused line's own 'ok' can advance it, without clearing the full-home flag. Over the
// bridge another client's refused C move only warns here, and C still becomes 'no'.
//
//   node ui/tests/c-homing.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (cond, limitMs = 1500) => { const t0 = Date.now(); while (!cond() && Date.now() - t0 < limitMs) await sleep(5); return cond(); };

const REFUSAL = 'echo:Move refused: C not homed (G28 C)';   // G0_G1.cpp, SERIAL_ECHO_MSG adds "echo:"
const REHOME = 'echo:Move refused: re-home (G28) after motor power loss';
const KILL = 'Error:Printer halted. kill() called!';

for (const FILE of process.argv.slice(2)) {
  const { ev, el } = loadUI(FILE);
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  if (ev('typeof seqSetCHome') !== 'function') { ok('the page has a C homing state (seqSetCHome)', false, 'missing'); continue; }
  ok('page load: C homing state unknown', ev('seqCHome') === 'unknown', ev('seqCHome'));

  const wire = ev('globalThis.__wire = []');   // must live in the sandbox realm
  const webSerial = () => {
    ev('useWS = false'); ev('ws = null');
    ev(`writer = { write: async b => { globalThis.__wire.push(new TextDecoder().decode(b).trim()); } }`);
  };
  const viaBridge = () => { ev('useWS = true'); ev('ws = { readyState: 1, send: c => { globalThis.__wire.push(String(c)); } }'); };
  ev('isConnected = true');
  webSerial();
  ev('globalThis.WebSocket = { OPEN: 1 }');
  const errs = ev('globalThis.__errs = []');
  const toasts = ev('globalThis.__toasts = []');
  ev(`{ const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }`);
  ev(`showToast = (m, k) => { globalThis.__toasts.push({ m: String(m), k }); }`);
  ev('confirm = () => true');
  const rx = line => ev('processLine')(line);
  const bridge = m => ev('handleWSMessage')(JSON.stringify(m));
  const last = () => wire.at(-1);
  const cState = () => ev('seqCHome');
  const homed = () => ev('seqHomed');
  const status = () => String(el('seqStatus').innerHTML);
  const chip = () => String(el('seqHomedChip').textContent);
  function fresh({ full = true, c = 'no' } = {}) {
    wire.length = 0; errs.length = 0; toasts.length = 0;
    ev('isConnected = true'); webSerial();
    ev('wsOwnPending = []'); ev('okLedgerReset')();
    ev('seqSetHomed')(full, 'test');
    ev('seqSetCHome')(c, 'test');
  }
  async function stopRun() { if (ev('seqRunning')) { ev('seqStop')(); await until(() => !ev('seqRunning')); } }

  // == 1: which G28 is a full home, which homes C ==
  console.log('\n1  a full home means X Y Z B (#394); only a G28 naming C homes C');
  const full = c => ev('isFullHomeCmd')(c), homesC = c => ev('isCHomeCmd')(c);
  ok('bare G28 is a full home and does not home C', full('G28') && !homesC('G28'));
  ok('G28 X Y Z A B is a full home', full('G28 X Y Z A B') && !homesC('G28 X Y Z A B'));
  ok('G28 naming all six is a full home and homes C', full('G28 X Y Z A B C') && homesC('G28 X Y Z A B C'));
  ok('G28 C homes C and is not a full home', homesC('G28 C') && !full('G28 C'));
  ok('lower case counts', homesC('g28 c') && full('g28 x y z a b'));
  ok('a partial G28 is neither', !full('G28 X Z') && !homesC('G28 X Z'));
  ok("a comment's letters are not axes: 'G28 ; home C' is a bare G28", full('G28 ; home C') && !homesC('G28 ; home C'));
  ok('G28 O names no C, and a G1 C move is no home', !homesC('G28 O') && !homesC('G1 C5') && !full('G1 C5'));

  // == 2: 'homed' comes from the G28's own 'ok' ==
  console.log("\n2  'homed' is set on the 'ok' of a G28 naming C, not on another command's");
  for (const from of ['no', 'unknown']) {
    fresh({ full: false, c: from });
    await ev('sendCmd')('M114');
    await ev('sendCmd')('G28 C');
    ok(`from '${from}': G28 C sent, state unchanged before its ok`, last() === 'G28 C' && cState() === from, [last(), cState()]);
    rx('ok'); await flush();
    ok(`from '${from}': the earlier M114's ok does not set it`, cState() === from, cState());
    rx('ok'); await flush();
    ok(`from '${from}': the G28 C's own ok sets 'homed'`, cState() === 'homed', cState());
  }
  ok('and leaves the full-home flag alone', homed() === false);
  ok('G28 C sends no RMR:HOMED_ALL marker behind it', !wire.some(w => /HOMED_ALL/.test(w)), wire);
  ok('the chip shows C homed', /C ✓/.test(chip()), chip());

  for (const from of ['no', 'unknown', 'homed']) {
    fresh({ full: false, c: from });
    await ev('sendCmd')('G28');
    rx('ok'); rx('echo:RMR:HOMED_ALL'); rx('ok'); await flush();
    ok(`a bare G28 sets the full-home flag and leaves C '${from}'`, homed() === true && cState() === from, [homed(), cState()]);
  }

  fresh({ full: false, c: 'unknown' });
  viaBridge();
  bridge({ _rmr: 'tx', cmd: 'G28 C', source: 'ws' });   // another client's G28 C, echoed by the bridge
  ok("another client's G28 C, before its ok", cState() === 'unknown');
  rx('ok'); await flush();
  ok("its ok sets 'homed' in this page too", cState() === 'homed', cState());
  webSerial();

  // == 3: 'no' only on firmware evidence, 'unknown' where the page cannot know ==
  console.log("\n3  'no' on firmware evidence, 'unknown' where the page cannot know, unchanged otherwise");
  const cases = [
    ["the firmware's 'start' banner (a reset)", 'no', async () => rx('start')],
    ['echo:MOTOR POWER LOST', 'no', async () => rx('echo:MOTOR POWER LOST')],
    ['the kill() line', 'no', async () => rx(KILL)],
    ["the firmware's C refusal", 'no', async () => rx(REFUSAL)],
    ['a Web Serial connect (resets the board)', 'no', async () => { webSerial(); ev('setConnected')(true); }],
    ['a bridge connect', 'unknown', async () => { viaBridge(); ev('setConnected')(true); }],
    ['M112 sent (the kill line may never come)', 'unknown', async () => ev('sendCmd')('M112')],
    ['the physical E-stop event', 'unknown', async () => bridge({ _rmr: 'estop', pressed: true })],
    ['M18 sent', 'homed', async () => ev('sendCmd')('M18')],
    ['M84 sent', 'homed', async () => ev('sendCmd')('M84')],
    ['M999 sent', 'homed', async () => ev('sendCmd')('M999')],
    ['the motor-power re-home refusal', 'homed', async () => rx(REHOME)],
    ['a disconnect', 'homed', async () => ev('setConnected')(false)],
    ['a keep-out refusal (#285)', 'homed', async () => rx('echo:Move refused: keep-out syringe')],
    ['an Unknown command echo of the words', 'homed', async () => rx('echo:Unknown command: "M118 MOTOR POWER LOST"')],
  ];
  for (const [what, want, act] of cases) {
    fresh({ full: true, c: 'homed' });
    await act(); await flush();
    ok(`${what}: C '${want}'`, cState() === want, cState());
    webSerial(); ev('isConnected = true');
  }
  fresh({ full: true, c: 'homed' });
  await ev('sendCmd')('M112'); rx(KILL); await flush();
  ok("M112 then the kill() line: C 'no'", cState() === 'no', cState());

  // == 4: only 'no' blocks the Syringe block ==
  console.log("\n4  'no' refuses dispense, purge, prime and the plunger jog with nothing sent; 'unknown' does not");
  el('syrStroke').value = '0';   // no stroke guard: the first command would be the plunger section
  for (const [fn, re] of [['runSyringeBlock', /^Dispense refused: C .*not homed/], ['runSyringePurge', /^Purge refused: C .*not homed/],
                          ['runSyringePrime', /^Initial purge refused: C .*not homed/]]) {
    fresh({ full: true, c: 'no' });
    let err = null;
    await ev(fn)(false).catch(e => { err = e; });
    ok(fn + ' throws the C refusal with nothing sent', err && re.test(err.message) && wire.length === 0, [err && err.message, wire]);
  }
  for (const [fn, what] of [['syrPurgeNow', 'Purge'], ['syrPrimeNow', 'Initial purge'], ['plungerMove', 'Plunger']]) {
    fresh({ full: true, c: 'no' });
    ev(fn)(); await flush();
    ok(fn + ': nothing sent, the refusal is logged as an error', wire.length === 0 && errs.some(e => e.startsWith(what) && /not homed/.test(e)) && ev('seqRunning') === false, [wire, errs]);
  }
  fresh({ full: true, c: 'no' });
  ev('seqRunBlock')('syringe'); await flush();
  ok("the Syringe block's Run sends nothing and starts no run", wire.length === 0 && ev('seqRunning') === false, wire);
  ok("its badge says to home C, and the chip shows C locked", /home C/.test(el('badge-syringe').textContent) && chip().includes('C ' + String.fromCodePoint(0x1F512)), [el('badge-syringe').textContent, chip()]);
  ev('globalThis.__enabled = ["syringe", "spin"]');
  ev('globalThis.__seqIsEnabledOrig = seqIsEnabled; seqIsEnabled = id => globalThis.__enabled.includes(id)');
  fresh({ full: true, c: 'no' });
  ev('seqRunAll')(); await flush();
  ok('Run All with the Syringe block refuses before anything is sent', wire.length === 0 && ev('seqRunning') === false && errs.some(e => /Run All refused: C/.test(e)), [wire, errs]);
  ev('globalThis.__enabled = ["spin"]');
  fresh({ full: true, c: 'no' });
  ev('seqRunAll')(); await flush();
  ok('without the Syringe block, C does not gate Run All', ev('seqRunning') === true, ev('seqRunning'));
  await stopRun();
  ev('globalThis.__enabled = ["syringe", "spin"]');
  fresh({ full: true, c: 'unknown' });
  ev('seqRunAll')(); await flush();
  ok("Run All with the Syringe block starts while C is 'unknown'", ev('seqRunning') === true && errs.length === 0, [ev('seqRunning'), errs]);
  await stopRun();
  ev('seqIsEnabled = globalThis.__seqIsEnabledOrig');
  fresh({ full: true, c: 'unknown' });
  ok("'unknown': no 'home C' badge, and the chip shows C ?", !/home C/.test(el('badge-syringe').textContent) && /C \?/.test(chip()), [el('badge-syringe').textContent, chip()]);
  el('plungerPos').value = '12'; el('plungerFeed').value = '300';
  ev('plungerMove')(); await flush();
  ok("'unknown': the plunger jog goes out (the firmware decides)", JSON.stringify(wire) === JSON.stringify(['G90', 'G1 C12.000 F300']), wire);
  fresh({ full: true, c: 'homed' });
  ev('plungerMove')(); await flush();
  ok("'homed': the plunger jog goes out", JSON.stringify(wire) === JSON.stringify(['G90', 'G1 C12.000 F300']), wire);

  // == 5: the firmware's refusal line ==
  console.log('\n5  the firmware refusing a C move fails the run or halts the program, and keeps the full home');
  // After a page reload the C state is unknown, so the page lets the prime through; the firmware refuses.
  fresh({ full: true, c: 'unknown' });
  el('syrPrimeVol').value = '0.5'; el('syrPurgeFeed').value = '60';
  ev('syrPrimeNow')();
  await until(() => last() === 'G91');
  rx('ok');   // G91's
  await until(() => /^G1 C/.test(last() || ''));
  ok('prime sent its plunger move', /^G1 C0\.3979 F60$/.test(last()), last());
  rx(REFUSAL); rx('ok');   // the refused line still gets its ok
  const ended = await until(() => !ev('seqRunning'));
  ok('the run failed at once', ended, ev('seqRunning'));
  ok('the status names the refusal', /C is not homed/.test(status()), status());
  ok('the refusal is logged as an error, with an error toast', errs.some(e => /refused a C move/.test(e)) && toasts.some(t => t.k === 'error' && /home C/.test(t.m)), [errs, toasts]);
  ok("the full-home flag stays set; C is now 'no'", homed() === true && cState() === 'no', [homed(), cState()]);
  await until(() => last() === 'G90', 300);
  ok('relative mode is closed with G90 and no further C move goes out', last() === 'G90' && wire.filter(w => /^G1 C/.test(w)).length === 1, wire);

  fresh({ full: true, c: 'unknown' });
  el('progTextarea').value = ['G90', 'G1 C5 F60', 'M42 P4 S1'].join('\n');
  el('progWaitOk').checked = true;
  ev('progRun')(); await flush();
  ok('program line 1 sent', last() === 'G90', last());
  rx('ok'); await flush();
  ok('program line 2 (the C move) sent', last() === 'G1 C5 F60', last());
  rx(REFUSAL); await flush();
  ok('the program is halted on the refusal line', ev('progRunning') === false && errs.some(e => /^Program halted: .*C is not homed/.test(e)), [ev('progRunning'), errs]);
  rx('ok'); await flush(); await sleep(80);
  ok("the refused line's ok does not send the next line", last() === 'G1 C5 F60', wire);
  ok('the full-home flag stays set', homed() === true);

  fresh({ full: true, c: 'homed' });
  rx(REFUSAL); await flush();
  ok("with nothing running the line is still shown as an error, and C becomes 'no'", errs.some(e => /refused a C move/.test(e)) && homed() === true && cState() === 'no', [errs, cState()]);

  // Over the bridge the refusal faults only the run of the page that sent the C move (owner, 2026-12-02)
  fresh({ full: true, c: 'homed' });
  viaBridge();
  ev('seqRunning = true'); ev('seqAbort = false'); ev('seqFaultReason = null');
  {
    let err = null, done = false;
    const p = ev('seqCmd')('G1 X1').then(() => { done = true; }, e => { err = e; });
    await flush();
    bridge({ _rmr: 'tx', cmd: 'G1 C5', source: 'ws' });   // another client's C move, written first
    bridge({ _rmr: 'tx', cmd: 'G1 X1', source: 'ws' });
    rx(REFUSAL); rx('ok'); await flush();
    ok("bridge, another client's C move refused: this page's step is not failed", err === null && ev('seqRunning') === true && ev('seqFaultReason') === null, [err && err.message, ev('seqFaultReason')]);
    ok("it is warned, not shown as an error, and C is 'no' here too", toasts.some(t => t.k === 'warn' && /Another client's move refused: C is not homed/.test(t.m)) && !errs.some(e => /refused a C move/.test(e)) && cState() === 'no', [toasts, errs, cState()]);
    rx('ok');
    await until(() => done || err !== null, 500);
    ok("its own step then completes on its own 'ok'", done && err === null, err && err.message);
    ev('seqRunning = false'); ev('seqFaultReason = null');
    await p;
  }
  webSerial();
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
