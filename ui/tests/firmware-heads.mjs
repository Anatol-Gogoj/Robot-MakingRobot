// What a firmware build for each head has in Configuration_adv.h and Configuration.h (#542). Shared by the tests.
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const marlin = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'firmware', 'Marlin-2.1.2.7', 'Marlin');
const read = name => readFileSync(join(marlin, name), 'utf8').replace(/\r\n/g, '\n');
const bare = text => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
export const HEAD_MACROS = { A: 'RMR_HEAD_GRIPPER_A', B: 'RMR_HEAD_GRIPPER_B' };
export const configAdv = () => read('Configuration_adv.h');

// The head that this text of Configuration_adv.h selects: 'A', 'B' or null
export function selectedHead(adv) {
  const m = /^#define RMR_HEAD[ \t]+(\w+)[ \t]*$/m.exec(bare(adv));
  return m ? Object.keys(HEAD_MACROS).find(h => HEAD_MACROS[h] === m[1]) || null : null;
}
// The same text with the other head selected, as on the first-day branch
export function withHead(adv, head) {
  const out = adv.replace(/^(#define RMR_HEAD[ \t]+)\w+/m, '$1' + HEAD_MACROS[head]);
  if (selectedHead(out) !== head) throw new Error('RMR_HEAD not found in Configuration_adv.h');
  return out;
}
// { limits: { X, Y, Z, B }, yOffset } of a build for one head, whichever head the text selects.
export function headBuild(adv, head) {
  const block = /^#if RMR_HEAD == RMR_HEAD_GRIPPER_B\n([\s\S]*?)^#elif RMR_HEAD == RMR_HEAD_GRIPPER_A\n([\s\S]*?)^#else\n/m.exec(bare(adv).replace(/[ \t]+$/gm, ''));
  if (!block) throw new Error('the #if RMR_HEAD block with the offsets was not found in Configuration_adv.h');
  const texts = [block[head === 'B' ? 1 : 2], bare(read('Configuration.h'))];   // the head's block replaces Configuration.h's value
  const value = name => {
    for (const t of texts) {
      const m = new RegExp('^[ \\t]*#define[ \\t]+' + name + '[ \\t]+(\\S.*?)[ \\t]*$', 'm').exec(t);
      if (!m) continue;
      const sum = m[1].replace(/[A-Za-z_]\w*/g, w => '(' + value(w) + ')');
      if (!/^[-+*/().\d\s]+$/.test(sum)) throw new Error(name + ' is not a sum: ' + m[1]);
      return Function('return ' + sum.replace(/--/g, '- -'))();
    }
    throw new Error(name + ' is not defined');
  };
  const range = axis => [value(axis + '_MIN_POS'), value(axis + '_MAX_POS')];
  return { limits: { X: range('X'), Y: range('Y'), Z: range('Z'), B: range('J') }, yOffset: value('RMR_HEAD_Y_OFFSET') };
}
