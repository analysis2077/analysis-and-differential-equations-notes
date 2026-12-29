// Read-only cross-check of the stage 1 files. Do not accept --write here.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
assert(process.argv.length === 2, 'Usage: node tools/check.mjs');
for (const name of ['content','baseline','references','assets']) {
  await import('./audit-'+name+'.mjs');
}

// The dependencies table is editorial. Verify its evidence, never regenerate it.
const project = dirname(dirname(fileURLToPath(import.meta.url)));
const root = dirname(dirname(project));
const files = new Map();
const rows = readFileSync(join(project,'inventory','dependencies.csv'),'utf8')
  .trimEnd().split(/\r?\n/).slice(1);
for (const row of rows) {
  const fields = [...(row+',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
    .map(m => (m[1]??m[2]).replaceAll('""','"'));
  assert.equal(fields.length,11,row);
  const [,,,path,first,last,,,,,sha] = fields;
  assert(/^(Book|BlueArchiveMathTemplate)\//.test(path) && !path.includes('..'));
  if (!files.has(path)) {
    const bytes=readFileSync(join(root,path));
    files.set(path, {sha:createHash('sha256').update(bytes).digest('hex'),
      lines:bytes.toString('utf8').trimEnd().split(/\r?\n/).length});
  }
  const source=files.get(path);
  assert.equal(source.sha,sha,path);
  assert(+first>0 && +last>=+first && +last<=source.lines,path+' '+first+'-'+last);
}
assert.equal(rows.length,158);
assert.equal(files.size,102);
console.log('Verified '+rows.length+' dependency records in '+files.size+' sources.');
console.log('Stage 1 static checks passed. No TeX processes started.');
