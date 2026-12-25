// Connect works again after a Disconnect, a flash or a lost board, without a page reload (issue #64).
//
// Both pages, on Web Serial, against a fake port that follows the Web Serial specification: close() cancels the readable
// and aborts the writable stream and is refused while one of them is locked, open() on an open port is refused, and a lost
// board errors the streams. No real board is used. The page's timers run ten times as fast.
//
//   node ui/tests/serial-port.test.mjs ui/RMR_Controller.html ui/RMR_Touch.html
import { loadUI } from './harness.mjs';

let fails = 0;
const ok = (n, c, got) => { console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : `   [got ${JSON.stringify(got)}]`)); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (f, ms = 3000) => { const t0 = Date.now(); while (!f() && Date.now() - t0 < ms) await sleep(2); return !!f(); };
const FAST = 10;
const unhandled = [];
process.on('unhandledRejection', e => unhandled.push(String(e && e.message)));

class PortError extends Error { constructor(name, msg) { super(msg); this.name = name; } }
const notChosen = () => new PortError('NotFoundError', 'No port selected by the user.');

class FakePort {
  constructor() { this.state = 'closed'; this.gone = false; this.busy = false; this.fatal = false; this.stuck = this.hangsOpening = this.hangsClosing = false; this.openDelay = 0; this.opens = 0; this.sent = []; this.r = this.w = null; }
  async open() {
    if (this.state !== 'closed') throw new PortError('InvalidStateError', 'The port is already open.');
    if (this.gone || this.busy) throw new PortError('NetworkError', 'Failed to open serial port.');
    this.state = 'opening';
    await sleep(this.openDelay);
    if (this.hangsOpening) await new Promise(r => { this.openLate = r; });
    this.state = 'opened'; this.fatal = false; this.opens++;
  }
  get readable() {
    if (this.r || this.state !== 'opened' || this.fatal) return this.r;
    const me = this;
    return this.r = new ReadableStream({
      start(c) { me.rc = c; },
      async cancel() { if (me.stuck) await new Promise(r => { me.unstick = r; }); await sleep(3); me.r = null; },
    }, { highWaterMark: 0 });
  }
  get writable() {
    if (this.w || this.state !== 'opened' || this.fatal) return this.w;
    const me = this;
    return this.w = new WritableStream({ write(b) { me.sent.push(new TextDecoder().decode(b).trim()); }, async abort() { me.w = null; }, async close() { me.w = null; } });
  }
  async close() {
    if (this.state !== 'opened') throw new PortError('InvalidStateError', 'The port is already closed.');
    this.state = 'closing';
    if (this.hangsClosing) await new Promise(() => {});
    try { await Promise.all([this.r && this.r.cancel(), this.w && this.w.abort()]); } catch (e) { this.state = 'opened'; throw e; }
    this.state = 'closed';
  }
  text(s) { this.rc.enqueue(new TextEncoder().encode(s)); }
  readError() { const c = this.rc; this.r = null; c.error(new PortError('FramingError', 'A framing error has occurred.')); }   // the port stays open
  lose() { this.gone = this.fatal = true; const c = this.rc; this.r = this.w = null; c.error(new PortError('NetworkError', 'The device has been lost.')); }
}

const PORT_HELP = 'The port did not open. Close other pages and programs that use the Mega. If that does not help, unplug its USB cable, plug it in and reload this page.';
const LINK_LOST = /^The USB link dropped, or the board was flashed or reset\..* [Pp]ress Connect and choose the port again\..*power dip/;
const READ_FAILED = /^Reading from the USB port failed\..* [Pp]ress Connect and choose the port again\.$/;

async function page(file) {
  const touch = /Touch/.test(file);
  console.log(`\n=== ${file.split(/[\\/]/).pop()} ===`);
  async function fresh() {
    const { ctx, ev, el } = loadUI(file);
    ctx.setTimeout = (f, ms, ...a) => setTimeout(f, (ms || 0) / FAST, ...a);
    const p = { ev, el, toasts: [], errs: [], infos: [], states: [], lines: [], chooser: null };
    ctx.__p = p;
    ev(`showToast = (m, t) => { __p.toasts.push([t, m]); }; logErr = m => { __p.errs.push(m); }; logInfo = m => { __p.infos.push(m); };
        homeQuery = () => {}; autoReportTick = () => {}; globalThis.__pl = processLine; processLine = l => { __p.lines.push(l); };
        { const sc = setConnected; setConnected = s => { __p.states.push(s); return sc(s); }; }`);
    if (!touch) el('transportSel').value = 'serial';
    el('baudRate').value = '250000';
    ctx.navigator.serial.requestPort = async () => { const c = p.chooser; if (c instanceof Error) throw c; return typeof c === 'function' ? c() : c; };
    p.on = () => ev('isConnected');
    p.click = () => ev('toggleConnection')();
    p.toasted = re => p.toasts.filter(t => (re instanceof RegExp ? re.test(t[1]) : t[1] === re));
    p.start = async port => { p.chooser = port; await p.click(); await until(() => p.on()); };
    p.works = async port => {   // both directions
      port.sent.length = 0; p.lines.length = 0;
      await ev('sendCmd')('M115');
      if (port.state === 'opened' && port.rc) try { port.text('start\n'); } catch (e) {}
      await until(() => p.lines.length, 300);
      return p.on() && port.state === 'opened' && port.sent.includes('M115') && p.lines.join() === 'start';
    };
    return p;
  }
  let p, a, b;

  console.log('\n1  Disconnect, then Connect');
  p = await fresh(); a = new FakePort(); await p.start(a);
  ok('connected, and lines go both ways', await p.works(a), [p.on(), a.state, a.sent, p.lines]);
  a.text('echo:half a li'); await sleep(10);
  await p.click();
  ok('Disconnect: the port is really closed', !p.on() && a.state === 'closed', [p.on(), a.state]);
  ok('...and nothing is logged as an error', p.errs.length === 0, p.errs);
  await p.click();
  ok('Connect works without a reload, and the half line of before is gone', await p.works(a), [p.on(), a.state, p.lines, p.errs]);
  p.click(); p.chooser = a; await sleep(0); await p.click(); await until(() => a.state === 'closed');
  ok('two quick clicks on Disconnect: closed, no error', !p.on() && a.state === 'closed' && p.errs.length === 0, [p.on(), a.state, p.errs]);

  p = await fresh(); a = new FakePort(); await p.start(a);
  p.ev('disconnect')(); p.chooser = a; await p.ev('connectSerial')();
  ok('Connect while the Disconnect is still closing the port: it waits its turn', await p.works(a), [p.on(), a.state, p.errs]);

  console.log('\n2  one read error, the board still there');
  p = await fresh(); a = new FakePort(); await p.start(a);
  a.readError(); await until(() => p.states.length === 2);
  ok('the page says disconnected, and why, in the console and the toast', !p.on() && p.errs.some(m => READ_FAILED.test(m)) && p.toasted(READ_FAILED).length === 1, [p.errs, p.toasts]);
  ok('...and closes the port at once', await until(() => a.state === 'closed', 150), a.state);
  if (touch) ok('it connects again by itself', await until(() => p.on(), 1500), p.errs);
  else await p.click();
  ok('the connection works', await p.works(a), [p.on(), a.state, p.errs]);

  console.log('\n3  the board goes away and comes back');
  p = await fresh(); a = new FakePort(); b = new FakePort(); await p.start(a);
  a.lose(); await until(() => !p.on());
  ok('said once, as a lost link', p.states.join() === 'true,false' && p.toasted(LINK_LOST).length === 1, [p.states, p.toasts]);
  await p.start(b);
  ok('Connect at once works', await p.works(b), [p.on(), b.state, p.errs]);
  p.states.length = 0;
  await sleep(1700);   // 17 s for the page: past every retry (2 + 4 + 8 s)
  ok('...and 17 s later the connection still stands', p.states.length === 0 && b.opens === 1 && await p.works(b), [p.states, b.opens, b.state]);

  console.log('\n4  another program holds the port');
  p = await fresh(); a = new FakePort(); a.busy = true; p.chooser = a; await p.click();
  ok('the console and the toast say what to do, in the same words', !p.on() && p.errs.includes(PORT_HELP) && p.toasted(PORT_HELP).length === 1 && p.toasted(PORT_HELP)[0][0] === 'error', [p.errs, p.toasts]);
  ok('the browser\'s own words are in the console', p.infos.some(m => /Failed to open serial port/.test(m)), p.infos);
  a.busy = false; await p.click();
  ok('once it is free, Connect works', await p.works(a), [p.on(), a.state]);

  console.log('\n5  the list of ports is closed');
  p = await fresh(); p.chooser = notChosen(); await p.click();
  ok('"No port was chosen." as information, not as an error', p.errs.length === 0 && p.infos.includes('No port was chosen.') && p.toasted('No port was chosen.')[0]?.[0] === 'info', [p.errs, p.infos, p.toasts]);
  a = new FakePort(); await p.start(a); p.states.length = 0;
  p.chooser = notChosen(); await p.ev('connectSerial')();   // the list was open while a retry connected
  ok('closed while connected: the connection stays', p.states.length === 0 && await p.works(a), [p.states, a.state]);
  b = new FakePort(); p.chooser = b; await p.ev('connectSerial')();
  ok('another port chosen while connected: the first is closed, a run is failed once, the second works',
     a.state === 'closed' && p.states.join() === 'false,true' && await p.works(b), [a.state, p.states, b.state]);
  a = new FakePort(); a.busy = true; p.chooser = a; await p.ev('connectSerial')();
  ok('...and if that one does not open, the page says disconnected', !p.on() && b.state === 'closed', [p.on(), b.state]);

  console.log('\n6  the pipe never ends');
  p = await fresh(); a = new FakePort(); b = new FakePort(); await p.start(a); a.stuck = true;
  const t0 = Date.now(); await Promise.race([p.click(), sleep(2000)]); const took = Date.now() - t0;
  ok('Disconnect goes on after its limit, and logs that the port is not closed yet', !p.on() && took >= 90 && took < 1500 && a.state === 'opened' && p.errs.some(m => /^The USB port is not closed yet/.test(m)), [p.on(), took, a.state, p.errs]);
  await p.start(b);
  ok('another port still connects', await p.works(b), [p.on(), b.state, p.errs]);
  if (a.unstick) a.unstick();
  ok('the first is closed as soon as the browser lets it go', await until(() => a.state === 'closed', 500) && p.on(), a.state);
  p = await fresh(); a = new FakePort(); b = new FakePort(); await p.start(a); a.hangsClosing = true;
  await Promise.race([p.click(), sleep(2000)]); await p.start(b);
  ok('a close that never ends does not hold up another port either', await p.works(b) && p.errs.includes('The USB port is still closing.'), [p.on(), b.state, p.errs]);
  p = await fresh(); a = new FakePort(); b = new FakePort(); a.hangsOpening = true; p.chooser = a;
  p.click(); await sleep(20); p.chooser = b; await Promise.race([p.click(), sleep(3000)]);
  ok('a port that never opens: said after 10 s, and the right port connects then', p.errs.includes(PORT_HELP) && await p.works(b), [p.on(), b.state, p.errs]);
  if (a.openLate) a.openLate();
  ok('...and if it opens late, it is closed', await until(() => a.opens === 1 && a.state === 'closed', 500) && p.on(), [a.opens, a.state]);
  p = await fresh(); a = new FakePort(); Object.defineProperty(a, 'writable', { get: () => null }); p.chooser = a; await p.click();
  ok('a port that is lost right after it opened is closed again', !p.on() && a.state === 'closed', [p.on(), a.state]);

  console.log('\n7  a run in progress');
  p = await fresh(); a = new FakePort(); await p.start(a);
  p.ev('globalThis.__f = []; { const sf = seqFault; seqFault = (...a) => { __f.push(String(a[0])); return sf(...a); }; }');
  p.el('homeAll').checked = true; p.el('homeSpin').checked = false;
  p.ev('seqRunBlock')('homing');
  await until(() => a.sent.length); p.ev('__pl')('ok');
  ok('a Homing run waits for its G28', await until(() => a.sent.includes('G28')) && p.ev('seqRunning') === true, a.sent);
  p.states.length = 0; a.lose(); await until(() => !p.on());
  p.chooser = b = new FakePort(); await p.click();
  ok('a lost board and the Connect after it: the run has failed, once', await until(() => !p.ev('seqRunning'), 1000) && p.states.join() === 'false,true' && p.ev('__f.length') === 1 && /^disconnected during the run/.test(p.ev('__f[0]')) && !b.sent.includes('G28'), [p.states, p.ev('__f'), b.sent]);

  if (touch) {
    console.log('\n8  the automatic retry');
    p = await fresh(); a = new FakePort(); await p.start(a); a.lose(); await until(() => !p.on());
    a.gone = false;
    ok('the same port comes back: connected again', await until(() => p.on(), 1500) && await p.works(a), [p.on(), a.state]);
    p.toasts.length = 0; a.lose(); await until(() => !p.on());
    await until(() => p.toasted(/^Reconnect failed/).length, 3000);
    ok('it stays away: three tries, then it says to press Connect', p.toasted(/^Reconnecting/).length === 3 && p.toasted(/^Reconnect failed\. Press Connect/).length === 1, p.toasts);

    p = await fresh(); a = new FakePort(); await p.start(a); a.readError(); await until(() => !p.on());
    await p.ev('disconnect')(); await sleep(1700);
    ok('Disconnect during the wait ends the retries', !p.on() && a.state === 'closed' && a.opens === 1 && p.toasted(/^Reconnect/).length === 1, [p.on(), a.state, a.opens, p.toasts]);

    const late = [];
    await Promise.all([...Array(16).keys()].map(async k => {   // the error reaches the page k microtasks before the Disconnect
      const q = await fresh(), c = new FakePort(); await q.start(c);
      c.readError(); for (let i = 0; i < k; i++) await null;
      q.ev('disconnect')(); await sleep(1700);
      if (q.on() || c.state !== 'closed' || c.opens !== 1 || q.errs.some(m => /Reconnect failed/.test(m))) late.push([k, q.on(), c.state, c.opens, q.errs]);
    }));
    ok('Disconnect at the moment of the error: no retry starts after it', late.length === 0, late);

    p = await fresh(); a = new FakePort(); await p.start(a); a.readError(); await until(() => !p.on());
    a.busy = true; await p.click(); a.busy = false; await sleep(1700);
    ok('a Connect that fails ends them too', !p.on() && a.opens === 1 && p.toasted(PORT_HELP).length === 1, [p.on(), a.opens, p.toasts]);

    p = await fresh(); a = new FakePort(); await p.start(a); a.openDelay = 60; a.readError(); await until(() => a.state === 'closed'); await until(() => a.state === 'opening', 1500);
    p.chooser = a; await p.click(); await sleep(100);
    ok('Connect while a retry is opening the same port: connected, no error', await p.works(a) && !p.errs.some(m => !READ_FAILED.test(m)), [p.on(), a.state, p.errs]);
    p.ev('disconnect')(); await until(() => a.state === 'closed');
    ok('...and Disconnect closes it', a.state === 'closed' && !p.on(), a.state);
  } else {
    console.log('\n8  a bridge retry still waiting');
    p = await fresh(); p.ev(`globalThis.__ws = 0; globalThis.WebSocket = class { constructor() { __ws++; setTimeout(() => this.onclose(), 1); } close() {} }`);
    p.el('transportSel').value = 'ws'; await p.click(); await sleep(20);
    p.el('transportSel').value = 'serial'; a = new FakePort(); await p.start(a);
    await sleep(400);
    ok('it does not take the USB connection down', p.ev('__ws') === 1 && p.ev('useWS') === false && await p.works(a), [p.ev('__ws'), p.ev('useWS'), a.sent]);
    p = await fresh(); p.ev('connectWS = () => { useWS = true; }'); a = new FakePort(); a.openDelay = 30; p.chooser = a;
    const slow = p.click(); await sleep(10); p.el('transportSel').value = 'ws'; p.ev('connect')(); await slow;
    ok('switched to the bridge while the USB port was opening: that port is closed again', a.state === 'closed' && !p.on(), [a.state, p.on()]);
    p = await fresh(); p.ev(`globalThis.WebSocket = { OPEN: 1 }; connectWS = () => { useWS = true; ws = { readyState: 1, send() {}, close() {} }; setConnected(true); }`);
    a = new FakePort(); b = new FakePort(); await p.start(a); a.hangsClosing = true;
    a.readError(); await until(() => !p.on());   // the page says disconnected at once, the port is still closing
    p.chooser = b; const waiting = p.click(); await sleep(5);
    p.el('transportSel').value = 'ws'; p.states.length = 0; await p.click(); await waiting;
    ok('switched to the bridge while a USB Connect still waited for a close: the bridge link stays, the USB port is not opened', p.on() && p.states.join() === 'true' && b.opens === 0, [p.on(), p.states, b.opens]);
  }

  console.log('\n9  the Pi bridge without a board');
  p = await fresh(); p.ev('useWS = true; globalThis.WebSocket = { OPEN: 1 }; ws = { readyState: 1, send() {}, close() {} }; setConnected(true)');
  const status = serial => p.ev('handleWSMessage')(JSON.stringify({ _rmr: 'status', serial, port: 'x' }));
  const warned = () => p.toasts.filter(t => t[0] === 'warn' && /bridge has no link/.test(t[1])).length, back = () => p.toasted(/link to the board again/).length;
  status('open');
  ok('open from the start: no toast', p.toasts.length === 0, p.toasts);
  status('closed'); status('closed'); status('closed');
  ok('closed three times: one warning', warned() === 1, p.toasts);
  status('open'); status('open');
  ok('open again: said once', back() === 1 && warned() === 1, p.toasts);
  status('closed');
  ok('the next loss warns again', warned() === 2, p.toasts);
  p.ev(`globalThis.WebSocket = class { constructor() { this.readyState = 1; } send() {} close() {} }; WebSocket.OPEN = 1; connectWS()`);
  p.ev('ws.onopen(); ws.onclose(); connectWS(); ws.onopen()'); status('closed');
  ok('the link to the bridge drops and comes back, still no board: warned again', warned() === 3, p.toasts);
  p.ev('ws.onclose(); connectWS(); ws.onopen()'); status('open');
  ok('...and with the board back it says so', back() === 2, p.toasts);
  await p.ev('disconnect')(); p.toasts.length = 0;
  p.ev('useWS = true; ws = { readyState: 1, send() {}, close() {} }; setConnected(true)'); status('closed');
  ok('a new connection to a bridge without a board warns too', warned() === 1, p.toasts);
}


for (const f of process.argv.slice(2)) await page(f);
ok('no promise was left to fail unseen', unhandled.length === 0, unhandled);
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
process.exit(fails ? 1 : 0);
