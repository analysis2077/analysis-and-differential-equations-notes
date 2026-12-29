// Inspect the approved full editions in Book/. No TeX or PDF tools are run.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const project = dirname(dirname(fileURLToPath(import.meta.url)));
const workspace = dirname(dirname(project));
const inventory = join(project, 'inventory');
const mode = process.argv[2] ?? '--check';
assert(process.argv.length <= 3 && ['--check', '--write'].includes(mode),
  'Usage: node audit-content.mjs [--check|--write]');

// Edition controls from Book合卷计划.md and the seven accepted volume reports.
// Part, code, source directory, numbered chapters, numbered sections, body pages, front pages.
const editions = [
  ['I',   'MA',   'Mathematical Analysis',                 15, 66, 1167, 7],
  ['II',  'ODE',  'Ordinary Differential Equations',         7, 30,  366, 4],
  ['III', 'BPDE', 'Basic Partial Differential Equations',    9, 50,  287, 5],
  ['IV',  'ACA',  'Advanced Complex Analysis',              15, 92,  721, 6],
  ['V',   'MI',   'Measure and Integral',                    6, 38,  299, 5],
  ['VI',  'FA',   'Functional Analysis',                    11, 73,  755, 7],
  ['VII', 'HA',   'Harmonic Analysis',                       9, 67,  448, 5],
];

const volumes = [], inputs = [], chapters = [], sections = [], environments = [];
const read = path => readFileSync(join(workspace, path));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const lines = bytes => bytes.toString('utf8').replace(/^\uFEFF/, '').split(/\r?\n/);
const uncomment = s => s.replace(/(?<!\\)%.*/, '');

// Balanced arguments preserve nested math in titles. This is deliberately a reader
// for these sources, not an expansion engine for arbitrary TeX macros.
function argument(text, offset, open = '{', close = '}') {
  while (/\s/.test(text[offset])) offset++;
  assert.equal(text[offset], open, 'Missing argument near ' + text.slice(offset, offset + 80));
  let depth = 1;
  for (let pos = offset + 1; pos < text.length; pos++) {
    if (text[pos] === '\\') { pos++; continue; }
    if (text[pos] === open) depth++;
    if (text[pos] === close && --depth === 0) return [text.slice(offset + 1, pos), pos + 1];
  }
  assert.fail('Unclosed title argument near ' + text.slice(offset, offset + 80));
}

function printTitle(title) {
  const command = '\\texorpdfstring';
  for (let i; (i = title.indexOf(command)) >= 0;) {
    const [print, pos] = argument(title, i + command.length);
    const [, end] = argument(title, pos);
    title = title.slice(0, i) + print + title.slice(end);
  }
  // TeX writes a delimiter space after control words in the .toc file.
  return title.replace(/(\\[A-Za-z]+)\s+(?=[{$])/g, '$1').replace(/\s+/g, ' ').trim();
}

function sourceHeadings(bytes) {
  const text = lines(bytes).map(uncomment).join('\n');
  const marks = [];
  let line = 1, previous = 0;
  for (const m of text.matchAll(/\\(HAChapter|chapter|section)\b(\*?)[ \t]*/g)) {
    line += text.slice(previous, m.index).split('\n').length - 1;
    previous = m.index;
    if (m[1] === 'section' && m[2]) continue;
    let pos = m.index + m[0].length;
    let short, artwork;
    if (m[1] === 'HAChapter') [artwork, pos] = argument(text, pos);
    if (text[pos] === '[') [short, pos] = argument(text, pos, '[', ']');
    const [long] = argument(text, pos);
    // In \chapter*[image]{title} the optional field is artwork, not a short title.
    const title = printTitle(m[2] ? long : short ?? long);
    const kind = m[2] ? 'unnumbered' : m[1] === 'section' ? 'section' : 'chapter';
    marks.push({ kind, title, line, artwork });
  }
  return marks;
}

function tocHeadings(bytes) {
  const marks = [];
  for (const [index, line] of lines(bytes).entries()) {
    const m = /^\\contentsline\s*\{(chapter|section)\}/.exec(line);
    if (!m) continue;
    const [body, pos] = argument(line, m[0].length);
    const [page, next] = argument(line, pos);
    const [target] = argument(line, next);
    if (!marks.length && m[1] === 'chapter' && body === 'Preface') continue;
    const id = /^\\numberline\s*\{([\d.]+)\}/.exec(body);
    const title = printTitle(body.slice(id?.[0].length ?? 0));
    if (id) assert.equal(target, m[1] + '.' + id[1], title);
    else assert.equal(m[1], 'chapter', title);
    assert.match(page, /^[1-9]\d*$/, title);
    marks.push({ kind: id ? m[1] : 'unnumbered', number: id?.[1] ?? '', title,
      page: Number(page), target, line: index + 1 });
  }
  return marks;
}

function mainInputs(bytes) {
  const source = lines(bytes).map(uncomment);
  const start = source.findIndex(s => s.trim() === '\\mainmatter');
  const end = source.findIndex(s => s.trim() === '\\end{document}');
  assert(start >= 0 && end > start, 'Missing main matter');
  const files = [];
  // The full HA entry does not define HAFirstChapterOnly, so follow its else branch.
  let active = true;
  for (let i = start + 1; i < end; i++) {
    const line = source[i].trim();
    if (line === '\\ifdefined\\HAFirstChapterOnly\\else') continue;
    if (line === '\\ifdefined\\HAFirstChapterOnly') { active = false; continue; }
    if (line === '\\else' || line === '\\fi') { active = true; continue; }
    assert(!/^\\if/.test(line), 'Review new conditional in full entry: ' + line);
    if (!active) continue;
    const m = /^\\input\s*\{(chapters\/[^}]+)\}$/.exec(line);
    if (!m) continue;
    const path = m[1].endsWith('.tex') ? m[1] : m[1] + '.tex';
    files.push({ path, line: i + 1 });
  }
  return files;
}

// Count written environments in each input, including nested HA figures.
// These counts are not a proxy for the number of items in a textbook.
function countEnvironments(bytes, dir, input) {
  const strip = file => lines(file).map(uncomment).join('\n');
  const main = strip(bytes);
  // The figures use conditionals for drawing coordinates, colours and node text.
  assert(!/\\else\b/.test(main), 'Review new chapter branch: '+input.source);
  const text = main.replace(/\\input\{(figures\/[^}]+)\}/g,
    (_, name) => strip(read(dir + name + (name.endsWith('.tex') ? '' : '.tex'))));
  assert(!/\\(?:input|include)\b/.test(text), 'Review nested input: '+input.source);
  const names = ['definition','assumption','theorem','lemma','proposition','corollary','observation',
    'example','exercise','HAexercise','problem','remark','proofidea','proof','solution',
    'figure','HAvisual','tikzpicture'];
  const counts = Object.fromEntries(names.map(name => [name, 0]));
  const stack = [];
  for (const [,kind,name] of text.matchAll(/\\(begin|end)\s*\{([^}]+)\}/g)) {
    if (kind === 'begin') {
      stack.push(name);
      if (Object.hasOwn(counts,name)) counts[name]++;
    } else assert.equal(stack.pop(),name,input.source);
  }
  assert.equal(stack.length,0,input.source);
  const {input_id, part, course, chapter, role} = input;
  environments.push({input_id,part,course,chapter,role,...counts,
    manual_figure_steps: [...text.matchAll(/\\refstepcounter\{figure\}/g)].length});
}

function checkHarmonicExercises(bytes, chapter) {
  const text = lines(bytes).map(uncomment).join('\n');
  const prefix = chapter || 'C';
  const expected = { 1: 18, 2: 12, 3: 15, 4: 14, 5: 11, 6: 13, 7: 0, 8: 12, 9: 0, C: 38 };
  const ids = Array.from({ length: expected[prefix] }, (_, i) => prefix + '.' + (i + 1));
  const questions = [...text.matchAll(/\\begin\{HAexercise\}\{([^}]+)\}/g)];
  const solutions = [...text.matchAll(/\\begin\{solution\}\[Mission Report\\enspace ([^\]]+)\]/g)];
  assert.deepEqual(questions.map(m => m[1]), ids, 'HA questions ' + prefix);
  assert.deepEqual(solutions.map(m => m[1]), ids, 'HA solutions ' + prefix);
  for (const [i, question] of questions.entries()) {
    assert(question.index < solutions[i].index &&
      solutions[i].index < (questions[i + 1]?.index ?? text.length), 'HA order ' + ids[i]);
  }
  const starts = [...text.matchAll(/\\HAExerciseGroup\{([^}]+)\}/g)].map(m => m[1]);
  assert.deepEqual(starts, chapter ? [] : ['C.1', 'C.10', 'C.20', 'C.31']);
  return ids.length;
}

for (const [part, course, folder, expectedCh, expectedSec, bodyPages, frontPages] of editions) {
  const stem = folder.replaceAll(' ', '-');
  const dir = 'Book/' + folder + '/';
  const entry = dir + stem + '.tex';
  const full = dir + 'build/full/' + stem;
  const sourceEntry = read(entry), toc = read(full + '.toc');
  const files = mainInputs(sourceEntry);
  const recorded = lines(read(full + '.fls')).map(line =>
    /^INPUT (?:\.\/)?(chapters\/.+\.tex)$/.exec(line)?.[1]).filter(Boolean);
  // XeTeX's recorder logs multiple opens of one file. Compare first-open order.
  assert.deepEqual(files.map(f => f.path), [...new Set(recorded)], entry + ' vs .fls');
  const total = Number(/\\@abspage@last\{(\d+)\}/.exec(read(full + '.aux').toString())?.[1]);
  assert.equal(total, bodyPages + frontPages, full + '.aux');

  const contents = tocHeadings(toc);
  let cursor = 0, chapter = 0, section = 0, numSections = 0, previousPage = 0;
  for (const file of files) {
    const source = dir + file.path;
    const bytes = read(source);
    const headers = sourceHeadings(bytes);
    assert(headers.length && !headers.slice(1).some(h => h.kind !== 'section'), source);
    const role = headers[0].kind === 'section' ? 'continuation' : headers[0].kind;
    const first = contents[cursor];
    const input_id = inputs.length + 1;
    if (role === 'continuation') {
      assert.equal(course, 'FA');
      assert(file.path.endsWith('chapter06-Functional-11-Continuous.tex'));
      assert.equal(first.number, '11.3');
    }
    if (role === 'unnumbered') {
      assert.equal(course, 'HA');
      assert.equal(headers[0].title, 'Comprehensive Exercises');
      assert.equal(headers.length, 1);
      assert.equal(file, files.at(-1));
    }
    if (course === 'BPDE' && [1, 9].includes(chapter + 1))
      assert(file.path.endsWith('-' + (chapter + 1) + '-final.tex'), source);

    for (const h of headers) {
      const t = contents[cursor++];
      const location = source + ':' + h.line + ' vs ' + full + '.toc:' + t?.line;
      assert(t, location);
      assert.equal(h.kind, t.kind, location);
      assert.equal(h.title, t.title, location + ' — ' + h.title + ' / ' + t.title);
      assert(t.page >= previousPage && t.page <= bodyPages, location);
      previousPage = t.page;
      const detail = { title: h.title, printed_page: t.page, source, source_line: h.line,
        toc_line: t.line, toc_target: t.target };
      if (h.kind === 'section') {
        assert.equal(t.number, chapter + '.' + (++section), location);
        sections.push({ part, course, input_id, chapter, section: t.number, ...detail });
        numSections++;
        chapters.at(-1).sections++;
      } else {
        const number = h.kind === 'chapter' ? String(++chapter) : '';
        assert.equal(t.number, number, location);
        if (h.artwork) assert.equal(Number(h.artwork), chapter, location);
        section = 0;
        chapters.push({ part, course, input_id, kind: h.kind, chapter: number,
          ...detail, sections: 0,
          ha_exercise_pairs: course === 'HA' ? checkHarmonicExercises(bytes, number) : '' });
      }
    }
    inputs.push({ input_id, part, course, entry, entry_line: file.line, source,
      role, chapter: role === 'unnumbered' ? '' : chapter, printed_page: first.page,
      sections: headers.filter(h => h.kind === 'section').length,
      bytes: bytes.length, sha256: sha(bytes) });
    countEnvironments(bytes,dir,inputs.at(-1));
  }
  assert.equal(cursor, contents.length, full + '.toc');
  assert.equal(contents[0].page, 1, full + '.toc');
  assert.equal(chapter, expectedCh, course);
  assert.equal(numSections, expectedSec, course);
  volumes.push({ part, course, title: folder, inputs: files.length,
    chapters: chapter, sections: numSections, body_pages: bodyPages, total_pages: total,
    entry, entry_sha256: sha(sourceEntry), toc: full + '.toc', toc_sha256: sha(toc) });
}

assert.equal(inputs.length, 74);
assert.equal(environments.length, 74);
for (const [name,expected] of Object.entries({manual_figure_steps:17, HAvisual:50, HAexercise:133, solution:133})) {
  assert.equal(environments.filter(r=>r.course==='HA').reduce((n,r)=>n+r[name],0),expected);
}
assert.equal(chapters.length, 73);
assert.equal(sections.length, 416);
assert.equal(chapters.at(-1).kind, 'unnumbered');
assert.equal(chapters.reduce((sum, row) => sum + Number(row.ha_exercise_pairs), 0), 133);
assert.deepEqual(sections.filter(s => s.course === 'MA' && s.chapter === 6).slice(-2)
  .map(s => s.title), ['Some Applications of Integration', 'Improper Integrals']);

function csv(rows) {
  const fields = Object.keys(rows[0]);
  function cell(value) {
    const s = String(value);
    return /[",\r\n]/.test(s) ? '"' + s.replaceAll('"', '""') + '"' : s;
  }
  return [fields.join(','), ...rows.map(r => fields.map(k => cell(r[k])).join(','))]
    .join('\r\n') + '\r\n';
}

for (const [name, rows] of Object.entries({ volumes, inputs, chapters, sections, environments })) {
  const destination = join(inventory, name + '.csv');
  const data = csv(rows);
  if (mode === '--write') {
    mkdirSync(inventory, { recursive: true });
    writeFileSync(destination, data);
  } else {
    assert(readFileSync(destination, 'utf8') === data, name + '.csv differs from approved inputs');
  }
}
console.log('Content ' + mode + ' OK: 7 full entries, 74 files, 72 numbered chapters, ' +
  '1 unnumbered exercise set, 416 numbered sections.');
