// Static audit. No TeX process, file copies or writes outside inventory/.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const project = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const root = resolve(project, '../..');
const inventory = join(project, 'inventory');
const template = 'BlueArchiveMathTemplate/book/09-All-in-One';
const legacy = 'Analysis and Differential Equations All';
const watermark = 'assets/watermark/watermark_1.png';
const courses = [
  ['I', 'MA', 'Mathematical Analysis', 'millennium', 15],
  ['II', 'ODE', 'Ordinary Differential Equations', 'shanhaijing', 7],
  ['III', 'BPDE', 'Basic Partial Differential Equations', 'gehenna', 9],
  ['IV', 'ACA', 'Advanced Complex Analysis', 'trinity', 15],
  ['V', 'MI', 'Measure and Integral', 'abydos', 6],
  ['VI', 'FA', 'Functional Analysis', 'hyakkiyako', 11],
  ['VII', 'HA', 'Harmonic Analysis', 'serika', 9],
];
const option = process.argv[2];
const write = option === '--write';
assert(process.argv.length <= 3 && [undefined, '--check', '--write', '--check-targets'].includes(option),
  'Usage: node tools/audit-assets.mjs [--check | --write | --check-targets]');

// Directory entries, rather than existsSync alone, catch case differences on Windows.
const directories = new Map();
function onDisk(path) {
  let current = '';
  for (const name of path.split('/')) {
    assert(name && name !== '.' && name !== '..', 'Invalid relative path: ' + path);
    if (!directories.has(current)) directories.set(current, readdirSync(join(root, current)));
    const matches = directories.get(current).filter(x => x.toLowerCase() === name.toLowerCase());
    if (!matches.length) return null;
    assert.equal(matches.length, 1, 'Ambiguous case: ' + path);
    current = (current ? current + '/' : '') + matches[0];
  }
  return current;
}
function read(path) {
  assert.equal(onDisk(path), path, 'Missing or case mismatch: ' + path);
  return readFileSync(join(root, path));
}
const tex = path => read(path).toString('utf8').replace(/(?<!\\)%.*/g, '');
const hash = data => createHash('sha256').update(data).digest('hex');
const asTex = name => name.endsWith('.tex') ? name : name + '.tex';
const logo = theme => 'assets/school-logos/' + theme + '/' + theme + '-logo-primary-transparent.png';
const band = number => 'assets/cg/serika/chapter/serika-chapter-' + number + '.png';

function dimensions(path, data) {
  if (path.endsWith('.tex')) return ['', ''];
  if (path.endsWith('.png')) {
    assert.equal(data.subarray(0, 8).toString('hex'), '89504e470d0a1a0a', path);
    return [data.readUInt32BE(16), data.readUInt32BE(20)];
  }
  assert.equal(data.readUInt16BE(), 0xffd8, path);
  for (let i = 2; i + 9 < data.length && data[i] === 0xff; ) {
    while (data[i] === 0xff) i++;
    const marker = data[i++];
    if ([0xc0, 0xc1, 0xc2, 0xc3].includes(marker))
      return [data.readUInt16BE(i + 5), data.readUInt16BE(i + 3)];
    const size = data.readUInt16BE(i);
    assert(size >= 2, 'Invalid JPEG segment: ' + path);
    i += size;
  }
  throw new Error('Missing JPEG dimensions: ' + path);
}

const assets = new Map(), openings = [], comparisons = [], recorderChecks = [];
const themes = tex(template + '/config/ba-themes.sty');
function record(part, course, role, folder, target, chapter = '') {
  const source = folder + '/' + target;
  const key = target.toLowerCase();
  const previous = assets.get(key);
  if (previous) {
    assert.equal(source, previous.source, 'Competing inputs: ' + target);
    assert.equal(role, previous.role);
    previous.part.add(part);
    previous.course.add(course);
    if (chapter) previous.chapter.add(chapter);
    return previous;
  }
  const data = read(source);
  const [width_px, height_px] = dimensions(target, data);
  const row = { part: new Set([part]), course: new Set([course]), chapter: new Set(chapter ? [chapter] : []),
    role, source, target, bytes: data.length, sha256: hash(data), width_px, height_px };
  assets.set(key, row);
  return row;
}
function compare(row, alternative, kind, mustMatch = false) {
  const digest = hash(read(alternative));
  const status = row.sha256 === digest ? 'identical' : 'different';
  comparisons.push({ target: row.target, kind, alternative, alternative_sha256: digest, status });
  if (mustMatch) assert.equal(status, 'identical', 'Unexpected asset mismatch: ' + alternative);
}

const cover = 'assets/cg/cover/cover-main.jpg';
assert(themes.includes(cover) && themes.includes(logo('schale')));
record('', '', 'cover', template, cover);
record('', '', 'logo', template, logo('schale'));
const mark = record('', '', 'watermark', 'Ordinary Differential Equations', watermark);
assert.equal(mark.sha256, '64bf04db4fd789423a845b59a03419b7ef924e72d42835dcdf7f01af2eefd368');
const markConfig = read('Book/Ordinary Differential Equations/config/ode-watermark.tex');
assert(markConfig.toString().includes(watermark));

for (const [part, course, title, theme, count] of courses) {
  const folder = 'Book/' + title;
  const stem = title.replaceAll(' ', '-');
  const entry = stem + '.tex';
  const main = tex(folder + '/' + entry);
  const local = name => folder + '/' + name;
  const badge = logo(theme === 'serika' ? 'abydos' : theme);
  const partImage = 'assets/cg/' + theme + '/part/' + theme +
    (theme === 'serika' ? '-part-p1.jpg' : '-part-default.jpg');
  assert(themes.includes(badge) && themes.includes(partImage), 'Unknown theme: ' + theme);
  const gate = record(part, course, 'part', template, partImage);
  const seal = record(part, course, 'logo', template, badge);
  const singleCover = main.match(/coverimage\s*=\s*\{([^}]+)\}/)[1];
  compare(gate, local(singleCover), 'course_cover');
  compare(seal, local(badge), 'course_logo', true);
  compare(mark, local(watermark), 'course_watermark', true);
  const markFile = asTex(main.match(/\\input\{(config\/[^}]+-watermark(?:\.tex)?)\}/)[1]);
  assert(read(local(markFile)).equals(markConfig), 'Changed watermark hook: ' + course);
  const inputs = [...main.matchAll(/\\input\{(chapters\/[^}]+)\}/g)].map(m => asTex(m[1]));
  const used = new Set([singleCover, badge, watermark]);
  let numbered = 0;
  if (course === 'HA') {
    const helper = tex(local('config/ha-notes.sty'));
    assert(helper.includes('\\SerikaBand{#1}') && helper.includes('assets/character/serika-smile.png'));
    assert(themes.includes(band('#1')) && tex(local('config/ba-themes.sty')).includes(band('#1')));
  }
  for (const file of inputs) {
    const source = local(file);
    const text = tex(source);
    const ha = text.match(/\\HAChapter\{(\d+)\}/);
    const extra = text.match(/\\chapter\*\[([^\]]+)\]\{Comprehensive Exercises\}/);
    const figures = [...text.matchAll(/\\input\{(figures\/[^}]+)\}/g)].map(m => asTex(m[1]));
    const paths = [...text.matchAll(/assets\/[^{}\]\s]+\.(?:jpg|png)/g)].map(m => m[0]);
    if (!ha && !extra && !text.includes('\\BAChapterSetup')) {
      assert(course === 'FA' && file.endsWith('-11-Continuous.tex') && numbered === 11);
      assert(!paths.length && !figures.length && !text.includes('\\chapter'));
      openings.at(-1).continuation = source;
      continue;
    }
    if (extra) assert(course === 'HA' && numbered === count);
    const chapter = extra ? 'C' : String(++numbered);
    const needsCard = !extra && !(course === 'FA' && chapter === '11');
    if (ha) {
      assert(text.includes('\\HABriefing') && Number(ha[1]) === numbered && course === 'HA');
      paths.push(band(ha[1]), 'assets/character/serika-smile.png');
    }
    const [banner, portrait = ''] = paths;
    assert.equal(paths.length, needsCard ? 2 : 1, source);
    assert(banner.startsWith('assets/cg/' + theme + '/chapter/') && !banner.includes('-default.'), source);
    if (needsCard) assert(portrait.startsWith('assets/character/'), source);
    if (extra) assert(banner.endsWith('/serika-chapter-10.jpg'));
    for (const path of paths.concat(figures)) {
      const role = path === banner ? 'banner' : path === portrait ? 'portrait' : 'figure';
      record(part, course, role, folder, path, chapter);
      used.add(path);
    }
    openings.push({ part, course, chapter, source, continuation: '', banner, portrait, figures: figures.length });
  }
  assert.equal(numbered, count, course);
  assert.equal(inputs.length, count + Number(['HA', 'FA'].includes(course)), course);
  // Existing full-course recorder output is corroborating evidence, never generated here.
  const fls = local('build/full/' + stem + '.fls');
  if (existsSync(join(root, fls))) {
    const files = new Set([...read(fls).toString('utf8').matchAll(/^INPUT (.+)$/gm)]
      .map(m => m[1].replaceAll('\\', '/').replace(/^\.\//, '')));
    assert(files.has(entry), 'Unexpected recorder file: ' + fls);
    assert.deepEqual([...files].filter(s => s.startsWith('chapters/')), inputs, 'Chapter order: ' + course);
    const loaded = [...files].filter(s => /^(assets|figures)\//.test(s) || /\.(png|jpe?g)$/i.test(s));
    assert.deepEqual(new Set(loaded), used, 'Recorder mismatch: ' + course);
    recorderChecks.push(course);
  }
}
for (const row of assets.values()) {
  for (const [dir, kind] of [[template, 'template'], [legacy, 'legacy']]) {
    const other = onDisk(dir + '/' + row.target);
    if (other && other !== row.source) compare(row, other, kind, dir === template);
  }
}
const rows = [...assets.values()];
const counts = Object.create(null);
for (const { role } of rows) counts[role] = (counts[role] ?? 0) + 1;
assert.deepEqual({ ...counts }, { cover: 1, logo: 7, watermark: 1, part: 7,
  banner: 73, portrait: 63, figure: 67 });
assert.equal(openings.length, 73);
assert.equal(openings.filter(x => x.portrait).length, 71);
assert.equal(openings.reduce((total, x) => total + x.figures, 0), 67);

function csv(name, data) {
  const columns = Object.keys(data[0]);
  const field = value => {
    const s = value instanceof Set ? [...value].join('|') : String(value);
    return /[",\r\n]/.test(s) ? '"' + s.replaceAll('"', '""') + '"' : s;
  };
  const content = [columns.join(','), ...data.map(x => columns.map(k => field(x[k])).join(','))].join('\n') + '\n';
  const path = join(inventory, name);
  if (write) {
    mkdirSync(inventory, { recursive: true });
    writeFileSync(path, content);
  } else if (!existsSync(path) || readFileSync(path, 'utf8').replaceAll('\r\n', '\n') !== content) {
    throw new Error('Missing or stale inventory/' + name + '. Review the inputs before using --write.');
  }
}
csv('assets.csv', rows);
csv('asset-openings.csv', openings);
csv('asset-comparisons.csv', comparisons);
if (option === '--check-targets') {
  const prefix = relative(root, project).split(sep).join('/') + '/';
  const issues = [];
  for (const { target, sha256 } of rows) {
    const expected = prefix + target;
    const actual = onDisk(expected);
    if (!actual) issues.push('Missing: ' + target);
    else if (actual !== expected) issues.push('Case mismatch: ' + actual + ' -> ' + target);
    else if (hash(read(actual)) !== sha256) issues.push('SHA-256 mismatch: ' + target);
  }
  if (issues.length) throw new Error(issues.length + ' target issues:\n' + issues.join('\n'));
  console.log('Verified ' + rows.length + ' target paths and hashes.');
}
console.log(JSON.stringify({ mode: write ? 'write' : 'check', counts, targets: rows.length,
  uniqueHashes: new Set(rows.map(x => x.sha256)).size, recorderChecks,
  differences: comparisons.filter(x => x.status === 'different').map(x => x.alternative) }, null, 2));
