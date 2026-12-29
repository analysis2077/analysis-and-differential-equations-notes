"""Check Part VI bookmark hierarchy, equation links and the chapter 11 join."""
from collections import Counter
from itertools import groupby
from pathlib import Path
import csv
import re
import shutil
import subprocess
from pypdf import PdfReader

root = Path(__file__).resolve().parents[1]
course = root.parent / 'Functional Analysis/output/pdf/Functional-Analysis.pdf'
target = root / 'build/part-vi/ADE-Part-VI.pdf'
report = root / 'build/review/fa/functional-special.txt'
before, after = PdfReader(course), PdfReader(target)
old, new = before.named_destinations, after.named_destinations


def check(valid, message):
    if not valid:
        raise ValueError(message)


def page(pdf, dest):
    return pdf.get_destination_page_number(dest) + 1


def coordinate(pdf, dest):
    return (page(pdf, dest), round(float(dest.left), 2), round(float(dest.top), 2))


def targets(n):
    values = []
    for ref in after.pages[n-1].get('/Annots', []):
        obj = ref.get_object()
        if obj.get('/Subtype') == '/Link':
            values.append(str(obj['/Dest'] if '/Dest' in obj else obj['/A']['/D']))
    return values


def bookmarks(node, parent=''):
    while node:
        curr = node.get_object()
        name = str(curr['/Dest'] if '/Dest' in curr else curr['/A']['/D'])
        yield name, (str(curr['/Title']), parent)
        if '/First' in curr:
            yield from bookmarks(curr['/First'], name)
        node = curr.get('/Next')


check(len(after.pages)==762, 'Expected 755 body pages plus 7 introductory pages')
book = dict(bookmarks(after.trailer['/Root']['/Outlines']['/First']))
original = dict(bookmarks(before.trailer['/Root']['/Outlines']['/First']))
check(len(book)==113 and book['ade.guide.FA.0'][1]=='part.6', 'Unexpected Part VI outline')
check(page(after, new['ade.guide.FA.0'])==4, 'Guide should be on pages 4-7')
manual = [s for s in original if s.startswith('fa.extra.')]
check(len(manual)==16 and [s for s in book if s.startswith('fa.extra.')]==manual, 'Supplement bookmarks')
for key in manual:
    title, parent = original[key]
    check(book[key]==(title,parent.replace('section.', 'section.6.', 1)), key+' heading/parent')
    check(coordinate(before,old[key])==coordinate(after,new[key]), key+' target')
subsections = [s for s in original if s.startswith('subsection.')]
check(len(subsections)==11, 'Original subsection count changed')
for key in subsections:
    merged = key.replace('subsection.', 'subsection.6.', 1)
    check(book[merged][0]==original[key][0], 'Subsection '+key)
    check(coordinate(before,old[key])==coordinate(after,new[merged]), 'Subsection target '+key)
expected = [8,32,68,125,180,240,307,354,405,431,513]
check([page(after, new['chapter.6.'+str(i)]) for i in range(1,12)]==expected, 'Chapter starts')
for i in range(1,5):
    src = old[f'section.11.{i}']
    dst = new[f'section.6.11.{i}']
    check(coordinate(before,src)==coordinate(after,dst), 'Chapter 11 section '+str(i))
    check(book[f'section.6.11.{i}'][1]=='chapter.6.11', 'Separate continuation heading')
check(page(after,new['section.6.11.3'])==636, 'Check section 11.3')
# Let the contents flow freely while keeping a chapter with its first section.
contents = []
page_entries = []
for n in range(2, page(after, new['ade.guide.FA.0'])):
    entries = []
    for key, hits in groupby(targets(n)):
        check(len(list(hits))>=2, f'Contents PDF {n}: missing title or folio link for {key}')
        entries.append(key)
    check(entries and not entries[-1].startswith('chapter.'), f'Contents PDF {n}: empty or orphan heading')
    contents.extend(entries)
    page_entries.append(f'Contents PDF {n}: {len(entries)} entries, {entries[0]} through {entries[-1]}.')
check(contents==[k for k in book if k.startswith(('chapter.6.', 'section.6.'))], 'Contents order')
inputs = list(csv.DictReader((root/'inventory/fa-inputs.csv').read_text(encoding='utf-8-sig').splitlines()))
sources = [(root / r['target']).read_text(encoding='utf8') for r in inputs]
check([v.count(r'\BAChapterBriefing') for v in sources]==[1]*10+[0,0], 'Chapter cards')
check(sources[11].startswith(r'\section[') and r'\chapter' not in sources[11], 'Continuation starts with section')
check([s.count(r'\tag{') for s in sources]==[0,0,0,33,0,0,0,0,25,0,149,266], 'Manual formula counts')
aux = target.with_suffix('.aux').read_text(encoding='utf8')
anchors = {k:a for k,a in re.findall(r'^\\newlabel\{([^{}]+)\}\{\{.*\}\{([^{}]+)\}\{\}\}$',aux,re.M) if not k.endswith('@cref')}
labels = [r for r in csv.DictReader((root/'inventory/labels.csv').open(encoding='utf-8-sig'))
          if r['course']=='FA' and r['source_key'].startswith('eq:hy-')]
check(len(labels)==13, 'Hille-Yosida label count')
seq = re.findall(r'\\eqref\{(eq:hy-[^{}]+)\}', sources[8])
check(len(seq)==15 and len(set(seq))==13, 'Chapter 9 equation references')
by_dest = {anchors[r['merged_key']]:r['source_key'] for r in labels}
seen = [by_dest[k] for n in range(405,431) for k in targets(n) if k in by_dest]
check(seq==seen, 'Order of chapter 9 equation links')
lines = ['Part VI: 762 pages, 113 bookmarks including 16 manual and 11 numbered subsection bookmarks.',
         *page_entries,
         'Guide 4-7. Continuation 11.3 starts on 636. No chapter 11 portrait.',
         '473 manual tags. Equation references in Chapter 9: 15 to 13 targets.']
for row in labels:
    key = row['source_key']
    dest = new[anchors[row['merged_key']]]
    check(coordinate(before,old[row['source_anchor']])==coordinate(after,dest), key+' position')
    lines.append(f"{key}: ({row['number']}) -> PDF {page(after,dest)}, {Counter(seq)[key]} links")
for n,key,landing in [(38,'prop:operator-norm-formulas',37), (262,'ex:mazur-tail-convex-combinations',195),
                      (262,'thm:lp-strong-subsequence',248),(478,'sec:one-dimensional-boundary-value-problems',454)]:
    check(anchors[key] in targets(n) and page(after,new[anchors[key]])==landing, key+' correction')
    lines.append(f'Correction: PDF {n} -> {landing} ({key})')
exe = shutil.which('pdftotext')
def extract(pdf):
    raw = subprocess.run([exe,'-raw','-enc','UTF-8',pdf.name,'-'],cwd=pdf.parent,capture_output=True,check=True)
    return raw.stdout.decode('utf8').replace('\r','').split('\f')
a,b = extract(course), extract(target)
for n in [23,262,476,486,487,488,513,636,695,762]:
    def body(p):
        # Superscript p in the Chapter 6 running head ends a raw text line.
        p = re.sub(r'\nArchive Page \d+\s*$', '', p)
        return re.sub(r'^(Chapter 6 \| Lp\nSpaces|Chapter \d+ \| [^\n]+|\d+\.\d+ [^\n]+)\n','',p)
    check(body(a[n-1])==body(b[n-1]), f'Correction, continuation or end page changed at {n}')
lines.extend(['Corrected pages 23, 262, 486-488 preserved. Equation 10.27 on page 476 unchanged.',
              'Checked opening of 11, sections 11.3 and 11.4 and final page.'])
report.parent.mkdir(parents=True,exist_ok=True)
report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
