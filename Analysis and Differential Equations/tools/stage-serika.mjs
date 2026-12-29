// Stage only the Part VII material selected for the seven-part sample.
// The edition, the artwork and the full book remain untouched.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const output = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(output));
const course = 'Book/Harmonic Analysis/';
const hash = buffer => createHash('sha256').update(buffer).digest('hex');
const get = filename => readFileSync(join(workspace, filename));
const index = name => readFileSync(join(output, 'inventory', name + '.csv'), 'utf8')
  .trimEnd().split(/\r?\n/).slice(1).map(line => line.split(','));
const inputs = index('inputs').filter(row => row[2] === 'HA');
const figures = index('assets').filter(row => row[3] === 'figure' && row[1] === 'HA');
const files = new Map();

function chapter(name) {
  const record = inputs.find(row => row[7] === name);
  assert(record && record[5].startsWith(course + 'chapters/serika/'), name);
  const data = get(record[5]);
  assert.equal(hash(data), record[11], record[5] + ' changed since the inventory');
  return data.toString('utf8');
}

// Keep the actual opener and its page break, without opening the theory group.
const first = chapter('1'), eighth = chapter('8'), set = chapter('');
const opener = eighth.match(/^[\s\S]*?^\\clearpage[ \t]*\r?\n/m)?.[0];
assert(opener && opener.includes('\\HABriefing') && !opener.includes('\\begingroup'));
const answers = [...set.matchAll(/^\\end\{solution\}[ \t]*\r?\n/gm)];
assert.equal(answers.length, 38);
const tail = set.match(/^\\end\{HAexercises\}\s*\\clearpage\s*\\endgroup\s*$/m)?.[0];
assert(tail);
const sample = set.slice(0, answers[2].index + answers[2][0].length)
  .replace('% Source PDF, p. 89','\\clearpage\n% Source PDF, p. 89') + tail;
assert.deepEqual([...sample.matchAll(/\\begin\{HAexercise\}\{(.*?)\}/g)].map(m=>m[1]),['C.1','C.2','C.3']);
assert.equal([...sample.matchAll(/\\HAExerciseGroup\{/g)].length,1);
assert.equal([...first.matchAll(/\\begin\{HAexercise\}/g)].length,18);
files.set('chapters/sample/HA-01.tex',first);
files.set('chapters/sample/HA-08.tex',opener);
files.set('chapters/sample/HA-C.tex',sample);

for (const source of [first,opener,sample]) {
  const stack = [];
  for (const [,cmd,name] of source.replace(/(?<!\\)%.*/g,'')
    .matchAll(/\\(begin|end)(?:\{([^}]+)\}|group\b)/g)) {
    if (cmd === 'begin') stack.push(name ?? 'group');
    else assert.equal(stack.pop(),name ?? 'group');
  }
  assert.equal(stack.length,0);
  for (const [,figure] of source.matchAll(/^\\input\{(figures\/[a-z0-9-]+)\}/gm)) {
    const target = figure + '.tex';
    const row = figures.find(r=>r[5]===target);
    assert(row && row[4] === course + target,target);
    const data = get(row[4]);
    assert.equal(hash(data),row[7],target);
    files.set(target,data);
  }
}
assert.equal(files.size,12,'Expected three samples and nine figure inputs');
for (const file of ['config/ha-notes.sty','config/ha-study.sty']) {
  const data = get(course+file);
  const row = index('source-files').find(r=>r[3]===course+file);
  assert(row && hash(data)===row[5],file);
  files.set(file,data);
}
for (const [file,data] of files) {
  const target = join(output,file);
  mkdirSync(dirname(target), {recursive:true});
  writeFileSync(target,data);
}
console.log('Part VII sample: complete Chapter 1, Chapter 8 opener, C.1 through C.3, nine figure inputs, two helpers.');
