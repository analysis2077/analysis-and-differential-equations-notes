// Stage Part VII artwork and figure inputs, preserving shared and sample files.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(root));
const mode = process.argv[2] ?? '--check';
assert(process.argv.length <= 3 && ['--check','--write'].includes(mode), 'Use --check or --write');
function records(name) {
  const [header, ...rows] = readFileSync(join(root,'inventory',name+'.csv'),'utf8')
    .trimEnd().split(/\r?\n/);
  const fields = header.split(',');
  return rows.filter(line => /^(VII,HA,|V\|VII,MI\|HA,|,,,watermark,)/.test(line)).map(line => {
    const values = line.split(',');
    assert.equal(values.length, fields.length, line);
    return Object.fromEntries(fields.map((field,i) => [field,values[i]]));
  });
}
function verified({source, bytes, sha256}) {
  const data = readFileSync(join(workspace, source));
  assert.equal(data.length, Number(bytes), source);
  assert.equal(createHash('sha256').update(data).digest('hex'), sha256, source);
  return data;
}

const files = records('source-files');
const notes = ['config/ha-notes.sty','config/ha-study.sty'].map(path => {
  const baseline = files.find(r => r.source==='Book/Harmonic Analysis/'+path);
  assert(baseline, path);
  const data = verified(baseline);
  assert(readFileSync(join(root,path)).equals(data), path);
  return data.toString('utf8');
})[0];
assert(notes.includes('\\SerikaBand{#1}'));

const openings = records('asset-openings');
const assets = records('assets');
const byRole = role => assets.filter(a => a.role===role);
assert.deepEqual(openings.map(x => x.chapter), ['1','2','3','4','5','6','7','8','9','C']);
for (const [role,n] of Object.entries({part:1,logo:1,watermark:1,banner:10,portrait:1,figure:67}))
  assert.equal(byRole(role).length,n,role);
assert.equal(assets.length,81);
assert.equal(new Set(assets.map(r => r.target.toLowerCase())).size,assets.length);
assert.equal(byRole('part')[0].target,'assets/cg/serika/part/serika-part-p1.jpg');
for (const entry of openings) {
  const text = readFileSync(join(workspace,entry.source),'utf8');
  const n = entry.chapter;
  assert.equal(byRole('banner').find(a => a.chapter===n)?.target,entry.banner,entry.source);
  if (n==='C') {
    assert(!entry.portrait && text.includes('\\chapter*['+entry.banner+']{Comprehensive Exercises}'));
  } else {
    const id = n.padStart(2,'0');
    assert(text.includes('\\HAChapter{'+id+'}') && text.includes('\\HABriefing{'),entry.source);
    assert.equal(entry.banner,'assets/cg/serika/chapter/serika-chapter-'+id+'.png');
    assert.equal(entry.portrait,byRole('portrait')[0].target);
    assert(notes.includes(entry.portrait));
  }
  const inputs = [...text.matchAll(/\\input\{(figures\/[\w-]+)\}/g)].map(m => m[1]+'.tex');
  assert.equal(inputs.length,Number(entry.figures),entry.source);
  assert.deepEqual(inputs.sort(),byRole('figure').filter(a=>a.chapter===n).map(a=>a.target).sort());
}

const missing = [];
for (const row of assets) {
  const {target} = row;
  assert(/^(?:assets\/(?:[\w-]+\/)+[\w-]+\.(?:png|jpg)|figures\/[\w-]+\.tex)$/.test(target),target);
  const data = verified(row);
  const path = join(root,target);
  if (existsSync(path)) assert(readFileSync(path).equals(data),target);
  else missing.push({path,data});
}
if (mode==='--check') assert.equal(missing.length,0,'Missing files: '+missing.map(x=>x.path).join(', '));
for (const {path,data} of missing) {
  mkdirSync(dirname(path),{recursive:true});
  writeFileSync(path,data,{flag:'wx'});
  assert(readFileSync(path).equals(data),path);
}
console.log('Part VII: 67 figures, 10 banners, shared portrait, P1 gate, logo, watermark and two style files verified. Added',missing.length,'files.');
