// Static audit of the seven accepted editions. No TeX engine or subprocesses.
// Default: compare with inventory. --write: refresh the two CSVs after validation.
import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const editions = [
  ['I',   'MA',   'Mathematical Analysis'],
  ['II',  'ODE',  'Ordinary Differential Equations'],
  ['III', 'BPDE', 'Basic Partial Differential Equations'],
  ['IV',  'ACA',  'Advanced Complex Analysis'],
  ['V',   'MI',   'Measure and Integral'],
  ['VI',  'FA',   'Functional Analysis'],
  ['VII', 'HA',   'Harmonic Analysis'],
];
const args = process.argv.slice(2);
assert(args.length === 0 || (args.length === 1 && ['--write', '--check'].includes(args[0])),
  'Usage: node tools/audit-references.mjs [--check | --write]');
const read = file => readFileSync(file, 'utf8').replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');

function readLabels(aux, course) {
  const labels = new Map();
  const companions = new Set();
  for (const [index, line] of aux.split('\n').entries()) {
    if (!line.startsWith('\\newlabel{')) continue;
    const where = course + '.aux:' + (index + 1);
    const companion = line.match(/^\\newlabel\{([^{}]+)@cref\}/);
    if (companion) {
      assert(!companions.has(companion[1]), where + ' duplicate cleveref entry');
      companions.add(companion[1]);
      continue;
    }
    // These hyperref records have a numeric printed page and a possibly nested
    // title. Retain TeX in a manually tagged number, dropping its outer group.
    const row = line.match(/^\\newlabel\{([^{}]+)\}\{\{((?:[^{}]|\{[^{}]*\})*)\}\{(\d+)\}\{.*\}\{([^{}]+)\}\{\}\}$/);
    assert(row, where + ' unexpected label format: ' + line);
    const [, key, number, page, anchor] = row;
    assert(!labels.has(key), where + ' duplicate label: ' + key);
    labels.set(key, { key, number: number.replace(/^\{([^{}]*)\}$/, '$1'), page, anchor, auxLine: index + 1 });
  }
  assert(labels.size, course + ' missing labels');
  assert.deepEqual(companions, new Set(labels.keys()), course + ' mismatched cleveref records');
  return labels;
}

// Read only local sources actually recorded by the full (solutions included) job.
// The recorder lists many inputs twice, both with and without a leading "./".
function localSources(fls, entry) {
  const files = new Set();
  for (const line of fls.split('\n')) {
    if (!line.startsWith('INPUT ')) continue;
    const file = line.slice(6).replaceAll('\\', '/').replace(/^\.\//, '');
    if (/^(?:[a-z]:|\/)/i.test(file) || !/\.(?:tex|sty|cls)$/.test(file)) continue;
    assert(!file.split('/').includes('..'), 'Unexpected input path ' + file);
    assert(file === entry || /^(?:(?:config|chapters|frontmatter|figures)\/|ba-[^/]+\.(?:sty|cls)$)/.test(file),
      'Review unclassified source in .fls: ' + file);
    files.add(file);
  }
  assert(files.has(entry) && files.has('frontmatter/preface.tex'), 'Incomplete .fls: ' + entry);
  return files;
}

function readEdition([part, course, name]) {
  const folder = join(root, '..', name);
  const base = name.replaceAll(' ', '-');
  const full = join(folder, 'build', 'full', base);
  const labels = readLabels(read(full + '.aux'), course);
  const files = localSources(read(full + '.fls'), base + '.tex');
  const refs = [];
  let chapterFiles = 0;
  for (const file of files) {
    if (file.startsWith('chapters/')) chapterFiles++;
    const source = read(join(folder, file))
      // Consume escaped percent signs first. Keep line breaks for source locations.
      .replace(/\\[^\n]|%[^\n]*/g, text => text.startsWith('%') ? '' : text);
    const path = 'Book/' + name + '/' + file;
    const tokens = /\\(?:([a-zA-Z]*[rR]ef|label)\b\*?\s*[\[{]([^{}\]]+)[\]}]|BPDEChapterNumber\s*\{[^{}]*\}\s*\{([^{}]+)\}|begin\{HAexercise\}\s*\{([^{}]+)\})/g;
    let line = 1, offset = 0;
    for (const hit of source.matchAll(tokens)) {
      while (offset < hit.index) if (source[offset++] === '\n') line++;
      const command = hit[1] ?? (hit[3] ? 'BPDEChapterNumber' : 'HAexercise');
      const raw = hit[2] ?? hit[3] ?? ('fa:ex:' + hit[4]);
      if (course === 'BPDE' && command === 'ref' && raw === '#2') continue;
      if (course === 'HA' && command === 'label' && ['sec:#3', 'fa:ex:#1'].includes(raw)) continue;
      for (const item of raw.split(',')) {
        const key = item.trim();
        const label = labels.get(key);
        const at = path + ':' + line;
        assert(label, at + ' missing from full .aux: ' + key);
        const occurrence = { key, command, path, line };
        if (command === 'label' || command === 'HAexercise') {
          assert(!label.definition, at + ' multiple definitions: ' + key);
          label.definition = occurrence;
        } else {
          refs.push(occurrence);
        }
      }
    }
  }
  for (const label of labels.values()) {
    assert(label.definition, course + ' missing source for ' + label.key);
  }
  return { part, course, chapterFiles, labels, refs };
}

function sharedValues(books, getValues) {
  const counts = new Map();
  for (const book of books) {
    for (const value of new Set(getValues(book))) counts.set(value, (counts.get(value) ?? 0) + 1);
  }
  return new Set([...counts].filter(([, count]) => count > 1).map(([value]) => value));
}

const books = editions.map(readEdition);
const conflicts = sharedValues(books, book => book.labels.keys());
const sharedAnchors = sharedValues(books, book => [...book.labels.values()].map(label => label.anchor));
const keys = new Set();
const labels = [['part', 'course', 'source_key', 'merged_key', 'number', 'printed_page',
  'source_anchor', 'source', 'source_line', 'command', 'aux_line']];
const changes = [['source_key', 'part', 'course', 'merged_key', 'kind', 'command', 'source', 'source_line']];
const summary = [];
for (const { part, course, chapterFiles, labels: records, refs } of books) {
  let renamed = 0, affected = 0;
  for (const label of records.values()) {
    const { key, number, page, anchor, definition, auxLine } = label;
    const merged = conflicts.has(key) ? key.replace(':', ':' + course.toLowerCase() + ':') : key;
    assert(!keys.has(merged), 'Duplicate proposed key: ' + merged);
    keys.add(merged);
    labels.push([part, course, key, merged, number, page, anchor, definition.path, definition.line, definition.command, auxLine]);
    if (conflicts.has(key)) {
      assert(key !== merged && definition.command === 'label', 'Review generated or untyped key: ' + key);
      renamed++;
      const add = (kind, loc) => changes.push([key, part, course, merged, kind, loc.command, loc.path, loc.line]);
      add('definition', definition);
      for (const ref of refs.filter(r => r.key === key)) {
        add('reference', ref);
        affected++;
      }
    }
  }
  summary.push({ part, course, chapterFiles, labels: records.size, references: refs.length, renamed, affected });
}
const [header, ...rows] = changes;
rows.sort(([left], [right]) => left === right ? 0 : left < right ? -1 : 1);
const total = field => summary.reduce((sum, item) => sum + item[field], 0);
console.table(summary);
console.log('Source definitions:', total('labels'), '| References:', total('references'),
  '| Shared keys:', conflicts.size, '| Proposed unique keys:', keys.size);
console.log('Proposed changes:', total('renamed'), 'definitions and', total('affected'), 'references',
  '| Shared anchor names in separate .aux files:', sharedAnchors.size);

function csv(table) {
  const quote = value => /[",\r\n]/.test(value) ? '"' + String(value).replaceAll('"', '""') + '"' : value;
  return table.map(row => row.map(quote).join(',')).join('\n') + '\n';
}

const inventory = join(root, 'inventory');
for (const [name, table] of [['labels.csv', labels], ['reference-changes.csv', [header, ...rows]]]) {
  const target = join(inventory, name);
  const content = csv(table);
  if (args.includes('--write')) {
    mkdirSync(inventory, { recursive: true });
    writeFileSync(target, content, 'utf8');
    console.log('Wrote', name);
  } else {
    assert(read(target) === content, name + ' differs from current sources or recorded builds');
    console.log('Verified', name);
  }
}
