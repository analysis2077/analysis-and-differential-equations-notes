"""Check the Part IV course-specific layout and interactive links after compilation."""
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
PROOF = ROOT / 'build/part-iv/ADE-Part-IV.pdf'
REPORT = ROOT / 'build/review/aca/details.txt'
pdf = PdfReader(PROOF)
targets = {k: pdf.get_destination_page_number(v)+1 for k, v in pdf.named_destinations.items()}
results = []


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def extract(*options):
    proc = subprocess.run(['pdftotext', *options, '-enc', 'UTF-8', PROOF.name, '-'],
                          cwd=PROOF.parent, capture_output=True, check=True)
    check(not proc.stderr, proc.stderr)
    return proc.stdout.decode('utf-8')


def links(n):
    return [str(a.get_object()['/A']['/D']) for a in pdf.pages[n-1].get('/Annots', [])]


pages = [''] + [' '.join(t.split()) for t in extract('-layout').split('\f')]
intro = targets['ade.guide.ACA.0']
front = targets['chapter.4.1'] - 1
check(intro == 4 and front == intro+1 and len(pdf.pages)-front == 721,
      'Expected two contents pages, two guide pages and 721 pages of course text')
check(sum(len(links(i)) for i in range(2, intro)) == 2*(15+92), 'Part IV contents links')
check('Robert E. Greene' in pages[intro] and 'Steven G. Krantz' in pages[intro] and
      'supplementary reading' in pages[front] and 'John B. Conway' in pages[front], 'Revised reading guide')
guide = ['example.example.4.1.30', 'example.example.4.6.45', 'example.example.4.7.8',
         'theorem.theorem.4.6.42', 'theorem.theorem.4.11.24', 'theorem.theorem.4.13.7',
         'exercise.exercise.4.15.39']
check(links(front) == guide, 'Unexpected links in reading guide')
check([targets[k]-front for k in guide] == [23,284,310,282,530,620,713], 'Reading guide targets')
results.append(f'Greene-Krantz guide: pages {intro}-{front}, seven links to {[targets[k] for k in guide]}.')

for ch, student in [(7,'Azusa'), (13,'Kazusa'), (14,'Natsu')]:
    n = targets[f'chapter.4.{ch}']
    check(all(word in pages[n] for word in ['TRINITY DOSSIER',student,'ADVICE','CHAPTER DUTY']),
          f'Chapter {ch} profile')
    check(all(word in pages[n+1] for word in ['MAIN OBJECTIVE','ROUTE','PREREQUISITES','OUTPUT']),
          f'Chapter {ch} route')
    results.append(f'Chapter {ch}: {student} profile on {n}, complete route on {n+1}.')

# The two theorems are grouped by cleveref before the proposition.
triple = ['theorem.theorem.4.11.34','theorem.theorem.4.11.40','proposition.proposition.4.11.36']
n = front+542
check(links(n)[:3] == triple and [targets[k]-front for k in triple] == [538,542,539],
      'Chapter 11 compound reference')
results.append(f'Page {n}: Theorems 11.34, 11.40 and Proposition 11.36 -> {[targets[k] for k in triple]}.')

n = front+598
check(targets['section.4.12.4'] == targets['exercise.exercise.4.12.39'] == n,
      'Exercise 12.39 detached from section 12.4')
check(re.search(r'12\.4 Exercises .*?12\.39 .*?\(a\).+?\(b\).+?\(c\).+?\(d\).+?exist\.',pages[n]),
      f'Exercise 12.39 is not complete on page {n}')
results.append(f'Page {n}: heading 12.4 and all four parts of Exercise 12.39 together.')
check('\u2224' in pages[front+703], 'Check MSBM10 not-divides sign in Chapter 15')

# Poppler can divide a heading into two XML lines at the title gap.
for n, start, end in [(front+553,'Exercise 11.51','Exercise 33'), (front+585,'Theorem 12.19','Complement Components'),
                      (front+720,'Exercise 15.46','Exercise 16')]:
    # Poppler may expose TeX math control glyphs that XML 1.0 cannot parse.
    # Replace them only in this geometric heading query, never in the text checks.
    xml = extract('-f',str(n),'-l',str(n),'-bbox-layout')
    tree = ElementTree.fromstring(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '\ufffd', xml))
    lines = [(float(el.get('xMin')), float(el.get('yMin')), float(el.get('xMax')),
              ' '.join(w.text for w in el.findall('{*}word'))) for el in tree.iterfind('.//{*}line')]
    y = next(top for _, top, _, title in lines if title.startswith(start))
    parts = sorted(line for line in lines if abs(line[1]-y)<.3)
    measured = (parts[-1][2]-parts[0][0])*25.4/72
    check(parts[-1][3].endswith(end) and 136.8 <= measured <= 137.1,
          f'{start}: truncated or unexpected title width {measured} mm')
    results.append(f'Page {n}: {start} title {measured:.2f} mm, complete through "{end}".')

REPORT.parent.mkdir(exist_ok=True,parents=True)
REPORT.write_text('\n'.join(results)+'\n',encoding='utf-8')
print('\n'.join(results))
