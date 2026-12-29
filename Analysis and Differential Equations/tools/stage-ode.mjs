// Build the full Part II inputs from the approved edition, never from a sample.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(project));
const write = process.argv[2] === '--write';
assert(process.argv.length <= 3 && [undefined, '--check', '--write'].includes(process.argv[2]),
  'Usage: node tools/stage-ode.mjs [--check|--write]');
const sha = data => createHash('sha256').update(data).digest('hex');
function inventory(name) {
  const lines = readFileSync(join(project,'inventory',name+'.csv'),'utf8')
    .replace(/^\uFEFF/,'').trimEnd().split(/\r?\n/);
  const headers = lines.shift().split(',');
  return lines.map(line => {
    const fields = [...(line+',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
      .map(m => (m[1] ?? m[2]).replaceAll('""','"'));
    assert.equal(fields.length, headers.length, name+' CSV row');
    return Object.fromEntries(headers.map((k,i) => [k,fields[i]]));
  }).filter(row => row.course === 'ODE');
}

const [volume] = inventory('volumes');
const entry = readFileSync(join(workspace,volume.entry));
assert.equal(sha(entry), volume.entry_sha256, volume.entry);
const entryLines = entry.toString('utf8').split(/\r?\n/);
const inputs = inventory('inputs');
const changes = inventory('reference-changes');
const labels = inventory('labels');
assert.deepEqual(inputs.map(row => +row.chapter), [1,2,3,4,5,6,7]);
assert.equal(inputs.reduce((total,row) => total+Number(row.sections),0),30);
assert.equal(new Set(inputs.map(row => row.source)).size,inputs.length);
assert(labels.every(l => inputs.some(row => row.source===l.source)));
assert.equal(labels.length,920);
assert.equal(new Set(labels.map(l => l.merged_key)).size,labels.length);
assert.equal(changes.length,4);
assert.equal(changes.filter(r => r.kind==='definition').length,3);
const outputs = new Map();
const manifest = ['part,course,chapter,input_id,sections,labels,renamed_definitions,renamed_references,source,source_sha256,target,target_sha256'];
let applied = 0;
for (const row of inputs) {
  const {source,chapter} = row;
  assert(row.entry === volume.entry && row.role === 'chapter' && row.part === 'II');
  const inc = entryLines[row.entry_line-1].trim().match(/^\\input\{(chapters\/[^{}]+)\}$/);
  assert(inc && join(dirname(volume.entry),inc[1]+'.tex') === join(source),source);
  const bytes = readFileSync(join(workspace,source));
  assert.equal(sha(bytes),row.sha256,source);
  const lines = bytes.toString('utf8').split('\n'); // retain CRLF and terminal newline
  const edits = changes.filter(e => e.source===source);
  for (const e of edits) {
    const label = labels.find(l => l.source_key===e.source_key);
    assert(label && label.merged_key===e.merged_key && e.part==='II', e.source_key);
    assert(e.kind==='definition' ? e.command==='label' : e.kind==='reference' && e.command==='ref');
    const old = '\\'+e.command+'{'+e.source_key+'}';
    const i = e.source_line-1;
    assert.equal(lines[i].split(old).length, 2, source+':'+e.source_line);
    lines[i] = lines[i].replace(old,'\\'+e.command+'{'+e.merged_key+'}');
    applied++;
  }
  const text = lines.join('\n');
  assert.equal((text.match(/^\\chapter\b/gm) ?? []).length,1);
  assert.equal((text.match(/^\\section\b(?!\*)/gm) ?? []).length,+row.sections);
  const chapterLabels = labels.filter(l => l.source===source);
  for (const l of chapterLabels) {
    assert(lines[l.source_line-1].includes('\\label{'+l.merged_key+'}'),l.merged_key);
  }
  let restored = text;
  for (const e of changes.filter(e => e.kind==='definition')) {
    assert(!text.includes('{'+e.source_key+'}'),e.source_key);
    restored = restored.replaceAll('{'+e.merged_key+'}','{'+e.source_key+'}');
  }
  assert(Buffer.from(restored).equals(bytes), 'Unapproved edits to '+source);
  const target = 'chapters/ode/ODE-'+chapter.padStart(2,'0')+'.tex';
  outputs.set(target,Buffer.from(text));
  const renamed = edits.filter(e => e.kind==='definition').length;
  manifest.push(['II','ODE',chapter,row.input_id,row.sections,chapterLabels.length,renamed,
    edits.length-renamed,source,row.sha256,target,sha(text)].join(','));
}
assert.equal(applied,changes.length);
outputs.set('inventory/ode-inputs.csv', Buffer.from(manifest.join('\n')+'\n'));
if (write) mkdirSync(join(project,'chapters/ode'),{recursive:true});
for (const [target,data] of outputs) {
  const file = join(project,target);
  if (write) writeFileSync(file,data);
  assert(readFileSync(file).equals(data),'Unexpected Part II copy: '+target);
}
console.log(write?'Staged':'Verified','Part II: 7 chapters, 30 sections, 920 labels, 3 definitions and 1 reference renamed.');
