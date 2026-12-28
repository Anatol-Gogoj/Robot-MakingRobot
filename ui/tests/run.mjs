// Runs every UI check against the HTML files in ui/, the folder above this one.
//
//   node ui/tests/run.mjs
//
// A check whose target file is not on this branch is skipped, not failed.
//
// Running this on `main` is EXPECTED to report failures. The checks assert the
// fixed behaviour, so on an unfixed branch they are the reproductions. See
// ui/tests/README.md.
import { existsSync } from 'fs';
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join, basename } from 'path';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const f = name => join(root, name);

const CONTROLLER = f('RMR_Controller.html');
const TOUCH = f('RMR_Touch.html');
const RUN_PLAN = f('src/run_plan.js');

const checks = [
  { issue: '—',   name: 'syntax: RMR_Controller.html',  script: 'syntax-check.mjs',                 args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'syntax: RMR_Touch.html',       script: 'syntax-check.mjs',                 args: [TOUCH],      needs: [TOUCH] },
  { issue: '#48', name: 'ok attribution: Controller',   script: 'ok-attribution.test.mjs',          args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '#48', name: 'ok attribution: Touch',        script: 'ok-attribution.test.mjs',          args: [TOUCH],      needs: [TOUCH] },
  { issue: '#48', name: 'homing indicator: Touch',      script: 'homing-indicator.test.mjs',        args: [TOUCH],      needs: [TOUCH] },
  { issue: '#47', name: 'spin markers: Controller',     script: 'spin-markers.test.mjs',            args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '#47', name: 'spin markers: Touch',          script: 'spin-markers.test.mjs',            args: [TOUCH],      needs: [TOUCH] },
  { issue: '—',   name: 'run log: Controller',          script: 'runlog.test.mjs',                  args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'run log: Touch',               script: 'runlog.test.mjs',                  args: [TOUCH],      needs: [TOUCH] },
  { issue: '—',   name: 'run log: shared block in sync', script: 'runlog-sync.test.mjs',             args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#566', name: 'device presets and run plan', script: 'run-plan.test.mjs',                   args: [RUN_PLAN, CONTROLLER, TOUCH], needs: [RUN_PLAN, CONTROLLER, TOUCH] },
  { issue: '—',   name: 'syringe dose: Controller',      script: 'syringe-dose.test.mjs',            args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'syringe dose: Touch',           script: 'syringe-dose.test.mjs',            args: [TOUCH],      needs: [TOUCH] },
  { issue: '—',   name: 'stamp block: Controller',       script: 'stamp-block.test.mjs',             args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'stamp block: Touch',            script: 'stamp-block.test.mjs',             args: [TOUCH],      needs: [TOUCH] },
  { issue: '—',   name: 'lid angle: Controller',         script: 'lid-angle.test.mjs',               args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'lid angle: Touch',              script: 'lid-angle.test.mjs',               args: [TOUCH],      needs: [TOUCH] },
  { issue: '—',   name: 'UV refusal feedback: Controller', script: 'uv-refusal-feedback.test.mjs',   args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '—',   name: 'UV refusal feedback: Touch',    script: 'uv-refusal-feedback.test.mjs',     args: [TOUCH],      needs: [TOUCH] },
  { issue: '#141', name: 'relays off by firmware: Controller', script: 'relay-off-by-firmware.test.mjs', args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '#141', name: 'relays off by firmware: Touch', script: 'relay-off-by-firmware.test.mjs',  args: [TOUCH],      needs: [TOUCH] },
  { issue: '#182', name: 'seq fault on reset: both pages', script: 'seq-fault-on-reset.test.mjs',    args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#183', name: 'UV index after the cure: both pages', script: 'uv-index-order.test.mjs',   args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#186', name: 'UV relay off after a sent ON: both pages', script: 'uv-relay-flags.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#188', name: 'seq end poll guard: both pages', script: 'seq-end-poll.test.mjs',         args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#187', name: 'homing index search: Controller', script: 'homing-index.test.mjs',         args: [CONTROLLER], needs: [CONTROLLER] },
  { issue: '#191', name: 'lid closed above 120 RPM: both pages', script: 'lid-spin-rule.test.mjs',   args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#218', name: 'panel Start / Stop buttons: both pages', script: 'panel-buttons.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#284', name: 'C homes only on G28 C: both pages', script: 'c-homing.test.mjs',        args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#286', name: 'lid gate refusal and frame marker: both pages', script: 'spin-lid-gate-frame.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#285', name: 'keep-out table and mirror: both pages', script: 'keepout.test.mjs',             args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#290', name: 'firmware homed-state report: both pages', script: 'home-report.test.mjs',     args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#394', name: 'storage towers, full home X Y Z B, beams: both pages', script: 'storage-towers.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#447', name: 'Z crash input lines: both pages', script: 'z-crash.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#567', name: 'low head, speed and lamp guards: both pages', script: 'low-head-guard.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#568', name: 'syringe guard and the head-clearing moves: both pages', script: 'syringe-guard.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#636', name: 'Gripper-B under the syringe rails, and the question before a G28: both pages', script: 'rails.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#542', name: 'both heads, and does the page fit the board: both pages', script: 'heads.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#569', name: 'motor power refusals and the Gripper-B X switch: both pages', script: 'motor-power.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#575', name: 'X and Y held during a run: both pages', script: 'xy-hold.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#398', name: 'override fields match the firmware: both pages', script: 'override-defaults.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#595', name: 'argon lead before the lamp: both pages', script: 'argon-lead.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#594', name: 'commands skipped after a Stop: both pages', script: 'after-stop.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#593', name: 'G28 with a low head, and the lid it leaves: both pages', script: 'g28-rules.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#576', name: 'second lid check before going down: both pages', script: 'lid-recheck.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#616', name: 'chuck angle at rest after the return to the zero angle: both pages', script: 'settle-rest.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#64', name: 'Connect after a Disconnect, a flash or a lost board: both pages', script: 'serial-port.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#564', name: 'shared panels: both pages carry ui/src', script: 'panels-sync.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#564', name: 'Masks tab: both pages', script: 'masks-tab.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#566', name: 'Plan tab: both pages', script: 'plan-tab.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#566', name: 'Run Log with the order of a preset: both pages', script: 'runlog-preset.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#564', name: 'arrow and page keys, Escape, swipe: both pages', script: 'jog-keys.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
  { issue: '#638', name: 'a refusal of the X1P storage tower halts a program: both pages', script: 'x1p-lock.test.mjs', args: [CONTROLLER, TOUCH], needs: [CONTROLLER, TOUCH] },
];

const verbose = process.argv.includes('-v');
let pass = 0, fail = 0, skip = 0;

for (const c of checks) {
  const missing = c.needs.filter(p => !existsSync(p));
  if (missing.length) {
    skip++;
    console.log(`  SKIP  ${c.issue.padEnd(4)} ${c.name}  (no ${missing.map(m => basename(m)).join(', ')} on this branch)`);
    continue;
  }
  const r = spawnSync(process.execPath, [join(here, c.script), ...c.args], { encoding: 'utf8' });
  if (r.status === 0) {
    pass++;
    console.log(`  PASS  ${c.issue.padEnd(4)} ${c.name}`);
  } else {
    fail++;
    console.log(`  FAIL  ${c.issue.padEnd(4)} ${c.name}`);
  }
  if (verbose || r.status !== 0) {
    const out = (r.stdout || '') + (r.stderr || '');
    console.log(out.split('\n').map(l => '          ' + l).join('\n'));
  }
}

console.log(`\n${pass} passed, ${fail} failed, ${skip} skipped`);
process.exit(fail ? 1 : 0);
