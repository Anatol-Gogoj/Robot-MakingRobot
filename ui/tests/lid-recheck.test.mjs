// The second lid check of Dispense, Purge, Lower and Stamp (follow-up of issue #576).
//
// A page counts a lid move as done when it is sent. The firmware may refuse it up to 30 s later, because the chuck still
// turns (#576). So another page opens the lid, this page starts a block that lowers something over the chuck, the first
// lid check passes, and then 'Lid refused:' says the lid is still closed. Each block therefore looks again right before
// it goes down, and the Stamp block before it goes to the pick as well.
//
//   node ui/tests/lid-recheck.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI, HOLD, RELEASE } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const REFUSED = 'echo:Lid refused: chuck still turning at 240.00 RPM after 30 s; lid left at 115 deg';
const LOWER = /^G1 B(?!0(?:\.0+)? )/;   // B to anything but 0

for (const FILE of process.argv.slice(2)) {
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const { ev, el, document } = loadUI(FILE);
  const wire = ev('globalThis.__wire = []'), errs = ev('globalThis.__errs = []');
  ev(`globalThis.WebSocket = { OPEN: 1 }; confirm = () => true; showToast = () => {}; homeQuery = () => {};
      ws = { readyState: 1, send: c => { if (String(c)[0] !== '{') globalThis.__wire.push(String(c)); } }; useWS = true; isConnected = true;
      { const le = logErr; logErr = m => { globalThis.__errs.push(String(m)); return le(m); }; }`);
  const bridge = (cmd, source = 'ws') => ev('handleWSMessage')(JSON.stringify({ _rmr: 'tx', cmd, source }));
  const rx = l => ev('handleWSMessage')(l);
  el('syrStroke').value = '0'; el('syrDwell').value = '0'; el('syrPos').value = '250'; el('syrPurgeVol').value = '1';
  el('stampGrabDelay').value = '0'; el('stampHold').value = '0';
  document.querySelector('input[name="stampSide"][value="left"]').checked = true;
  const starts = { Dispense: () => ev('seqRunBlock')('syringe'), Purge: () => ev('syrPurgeNow')(), Lower: () => ev('syrLower')(), Stamp: () => ev('seqRunBlock')('stamp') };

  // Runs one block while another page's lid opening is still unanswered. `first` is what the firmware prints for it.
  // `during(cmd)` runs before a command of this page is answered.
  async function run(name, first, during = () => {}) {
    ev('wsOwnPending = []; seqRunning = false; seqAbort = false; seqFaultReason = null; seqWaiter = null; seqIdleHeld = false');
    ev('okLedgerReset')(); ev('seqSetHomed')(true, 'test'); ev('seqSetCHome')('homed', 'test'); ev("homeReport = 'no'");
    ev('lidLastDeg = 115'); wire.length = errs.length = 0;
    let echoed = 0, answered = 0;
    const echo = () => { while (echoed < wire.length) bridge(wire[echoed++]); };
    // The other page opens the lid, and this page now counts it as open. A block that starts with the X and Y hold
    // (#575) makes its first lid check after the hold's 'ok', so there the opening comes just behind the hold.
    const held = name === 'Dispense' || name === 'Stamp';
    if (held) { starts[name](); await sleep(3); echo(); }
    bridge('M280 P1 S30 T800', 'other');
    const counted = ev('lidLastDeg');
    if (held) { rx('ok'); answered++; } else starts[name]();
    await sleep(3); echo();
    const sentBefore = wire.filter(c => c !== HOLD).length;   // the block's own first command: its first check has passed
    if (first) rx(first);
    rx('ok');                                          // the lid move's own answer
    for (let i = 0; i < 2000 && (answered < wire.length || ev('seqRunning')); i++) {
      echo();
      if (answered < wire.length) {
        const c = wire[answered++];
        during(c);
        if (c === 'M114') rx('X:385.00 Y:0.00 Z:0.00 A:0.00 B:0.00 C:5.00 Count X:0 Y:0 Z:0 A:0 B:0 C:0');
        rx('ok');
      }
      await sleep(1);
    }
    return { counted, sentBefore, cmds: [...wire], status: String(el('seqStatus').innerHTML), err: errs.join(' | ') };
  }

  for (const name of Object.keys(starts)) {
    const good = await run(name, null);
    ok(`${name}: with the lid really opened it runs to its end`, good.counted === 30 && /complete|lowered|purged/i.test(good.status) && good.cmds.some(c => (name === 'Stamp' ? /^G1 Z167/ : LOWER).test(c)), good);
    const r = await run(name, REFUSED);
    ok(`${name}: the block had started before the refusal came`, r.counted === 30 && r.sentBefore === 1, r);
    ok(`${name}: refused lid opening, so nothing goes down over the chuck`, !r.cmds.some(c => LOWER.test(c) || /^G1 Z(?!0 )/.test(c) || /^G1 X(607|111)/.test(c)) && /lid was last commanded closed \(115 deg/.test(r.err), r);
    const last = r.cmds.at(-1) === RELEASE ? r.cmds.at(-2) : r.cmds.at(-1);
    ok(`${name}: ...it stops with the head up and the way cleared, and sends nothing more`, last === 'M400' && r.cmds.includes('G1 Z0 F3000'), r.cmds);
  }
  // The lid closes while the stamp picks
  const late = await run('Stamp', null, c => { if (c === 'M280 P0 S90') bridge('M280 P1 S115', 'other'), rx('ok'); });
  ok('Stamp: another page closes the lid during the pick: stopped over the chuck with the head up and Y at the rear',
     late.cmds.includes('G1 Z41 F3000') && late.cmds.at(-2) === 'G1 X111 F24000' && late.cmds.at(-1) === RELEASE && /Stamp stopped: the lid was last commanded closed/.test(late.err), late);
}

console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
