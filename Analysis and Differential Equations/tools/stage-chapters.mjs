// Stage only the Part I–VI reading sample, leaving all source volumes untouched.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(project));
const destination = join(project,'chapters','sample');
assert(process.argv.length <= 3 && [undefined,'--check','--write'].includes(process.argv[2]),
  'Usage: node tools/stage-chapters.mjs [--write|--check]');
const write = process.argv[2] !== '--check';
function inventory(name) {
  const lines = readFileSync(join(project,'inventory',name+'.csv'),'utf8')
    .replace(/^\uFEFF/,'').trimEnd().split(/\r?\n/);
  const headers = lines.shift().split(',');
  return lines.map(line => {
    const fields = [...(line + ',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
      .map(m => (m[1] ?? m[2]).replaceAll('""','"'));
    assert.equal(fields.length, headers.length, name+' CSV row');
    return Object.fromEntries(headers.map((k,i) => [k,fields[i]]));
  });
}
const inputs = inventory('inputs');
const openings = inventory('asset-openings');
const labels = inventory('labels');
const changes = inventory('reference-changes');
const selection = ['MA-01','MA-14','ODE-01','BPDE-01','ACA-01','ACA-13','MI-01','FA-01'];
const staged = new Map();
const edits = [];
for (const id of selection) {
  const [course, num] = id.split('-');
  const rows = inputs.filter(r => r.course === course && +r.chapter === +num && r.role === 'chapter');
  assert.equal(rows.length,1,id);
  const {source,sha256} = rows[0];
  const bytes = readFileSync(join(workspace,source));
  assert.equal(createHash('sha256').update(bytes).digest('hex'),sha256,'Source changed: '+source);
  const full = bytes.toString('utf8');
  const eol = full.includes('\r\n') ? '\r\n' : '\n';
  const lines = full.split(eol);
  if (num !== '01') {
    // Leave the whole briefing and route, dropping only the next section and its comments.
    const first = lines.findIndex(s => /^\s*\\section\b/.test(s));
    assert(first>0,source);
    lines.length = first;
    while (lines.length && /^\s*(?:%.*)?$/.test(lines.at(-1))) lines.pop();
    assert.equal(lines.at(-1).trim(),'}',id+' missing end of briefing');
    assert(lines.at(-2).trimStart().startsWith('output = {'),id+' missing route output');
    lines.push('');
  }
  for (const edit of changes.filter(e => e.source === source && +e.source_line <= lines.length)) {
    const {source_key,merged_key,source_line,kind,command} = edit;
    const hit = labels.filter(l => l.course === course && l.source_key === source_key);
    assert.equal(hit.length,1,source_key);
    assert.equal(hit[0].merged_key,merged_key);
    // Only this exact explicit label command is present in the approved selections.
    assert(kind === 'definition' && command === 'label', 'Review new in-sample reference: '+source_key);
    const old = '\\label{'+source_key+'}';
    const i = +source_line-1;
    assert.equal(lines[i].split(old).length,2,source+':'+source_line);
    lines[i]=lines[i].replace(old,'\\label{'+merged_key+'}');
    edits.push([id,source_line,source_key,merged_key]);
  }
  const text = lines.join(eol);
  const {banner,portrait} = openings.find(o => o.source === source);
  assert(text.includes('{'+banner+'}') && text.includes('{'+portrait+'}'),id+' unexpected artwork');
  assert.equal((text.match(/\\BAChapterBriefing\{/g)??[]).length,1,id);
  assert.equal((text.match(/^\\section\b(?!\*)/gm)??[]).length,num==='01' ? +rows[0].sections : 0,id);
  staged.set(id,text);
  console.log(id, num==='01' ? 'full' : 'opening lines 1-'+(lines.length-1), banner,portrait);
}
assert.deepEqual(edits,[['FA-01','416','prop:Ck-banach','prop:fa:Ck-banach']]);
if (write) mkdirSync(destination,{recursive:true});
for (const [id,text] of staged) {
  const output = join(destination,id+'.tex');
  if (write) writeFileSync(output,text,'utf8');
  assert(readFileSync(output,'utf8') === text, 'Unexpected sample copy: '+id);
}
console.log(write ? 'Staged' : 'Verified', staged.size, 'sample files. Key mapping:',edits);
