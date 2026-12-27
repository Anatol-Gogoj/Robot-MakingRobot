// The keyboard rule of both pages (issue #564). The arrow and page keys jog the machine, so they may do that only on
// the jog tab, with no field in focus, no dialog open, and nothing running, paused or on hold in this page. Before, they
// jogged on every tab and in the middle of a run: one Page Down to scroll the Run Log lowered the head by the jog step.
// Everywhere else the browser keeps the key, to scroll. Escape stays the E-STOP in every one of those states, but not
// while a field has the focus. In the Touch page a swipe must not change the tab under a dialog.
//
//   node ui/tests/jog-keys.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const flush = () => new Promise(r => setTimeout(r, 0));
const Keys = { ArrowLeft: 'X-', ArrowRight: 'X', ArrowUp: 'Y-', ArrowDown: 'Y', PageUp: 'Z-', PageDown: 'Z' };

for (const FILE of process.argv.slice(2)) {
  const { ev, el, document } = loadUI(FILE), touch = /Touch/.test(FILE), home = touch ? 'jog' : 'manual';
  console.log(`\n=== ${FILE.split(/[\\/]/).pop()} ===`);
  const sent = ev('globalThis.__sent = []');
  ev('isConnected = true');
  ev('sendCmd = (c) => { globalThis.__sent.push(c); }');
  ev('stepSize = 10');
  const press = (key, more) => { sent.length = 0; let kept = false; document.fire('keydown', Object.assign({ key, repeat: false, preventDefault() { kept = true; } }, more)); return { sent: sent.slice(), kept }; };
  const refused = () => Object.keys(Keys).filter(k => { const r = press(k); return r.sent.length || r.kept; });
  const stops = () => { const r = press('Escape'); return r.sent.join() === 'M112' && r.kept; };
  // A state in which no key may jog, and Escape must stop.
  const state = (name, on, off) => {
    on();
    ok(`${name}: no arrow or page key jogs, and the browser keeps them`, refused().length === 0, refused());
    ok(`${name}: Escape is the E-STOP`, stops(), press('Escape'));
    on();                                    // the E-STOP may have ended it
    ok(`${name}: still refused after that`, refused().length === 0, refused());
    off();
    ok(`${name}: afterwards the keys jog again`, press('PageDown').sent.length === 3, press('PageDown'));
  };

  ev('switchTab')(home);
  for (const [key, move] of Object.entries(Keys)) {
    const r = press(key);
    ok(`${key} jogs once on the jog tab`, r.kept && r.sent.length === 3 && r.sent[0] === 'G91' && r.sent[2] === 'G90' && r.sent[1].startsWith('G1 ' + move + '10 '), r);
  }
  let r = press('PageDown', { repeat: true });
  ok('a key that is held down sends nothing more', r.sent.length === 0 && r.kept, r);
  r = press('a');
  ok('any other key is left alone', !r.sent.length && !r.kept, r);
  ok('Escape sends M112', stops());

  const tabs = touch ? ev('tabNames').filter(t => t !== 'jog') : ['sequencer', 'runlog', 'plan', 'masks'];
  ok('the Plan and the Masks tab are among them', tabs.includes('plan') && tabs.includes('masks'), tabs);
  for (const t of tabs) state(`tab ${t}`, () => ev('switchTab')(t), () => ev('switchTab')(home));

  for (const tag of ['INPUT', 'TEXTAREA', 'SELECT']) {
    document.activeElement = { tagName: tag };
    ok(`a focused ${tag}: no key jogs`, refused().length === 0, refused());
    // As before: Escape does nothing in a field. A dropdown counts as a field in the Touch page only.
    const works = tag === 'SELECT' && !touch;
    ok(`a focused ${tag}: Escape ${works ? 'is the E-STOP' : 'does nothing'}`, works ? stops() : press('Escape').sent.length === 0, press('Escape'));
    document.activeElement = { tagName: 'BODY' };
  }
  ok('the keys jog again once the field lost the focus', press('ArrowUp').sent.length === 3);

  state('a sequencer run or a single block', () => ev('seqRunning = true'), () => ev('seqRunning = false'));
  state('a program', () => ev('progRunning = true'), () => ev('progRunning = false; progPaused = false'));
  state('a paused program', () => ev('progRunning = true; progPaused = true'), () => ev('progRunning = false; progPaused = false'));
  const log = ev('rmrLog');
  log.createDevice({ id: 'P-1', material: 'test', thicknessUm: 70, targetLayers: 3, rpm: 1000, holdS: 50, cureS: 30, dispenseMl: 0.05, firstElectrode: 'P' });
  state('a Run Log hold', () => log.requestHold('hold', ''), () => log.resume());
  // The panel's own dialog, on the jog tab too: no tab opens one there today, but the rule must not depend on that.
  state('a dialog of the panels', () => ev('panelsCall = (n) => (n === "dialogOpen" ? true : undefined)'), () => ev('panelsCall = () => undefined'));

  if (touch) {
    state('the servo sheet', () => ev('activeServoSheet = 0'), () => ev('activeServoSheet = null'));
    const swipe = (dx, between) => {
      el('tabContent').fire('touchstart', { touches: [{ clientX: 500, clientY: 100 }] });
      if (between) between();
      el('tabContent').fire('touchend', { changedTouches: [{ clientX: 500 + dx, clientY: 105 }] });
      return ev('tabNames[currentTabIndex]');
    };
    const dialog = on => ev(`panelsCall = (n) => (n === "dialogOpen" ? ${on} : undefined)`);
    ok('a swipe opens the next tab', swipe(-100) === 'plan', ev('tabNames[currentTabIndex]'));
    dialog(true);
    ok('no swipe while a dialog is open', swipe(100) === 'plan' && swipe(-100) === 'plan');
    ok('nor one that began under a dialog', swipe(100, () => dialog(false)) === 'plan');
    ok('nor one that a dialog interrupts', swipe(100, () => dialog(true)) === 'plan');
    dialog(false);
    ok('afterwards a swipe works again', swipe(100) === 'jog', ev('tabNames[currentTabIndex]'));
    ev('activeServoSheet = 0');
    ok('no swipe while the servo sheet is open', swipe(-100) === 'jog');
    ev('activeServoSheet = null');
  }
  await flush();
}

console.log(fails ? `\n${fails} check(s) failed` : '\nall checks passed');
process.exit(fails ? 1 : 0);
