// Gather only missing Part II artwork. Never overwrite an existing shared asset.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(root));
const mode = process.argv[2] ?? '--check';
assert(process.argv.length <= 3 && ['--check','--write'].includes(mode), 'Use --check or --write');
const sha = data => createHash('sha256').update(data).digest('hex');
function records(name) {
  const [header, ...rows] = readFileSync(join(root,'inventory',name+'.csv'),'utf8')
    .trimEnd().split(/\r?\n/);
  const fields = header.split(',');
  return rows.filter(line => /^(II,ODE,|,,,watermark,)/.test(line)).map(line => {
    const values = line.split(',');
    assert.equal(values.length, fields.length, line);
    return Object.fromEntries(fields.map((field,i) => [field,values[i]]));
  });
}

const openings = records('asset-openings');
const images = records('assets');
assert.deepEqual(openings.map(x => x.chapter), ['1','2','3','4','5','6','7']);
assert.equal(openings[4].banner,'assets/cg/shanhaijing/chapter/ODE-ch5.png');
for (const entry of openings) {
  assert.equal(entry.figures, '0');
  const chapter = readFileSync(join(workspace,entry.source),'utf8');
  for (const role of ['banner','portrait']) {
    const image = images.find(x => x.chapter===entry.chapter && x.role===role);
    assert.equal(image?.target,entry[role],entry.source);
    assert(chapter.includes(entry[role]),entry[role]);
  }
}
for (const role of ['part','logo','watermark']) assert.equal(images.filter(x => x.role===role).length,1);
assert.equal(images.length,17);
assert.equal(new Set(images.map(x => x.target.toLowerCase())).size,17);

const missing = [];
for (const {source,target,bytes,sha256} of images) {
  assert(/^assets\/(?:[\w-]+\/)+[\w-]+\.(png|jpg)$/.test(target),target);
  const data = readFileSync(join(workspace,source));
  assert.equal(data.length, Number(bytes),source);
  assert.equal(sha(data),sha256,source);
  const path = join(root,target);
  if (existsSync(path)) assert.equal(sha(readFileSync(path)),sha256,target);
  else missing.push({path,data});
}
if (mode==='--check') assert.equal(missing.length,0,'Missing files: '+missing.map(x => x.path).join(', '));
for (const {path,data} of missing) {
  mkdirSync(dirname(path),{recursive:true});
  writeFileSync(path,data,{flag:'wx'});
  assert(readFileSync(path).equals(data),path);
}
console.log('Part II: 7 banners, 7 portraits, gate, logo and watermark verified. Added',missing.length,'files.');
