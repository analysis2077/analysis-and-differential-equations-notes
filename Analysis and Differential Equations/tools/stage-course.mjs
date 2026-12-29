// Build the complete course inputs from the approved edition, never from a sample.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(project));
const write = process.argv[2] === '--write';
assert(process.argv.length <= 3 && [undefined, '--check', '--write'].includes(process.argv[2]),
  'Use --check or --write');
const sha = data => createHash('sha256').update(data).digest('hex');
function records(name) {
  const lines = readFileSync(join(project,'inventory',name+'.csv'),'utf8')
    .replace(/^\uFEFF/,'').trimEnd().split(/\r?\n/);
  const headers = lines.shift().split(',');
  return lines.map(line => {
    const fields = [...(line+',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
      .map(m => (m[1] ?? m[2]).replaceAll('""','"'));
    assert.equal(fields.length, headers.length, name+' CSV row');
    return Object.fromEntries(headers.map((k,i) => [k,fields[i]]));
  });
}

export function stageChapters({code,part,chapters,sections,count,definitions,references,commands,continuation,checkChapter}) {
  const slug = code.toLowerCase();
  const order = Array.from({length:chapters}, (_,i) => i+1);
  if (continuation) order.push(chapters);
  const inventory = name => records(name).filter(r => r.course === code);
  const [volume] = inventory('volumes');
  assert.equal(volume.part,part);
  const entry = readFileSync(join(workspace,volume.entry));
  assert.equal(sha(entry), volume.entry_sha256, volume.entry);
  const entryLines = entry.toString('utf8').split(/\r?\n/);
  const inputs = inventory('inputs');
  if (continuation) assert.equal(inputs.at(-1).input_id,continuation);
  const changes = inventory('reference-changes');
  const labels = inventory('labels');
  assert.deepEqual(inputs.map(row => +row.chapter), order);
  assert.equal(inputs.reduce((total,row) => total+Number(row.sections),0),sections);
  assert.equal(new Set(inputs.map(row => row.source)).size,inputs.length);
  assert(labels.every(l => inputs.some(row => row.source===l.source)));
  assert.equal(labels.length,count);
  assert.equal(new Set(labels.map(l => l.merged_key)).size,labels.length);
  assert.equal(changes.length,definitions+references);
  assert.equal(changes.filter(r => r.kind==='definition').length,definitions);
  const outputs = new Map();
  const manifest = ['part,course,chapter,input_id,sections,labels,renamed_definitions,renamed_references,source,source_sha256,target,target_sha256'];
  let applied = 0;
  for (const row of inputs) {
    const {source,chapter} = row;
    assert(row.entry === volume.entry && row.role === (continuation && row.input_id===continuation?'continuation':'chapter') && row.part === part);
    const inc = entryLines[row.entry_line-1].trim().match(/^\\input\{(chapters\/[^{}]+)\}$/);
    assert(inc && join(dirname(volume.entry),inc[1]+'.tex') === join(source),source);
    const bytes = readFileSync(join(workspace,source));
    assert.equal(sha(bytes),row.sha256,source);
    const lines = bytes.toString('utf8').split('\n'); // retain CRLF and terminal newline
    const edits = changes.filter(e => e.source===source);
    for (const e of edits) {
      const label = labels.find(l => l.source_key===e.source_key);
      assert(label && label.merged_key===e.merged_key && e.part===part, e.source_key);
      assert(e.kind==='definition' ? e.command==='label' : e.kind==='reference' && commands.includes(e.command));
      const old = '\\'+e.command+'{'+e.source_key+'}';
      const i = e.source_line-1;
      assert.equal(lines[i].split(old).length, 2, source+':'+e.source_line);
      lines[i] = lines[i].replace(old,'\\'+e.command+'{'+e.merged_key+'}');
      applied++;
    }
    const text = lines.join('\n');
    assert.equal((text.match(/^\\chapter\b/gm) ?? []).length,row.role==='chapter'?1:0);
    assert.equal((text.match(/^\\section\b(?!\*)/gm) ?? []).length,+row.sections);
    checkChapter?.(row, text);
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
    const target = 'chapters/'+slug+'/'+code+'-'+chapter.padStart(2,'0')+(row.role==='continuation'?'-Continuous':'')+'.tex';
    outputs.set(target,Buffer.from(text));
    const renamed = edits.filter(e => e.kind==='definition').length;
    manifest.push([part,code,chapter,row.input_id,row.sections,chapterLabels.length,renamed,
      edits.length-renamed,source,row.sha256,target,sha(text)].join(','));
  }
  assert.equal(applied,changes.length);
  outputs.set('inventory/'+slug+'-inputs.csv', Buffer.from(manifest.join('\n')+'\n'));
  if (write) mkdirSync(join(project,'chapters/'+slug),{recursive:true});
  for (const [target,data] of outputs) {
    const file = join(project,target);
    if (write) writeFileSync(file,data);
    assert(readFileSync(file).equals(data),'Unexpected '+code+' copy: '+target);
  }
  console.log(write?'Staged':'Verified', code, {chapters, sections, labels:count, definitions, references});
}

// Shared assets are checked in place. Write mode can only fill missing files.
export function stageAssets({code,chapters,noPortrait,checkOpenings}) {
  const openings = records('asset-openings').filter(r => r.course === code);
  const images = records('assets').filter(r => r.role==='watermark' || r.course.split('|').includes(code));
  assert.deepEqual(openings.map(x => x.chapter), Array.from({length:chapters},(_,i)=>String(i+1)));
  checkOpenings?.(openings, project);
  const size = 2*chapters+3-(noPortrait ? 1 : 0);
  for (const entry of openings) {
    assert.equal(entry.figures, '0');
    const chapter = readFileSync(join(workspace,entry.source),'utf8');
    for (const role of ['banner','portrait']) {
      if (role==='portrait' && entry.chapter===noPortrait) {
        assert.equal(entry.portrait,'');
        assert(!chapter.includes('\\BAChapterBriefing'));
        continue;
      }
      const image = images.find(x => x.chapter===entry.chapter && x.role===role);
      assert.equal(image?.target,entry[role],entry.source);
      assert(chapter.includes(entry[role]),entry[role]);
    }
  }
  for (const role of ['part','logo','watermark']) assert.equal(images.filter(x => x.role===role).length,1);
  assert.equal(images.length,size);
  assert.equal(new Set(images.map(x => x.target.toLowerCase())).size,size);

  const missing = [];
  for (const {source,target,bytes,sha256} of images) {
    assert(/^assets\/(?:[\w-]+\/)+[\w-]+\.(png|jpg)$/.test(target),target);
    const data = readFileSync(join(workspace,source));
    assert.equal(data.length, Number(bytes),source);
    assert.equal(sha(data),sha256,source);
    const path = join(project,target);
    if (existsSync(path)) assert.equal(sha(readFileSync(path)),sha256,target);
    else missing.push({path,data});
  }
  if (!write) assert.equal(missing.length,0,'Missing files: '+missing.map(x => x.path).join(', '));
  for (const {path,data} of missing) {
    mkdirSync(dirname(path),{recursive:true});
    writeFileSync(path,data,{flag:'wx'});
    assert(readFileSync(path).equals(data),path);
  }
  console.log(code, size, 'assets verified. Added',missing.length,'files.');
}
