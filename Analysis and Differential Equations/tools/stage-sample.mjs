// This stage only selects the seven first chapters and the four excerpts.
import {readFileSync,readdirSync,mkdirSync,writeFileSync} from 'node:fs';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const root=dirname(dirname(fileURLToPath(import.meta.url)));
const workspace=dirname(dirname(root));
const write=process.argv[2]==='--write';
assert(process.argv.length<=3 && [undefined,'--check','--write'].includes(process.argv[2]));
const read=file=>readFileSync(join(root,file),'utf8');
const records=name=>read('inventory/'+name+'.csv').trimEnd().split(/\r?\n/).slice(1).map(row=>row.split(','));
function stage(file,content) {
  const path=join(root,file);
  if(write) {
    mkdirSync(dirname(path),{recursive:true});
    writeFileSync(path,content);
  } else assert(readFileSync(path).equals(Buffer.from(content)),file);
}
for(const module of ['chapters','guides','serika']){
  const args=write?(module==='chapters'?['--write']:[]):['--check'];
  // The Serika generator has no read mode. Check its output in the manifest below.
  if(!write && module==='serika') continue;
  execFileSync(process.execPath,[join(root,'tools/stage-'+module+'.mjs'),...args],{cwd:root});
}
const sha=data=>createHash('sha256').update(data).digest('hex');
const selected=new Set(['MA-1','MA-14','ODE-1','BPDE-1','ACA-1','ACA-13','MI-1','FA-1','HA-1','HA-8','HA-C']);
const art=new Set();
for(const [,code,ch,,,banner,avatar] of records('asset-openings')){
  if(!selected.has(code+'-'+ch)) continue;
  art.add(banner);
  if(avatar) art.add(avatar);
}
assert.equal(art.size,20);
for(const [,,,role,src,dest,,digest] of records('assets')){
  if(!art.has(dest)) continue;
  const bytes=readFileSync(join(workspace,src));
  assert.equal(sha(bytes),digest,src);
  stage(dest,bytes);
  art.delete(dest);
}
assert.equal(art.size,0);
for(const [from,to] of [
  // The book maintains its own latexmkrc for the full edition's font maps.
  ['Functional Analysis/pdfglyphlist.txt','pdfglyphlist.txt'],
  ['Advanced Complex Analysis/config/aca-volume.tex','config/aca-volume.tex']
]) stage(to,readFileSync(join(root,'..',from)));
// Extend the MA chart with the MSBM10 "does not divide" glyph in ACA 15.
const msbm=readFileSync(join(root,'../Mathematical Analysis/config/cmap/msbm10'),'utf8');
assert(msbm.includes('11 beginbfchar') && msbm.includes('<2B> <2289>'));
stage('config/cmap/msbm10',msbm.replace('11 beginbfchar','12 beginbfchar')
  .replace('<2B> <2289>','<2B> <2289>\n<2D> <2224>'));
// A proof without the general cover must also watermark its first Part gate.
const mark=readFileSync(join(root,'../Ordinary Differential Equations/config/ode-watermark.tex'),'utf8');
assert(mark.includes('\\ReadonlyShipoutCounter>1'));
stage('config/ade-watermark.tex',mark.replace(/\r\n/g,'\n').replace('\\newcommand{\\BAWatermarkFile}',
  '\\providecommand{\\ADECoverPages}{1}\n\\newcommand{\\BAWatermarkFile}')
  .replace('\\ReadonlyShipoutCounter>1','\\ReadonlyShipoutCounter>\\ADECoverPages'));
const chapters=[...selected].map(id=>'chapters/sample/'+id.replace(/-(\d)$/,'-0$1')+'.tex');
const courses=['MA','ODE','BPDE','ACA','MI','FA','HA'];
const guides=courses.map(c=>'frontmatter/guides/'+c+'.tex');
const figures=[...read('chapters/sample/HA-01.tex').matchAll(/\\input\{(figures\/[^}]+)\}/g)].map(m=>m[1]+'.tex');
assert.equal(figures.length,9);
const paths=[...chapters,...guides,...figures,'config/ha-notes.sty','config/ha-study.sty'];
stage('inventory/sample-inputs.csv',['path,sha256',...paths.map(p=>p+','+sha(readFileSync(join(root,p))))].join('\n')+'\n');

// Keep authentic numbers for omitted targets. Never assign them an invented PDF destination.
const db=records('labels');
const foreign=['course,file,line,command,key,original_number,source_printed_page'];
const commands=['% Sample only. Plain numbers from the approved editions, without PDF links.'];
for(const course of courses) {
  const files=[...chapters.filter(p=>p.includes('/'+course+'-')), 'frontmatter/guides/'+course+'.tex',...course==='HA'?figures:[]];
  const defined=new Set(),refs=[];
  for(const file of files) {
    const t=read(file).replace(/(?<!\\)%[^\n]*/g,'');
    for(const m of t.matchAll(/\\(?:([a-zA-Z]*[rR]ef|label)\b\*?\s*[\[{]([^{}\]]+)[\]}]|BPDEChapterNumber\s*\{([^{}]*)\}\s*\{([^{}]+)\}|begin\{HAexercise\}\s*\{([^{}]+)\})/g)) {
      if(m[1]==='label'||m[5]) defined.add(m[2]??'fa:ex:'+m[5]);
      else for(const key of (m[2]??m[4]).split(',')) refs.push({key:key.trim(),cmd:m[1]??'BPDEChapterNumber',file,line:t.slice(0,m.index).split('\n').length,expected:m[3]});
    }
  }
  const saved=new Set();
  for(const r of refs.filter(r=>!defined.has(r.key))){
    const label=db.find(x=>x[1]===course && x[2]===r.key);
    assert(label && ['ref','eqref','BPDEChapterNumber'].includes(r.cmd),JSON.stringify(r));
    const number=label[4];
    assert.match(number,/^\d+(?:\.\d+)?$/);
    if(r.expected) assert.equal(number,r.expected);
    else if(!saved.has(r.key)) {
      commands.push('\\ADEExternal{'+course+'}{'+r.key+'}{'+number+'}');
      saved.add(r.key);
    }
    foreign.push([course,r.file,r.line,r.cmd,r.key,number,label[5]].join(','));
  }
}
stage('inventory/sample-external.csv',foreign.join('\n')+'\n');
stage('config/sample-external.tex',commands.join('\n')+'\n');
console.log('Sample',write?'staged':'verified',chapters.length,'chapter inputs,',guides.length,'guides,',figures.length,'figures,',foreign.length-1,'references outside the selection.');
