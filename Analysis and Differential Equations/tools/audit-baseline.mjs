// Stage 1, existing files only. No subprocesses or TeX tools.
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join, posix } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const root = dirname(dirname(project));
const local = 'Book/Analysis and Differential Equations/';
const template = 'BlueArchiveMathTemplate/book/09-All-in-One/';
const input = path => readFileSync(join(root, path));
const text = path => input(path).toString('utf8').replace(/^\uFEFF/,'').replaceAll('\r\n','\n');
const hash = (bytes, name='sha256') => createHash(name).update(bytes).digest('hex');
const write = process.argv[2] === '--write';
assert(process.argv.length <= 3 && [undefined,'--write','--check'].includes(process.argv[2]));
const manifest = [], guides = [], links = [], foundation = [];
function csv(name, rows) {
  const headers = Object.keys(rows[0]);
  const field = v => /[",\n\r]/.test(v) ? '"' + String(v).replaceAll('"','""') + '"' : v;
  const data = [headers.join(','), ...rows.map(x=>headers.map(k=>field(x[k])).join(','))].join('\n') + '\n';
  const path = local+'inventory/'+name+'.csv';
  if (write) writeFileSync(join(root,path),data);
  else assert(text(path) === data, name+'.csv differs from the approved baseline.');
}
function copied(source,target) {
  const original = input(source);
  assert(original.equals(input(local+target)), 'Local template or artwork changed: '+target);
  foundation.push({source, target, bytes:original.length, sha256:hash(original)});
}
for (const f of ['VERSION','ba-book.cls','ba-ornament-boxes.sty','LICENSE','ASSETS_NOTICE.md',
    'SERIKA_ASSETS.md','.gitignore',...readdirSync(join(root,template,'config')).sort()
      .filter(s=>s.endsWith('.sty')).map(f=>'config/'+f),'assets/cg/cover/cover-main.jpg']) {
  copied(template+f,f);
}
for (const theme of ['millennium','shanhaijing','gehenna','trinity','abydos','hyakkiyako','serika','schale']) {
  if (theme!=='schale') {
    const f='assets/cg/'+theme+'/part/'+theme+(theme==='serika'?'-part-p1.jpg':'-part-default.jpg');
    copied(template+f,f);
  }
  if (theme!=='serika') {
    const f='assets/school-logos/'+theme+'/'+theme+'-logo-primary-transparent.png';
    copied(template+f,f);
  }
}
copied('Ordinary Differential Equations/assets/watermark/watermark_1.png','assets/watermark/watermark_1.png');
assert.equal(text(local+'VERSION').trim(),'v1.3.0');

// Check every line outside the two edits, including the acknowledgements and close.
const original='Basic Partial Differnetial Equations/Basic Partial Differential Equations.tex';
const newPreface=local+'frontmatter/preface.tex';
const old=text(original).split('\n').slice(44,666);
const revised=text(newPreface).trimEnd().split('\n');
assert.equal(old[0],'\\begin{BAPreface}[An Ongoing Mathematical Journey]');
assert.equal(old.at(-1),'\\end{BAPreface}');
assert.deepEqual(revised.slice(0,284), old.slice(0,284));     // original lines 45–328
assert.deepEqual(revised.slice(296,370),old.slice(293,367)); // 338–411
assert.deepEqual(revised.slice(372),old.slice(367));         // 412–666
assert.match(revised.slice(284,296).join(' '),/still writing.*The Unfinished Way.*harmonic analysis in Part~VII/);
assert.match(revised.slice(370,372).join(' '),/what I hope to write/);
assert.equal(revised.filter(line=>line.includes('\\begin{BAPreface}')).length,1);
function track(part,course,kind,source,comparison='',bytes=input(source)) {
  manifest.push({part,course,kind,source,bytes:bytes.length,sha256:hash(bytes),comparison});
}
track('','ADE','preface-source',original,'lines 45-666');
track('','ADE','preface',newPreface,'edited lines 285-296 and 371-372');

// audit-content produces a simple, unquoted row per volume in this edition.
const table=text(local+'inventory/volumes.csv').trimEnd().split('\n');
const columns=table.shift().split(',');
assert.equal(table.length,7);
const compared={raw:0,lf:0};
for (const line of table) {
  assert(!line.includes('"') && line.split(',').length===columns.length, 'Review volumes.csv columns');
  const cells=line.split(',');
  const {part,course,entry,toc,inputs}=Object.fromEntries(columns.map((k,i)=>[k,cells[i]]));
  const prefix=posix.dirname(entry)+'/';
  const job=toc.slice(0,-4);
  assert.equal(text(prefix+'VERSION').trim(),'v1.0.0');
  track(part,course,'version',prefix+'VERSION');
  // Windows latexmk may read CRLF as LF even for images. Always lock the
  // current file's true byte count and SHA-256 separately, with no conversion.
  const seen = new Set();
  for (const [,file,size,digest] of text(job+'.fdb_latexmk').matchAll(/^  "([^"]+)" \d+ (\d+) ([0-9a-f]{32}) /gm)) {
    if (/^(?:[A-Za-z]:|\/|build\/)/.test(file)) continue;
    assert(!file.includes('..') && !seen.has(file),file);
    const bytes=input(prefix+file);
    assert.equal(bytes.length,+size,prefix+file);
    let mode='raw';
    if (hash(bytes,'md5')!==digest) {
      const normalized=Buffer.from(bytes.toString('latin1').replaceAll('\r\n','\n'),'latin1');
      assert.equal(hash(normalized,'md5'),digest,prefix+file);
      mode='lf';
    }
    seen.add(file);
    compared[mode]++;
    track(part,course,'full-input',prefix+file,'fdb-'+mode,bytes);
  }
  assert.equal([...seen].filter(s=>s.startsWith('chapters/')).length, +inputs);
  assert(seen.has(posix.basename(entry)) && seen.has('frontmatter/preface.tex'));
  for (const file of course==='MA'?['latexmkrc','config/cmap/msbm10']:course==='FA'?['pdfglyphlist.txt']:[]) {
    track(part,course,'font-support',prefix+file);
  }
  const pdf=prefix+'output/pdf/'+posix.basename(job)+'.pdf';
  const bytes=input(pdf);
  assert(bytes.equals(input(job+'.pdf')), 'Published PDF differs from existing full build: '+course);
  track(part,course,'published-pdf',pdf,'build/full',bytes);

  const source=prefix+'frontmatter/preface.tex';
  const content=text(source).replace(/(?<!\\)%.*/g,'');
  const title=content.match(/^\\begin\{BAPreface\}\[([^\]]+)\]/m)?.[1];
  assert(title && !title.includes('Journey') && content.match(/\\begin\{BAPreface\}/g)?.length===1);
  assert.equal(content.match(/\\end\{BAPreface\}/g)?.length,1);
  const points=[...content.matchAll(/\\BACheckpoint\{([^}]+)\}/g)].map(m=>m[1]);
  assert.equal(points.length, ['ODE','FA'].includes(course)?5:4);
  const aux=text(job+'.aux').split('\n');
  const refs=[...content.matchAll(/\\(eqref|ref)\{([^}]+)\}/g)];
  assert.equal(refs.length, course==='ACA'?7:course==='HA'?9:0);
  for (const m of refs) {
    const key=m[2];
    const found=aux.filter(s=>s.startsWith('\\newlabel{'+key+'}'));
    assert.equal(found.length,1,key);
    const target=found[0].match(/\}\{\{([^{}]+)\}\{(\d+)\}\{.*\}\{([^{}]+)\}\{\}\}$/);
    assert(target,key);
    links.push({part,course,source,source_line:content.slice(0,m.index).split('\n').length,
      command:m[1],key,number:target[1],printed_page:target[2],source_anchor:target[3]});
  }
  guides.push({part,course,title,source,sha256:hash(input(source)),checkpoints:points.length,
    checkpoint_titles:points.join('|'),links:refs.length});
}
assert.equal(compared.raw+compared.lf,419);
assert.equal(links.length,16);
csv('foundation',foundation);
csv('source-files',manifest);
csv('guides',guides);
csv('guide-links',links);
console.log({mode:write?'write':'check',templateAndArt:foundation.length,fullInputs:compared,
  files:manifest.length,guides:guides.length,guideLinks:links.length,publishedPDFs:table.length});
