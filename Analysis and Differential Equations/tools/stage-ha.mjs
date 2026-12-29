// Read the full approved edition, including its unnumbered comprehensive exercises.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(project));
const write = process.argv[2] === '--write';
assert(process.argv.length <= 3 && [undefined,'--write','--check'].includes(process.argv[2]),
       'Usage: node tools/stage-ha.mjs [--check|--write]');
const sha = data => createHash('sha256').update(data).digest('hex');
function inventory(name) {
  const [header,...rows] = readFileSync(join(project,'inventory',name+'.csv'),'utf8')
    .replace(/^\uFEFF/,'').trimEnd().split(/\r?\n/);
  const keys = header.split(',');
  return rows.map(line => {
    const fields = [...(line+',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
      .map(m => (m[1] ?? m[2]).replaceAll('""','"'));
    assert.equal(fields.length,keys.length,name+' CSV row');
    return Object.fromEntries(keys.map((key,i) => [key,fields[i]]));
  }).filter(row => row.course === 'HA');
}

const [volume] = inventory('volumes');
const entry = readFileSync(join(workspace,volume.entry));
assert.equal(sha(entry),volume.entry_sha256,volume.entry);
const entryLines = entry.toString('utf8').split(/\r?\n/);
const inputs = inventory('inputs'), labels = inventory('labels'), env = inventory('environments');
assert.deepEqual(inputs.map(x => x.chapter),['1','2','3','4','5','6','7','8','9','']);
assert.equal(inputs.reduce((s,r) => s+Number(r.sections),0),67);
assert.equal(new Set(inputs.map(x => x.source)).size,10);
assert.equal(inventory('reference-changes').length,0);
assert.equal(labels.length,626);
assert.equal(new Set(labels.map(x => x.merged_key)).size,626);
const lines = new Map();
const figures = inventory('assets').filter(r => r.role === 'figure');
assert.equal(figures.length,67);
for (const row of figures) {
  const data = readFileSync(join(workspace,row.source));
  assert.equal(sha(data),row.sha256,row.source);
  lines.set(row.source,data.toString('utf8').split(/\r?\n/));
}
const outputs = new Map();
const manifest = ['part,course,chapter,input_id,sections,labels,figure_labels,exercises,solutions,source,source_sha256,target,target_sha256'];
let pairs = 0, totalLabels = 0, totalFigureLabels = 0;
for (const row of inputs) {
  const id = row.chapter || 'C', suffix = id.padStart(id==='C' ? 1 : 2,'0');
  const target = 'chapters/ha/HA-'+suffix+'.tex';
  assert(row.part==='VII' && row.entry===volume.entry && row.role===(id==='C' ? 'unnumbered' : 'chapter'));
  const inc = entryLines[row.entry_line-1].trim().match(/^\\input\{(chapters\/serika\/[^{}]+)\}$/);
  assert(inc && join(dirname(row.entry),inc[1]+'.tex')===join(row.source),row.source);
  const data = readFileSync(join(workspace,row.source));
  assert.equal(data.length,+row.bytes,row.source);
  assert.equal(sha(data),row.sha256,row.source);
  const text = data.toString('utf8');
  lines.set(row.source,text.split(/\r?\n/));
  if (id==='C') {
    assert(text.includes('\\chapter*[assets/cg/serika/chapter/serika-chapter-10.jpg]{Comprehensive Exercises}'));
  } else assert(text.startsWith('\\HAChapter{'+suffix+'}'),row.source);
  assert.equal((text.match(/^\\(?:HAChapter|chapter\*)/gm)??[]).length,1,row.source);
  assert.equal((text.match(/^\\section\b(?!\*)/gm)??[]).length,+row.sections,row.source);
  const counts = env.find(x => x.input_id===row.input_id);
  const ids = Array.from({length:+counts.HAexercise},(_,i) => id+'.'+(i+1));
  assert.equal(ids.length,+counts.solution);
  const expected = ids.flatMap(num => [
    '\\begin{HAexercise}{'+num+'}','\\end{HAexercise}',
    '\\begin{solution}[Mission Report\\enspace '+num+']','\\end{solution}'
  ]);
  const actual = [...text.matchAll(/^\\(?:begin\{HAexercise\}\{[^}]+\}|begin\{solution\}\[[^\]]+\]|end\{(?:HAexercise|solution)\})/gm)].map(m=>m[0]);
  assert.deepEqual(actual,expected,row.source);
  const groups = [...text.matchAll(/^\\HAExerciseGroup\{([^}]+)\}/gm)].map(m=>m[1]);
  assert.deepEqual(groups,id==='C' ? ['C.1','C.10','C.20','C.31'] : []);
  const local = labels.filter(r=>r.source===row.source);
  const nested = labels.filter(r=>figures.some(f=>f.chapter===row.chapter && f.source===r.source));
  assert.deepEqual(local.filter(r=>r.command==='HAexercise').map(r=>r.number),ids);
  pairs += ids.length;
  totalLabels += local.length;
  totalFigureLabels += nested.length;
  outputs.set(target,data);
  manifest.push(['VII','HA',id,row.input_id,row.sections,local.length,nested.length,ids.length,
    counts.solution,row.source,row.sha256,target,sha(data)].join(','));
}
assert.equal(pairs,133);
assert.equal(totalLabels,609);
assert.equal(totalFigureLabels,17);
for (const row of labels) {
  assert.equal(row.source_key,row.merged_key);
  const expected = row.command==='HAexercise' ? '\\begin{HAexercise}{'+row.number+'}' : '\\label{'+row.source_key+'}';
  assert(lines.get(row.source)[row.source_line-1].includes(expected),row.source_key);
}
outputs.set('inventory/ha-inputs.csv',Buffer.from(manifest.join('\n')+'\n'));
if (write) mkdirSync(join(project,'chapters/ha'),{recursive:true});
for (const [target,data] of outputs) {
  const file = join(project,target);
  if (write) writeFileSync(file,data);
  assert(readFileSync(file).equals(data),'Unexpected Part VII copy: '+target);
}
console.log(write?'Staged':'Verified','Part VII: 9 chapters, 67 sections, C.1-C.38, 133 pairs and 626 labels including 17 from figures.');
