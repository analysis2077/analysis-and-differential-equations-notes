"""Compare the complete Part VII proof with the approved HA edition, without TeX."""
import argparse
import csv
import hashlib
import io
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'build/part-vii/ADE-Part-VII.pdf'
REPORT = ROOT / 'build/review/ha/compare.txt'
GROUPS = {
    'C.1': 'Fourier series, compactness and sharp inequalities',
    'C.10': 'Oscillation, maximal functions and planar averages',
    'C.20': 'Lacunary series and singular integrals',
    'C.31': 'Imaginary powers and spherical maximal functions',
}
NUMBERED = ('definition', 'theorem', 'lemma', 'proposition', 'corollary', 'example', 'figure')
# Superscripts in three running heads put part of the header on another raw line.
HEAD = re.compile(
    r'^(?:Chapter 6 \| H1\nand BMO|1\.6 The Fourier transform of L1\nfunctions'
    r'|1\.8 The Fourier transform on Lp\n, 1 < p ≤ 2'
    r'|Chapter [1-9] \| .+|[1-9]\.\d+ [^\n]+|Comprehensive Exercises|'
    + '|'.join(map(re.escape, GROUPS.values())) + r')\n')
FOOT = re.compile(r'\nArchive Page (?:[ivxlcdm]+|[0-9]+)\s*\Z')
# All 133 exercise titles start with a capital. References in prose (e.g.
# "Exercise 2.10 varies ...") must not be mistaken for exercise headings.
EXERCISE = re.compile(r'^(Exercise|Mission Report) ([1-9C]\.\d+)(?: [A-Z]|$)', re.M)


def inventory(name):
    with (ROOT / 'inventory' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return [r for r in csv.DictReader(f) if r['course'] == 'HA']


def with_book_cmap(source):
    # MSBM10 has no /ToUnicode in the approved edition. Use the book's actual
    # map on that font alone, in memory. No text substitutions or file edits.
    doc = PdfWriter(clone_from=source)
    cmap = DecodedStreamObject()
    cmap.set_data((ROOT / 'config/cmap/msbm10').read_bytes())
    for page in doc.pages:
        for font in page['/Resources'].get('/Font', {}).values():
            obj = font.get_object()
            if obj['/BaseFont'].split('+')[-1] == 'MSBM10' and '/ToUnicode' not in obj:
                obj[NameObject('/ToUnicode')] = cmap
    data = io.BytesIO()
    doc.write(data)
    return data.getvalue()


def extract(pdf, mapped=False):
    exe = shutil.which('pdftotext')
    if not exe:
        raise SystemExit('Put pdftotext on PATH.')
    result = subprocess.run([exe, '-raw', '-enc', 'UTF-8', '-' if mapped else pdf.name, '-'],
                            input=with_book_cmap(pdf) if mapped else None,
                            cwd=pdf.parent, capture_output=True, check=True)
    if result.stderr:
        raise SystemExit(result.stderr.decode('utf8', 'replace'))
    pages = result.stdout.decode('utf8').replace('\r', '').rstrip(' \n\f').split('\f')
    starts = [(int(m[1]), n) for n, p in enumerate(pages)
              if (m := re.match(r'^SERIKA MISSION (\d+)\n', p))]
    if [i for i, _ in starts] != list(range(1, 10)):
        raise ValueError(f'{pdf.name}: expected nine ordered missions, got {starts}')
    cuts = [n for _, n in starts]
    [exercises] = [n for n, p in enumerate(pages)
                   if p.startswith('Comprehensive Exercises\nThe numbers C.1')]
    if exercises <= cuts[-1]:
        raise ValueError('The comprehensive exercise set must follow Chapter 9')
    cuts.extend([exercises, len(pages)])
    [guide] = [n for n, p in enumerate(pages[:cuts[0]])
               if p.startswith('Harmonic Analysis\nThese notes follow')]
    proof = pages[0].startswith('PART VII')
    if proof and guide+2 != cuts[0]:
        raise ValueError('Expected two guide pages immediately before Chapter 1')
    parts = []
    for group, (lo, hi) in enumerate([(guide, guide+2), *zip(cuts, cuts[1:])]):
        body = []
        for n in range(lo, hi):
            text, footer = FOOT.subn('', pages[n])
            if not footer:
                raise ValueError(f'{pdf.name}: missing folio on PDF page {n+1}')
            if n > lo:
                pattern = HEAD if group else re.compile(r'^(?:Preface|Harmonic Analysis)\n')
                text, header = pattern.subn('', text)
                if not header:
                    raise ValueError(f'{pdf.name}: unknown running head on PDF page {n+1}: {text[:60]!a}')
            body.append(text)
        parts.append((lo+1, body))
    return parts


def normalize(text):
    # Avoid removing control characters used as mathematical glyphs.
    return re.sub(r'[ \t\n]+', '', text)


def compare_group(label, reference, candidate, lines, issues):
    a, before = reference
    b, after = candidate
    left, right = [normalize(p) for p in before], [normalize(p) for p in after]
    exact = sum(x == y for x, y in zip(before, after))
    equal = sum(x == y for x, y in zip(left, right))
    x, y = ''.join(left), ''.join(right)
    lines.append(f'{label} | {a}-{a+len(left)-1} | {b}-{b+len(right)-1} | '
                 f'{exact}/{len(left)} | {equal}/{len(left)} | {x==y}')
    if x != y:
        i = next((k for k, (s, t) in enumerate(zip(x, y)) if s != t), min(len(x), len(y)))
        for name, text, pages, start in [('course', x, left, a), ('candidate', y, right, b)]:
            page, end = start, 0
            for page, chunk in enumerate(pages, start):
                end += len(chunk)
                if end > i:
                    break
            issues.append(f'{label}, {name} PDF {page}, first difference near {text[max(0,i-30):i+50]!r}')
    return exact


def audit_group(ch, text, row, labels, totals, issues):
    local = [r for r in labels if r['number'].startswith(ch+'.')]
    for kind in NUMBERED:
        expected = {r['number'] for r in local if r['source_anchor'].startswith(kind+'.')}
        seen = set(re.findall(r'^'+kind.title()+rf' ({ch}\.\d+)\b', text, re.M))
        count = int(row['manual_figure_steps' if kind == 'figure' else kind])
        if seen != expected or len(seen) != count:
            issues.append(f'{ch}: {kind} count {len(seen)}/{count}, unexpected {seen-expected}, missing {expected-seen}')
        totals[kind] += len(seen)
    proofs = len(re.findall(r'^(?:Proof(?:\.| of )|Completion of Theorem |Necessity\.)', text, re.M))
    if proofs != int(row['proof']):
        issues.append(f'{ch}: found {proofs} proofs, expected '+row['proof'])
    totals['proof'] += proofs
    numbers = [r['number'] for r in local if r['source_anchor'].startswith('HAexercise.')]
    expected = [(kind, n) for n in numbers for kind in ('Exercise', 'Mission Report')]
    headings = EXERCISE.findall(text)
    if (headings != expected or len(numbers) != int(row['HAexercise']) or
            len(numbers) != int(row['solution'])):
        issues.append(f'{ch}: exercise/answer sequence mismatch')
    totals.update(kind for kind, n in headings)
    if ch == 'C':
        for num, title in GROUPS.items():
            if text.count(title) != 1 or not re.search(re.escape(title)+r'\nExercise '+re.escape(num)+r' ', text):
                issues.append('Missing or misplaced group at '+num)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', nargs='?', type=Path, default=DEFAULT)
    parser.add_argument('--self-test', action='store_true', help='test the accepted edition without writing files')
    args = parser.parse_args()
    record = next(r for r in inventory('source-files') if r['kind']=='published-pdf')
    source = ROOT.parents[1] / record['source']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['sha256']:
        raise SystemExit('The accepted HA PDF has changed since the inventory.')
    original = extract(source)
    accepted = extract(source, mapped=True)
    actual = accepted if args.self_test else extract(args.pdf.resolve())
    env, labels = inventory('environments'), inventory('labels')
    expected_tags = {r['number'] for r in labels if r['source_anchor'].startswith('equation.')}
    issues, totals, tags = [], Counter(), set()
    raw_matches = sum(x == y for (_,a), (_,b) in zip(original,actual) for x,y in zip(a,b))
    differences = Counter()
    changed = []
    for (start, a), (_, b) in zip(original,accepted):
        for n,(p,q) in enumerate(zip(a,b),start):
            if p != q:
                changed.append(n)
                differences.update((x,y) for x,y in zip(p,q) if x != y)
            if len(p) != len(q):
                issues.append(f'Unexpected text length after mapping on course PDF page {n}')
    if set(differences) - {('[','^'), ('\\','^')}:
        issues.append('Unexpected differences in the MSBM10 map')
    lines = ['Source self-test against its mapped copy' if args.self_test else f'Compared {source.name} with {args.pdf.name}',
             'Running heads and folios excluded. Normalized comparisons also ignore ordinary whitespace.',
             f'Raw page matches before applying MSBM10 to the source: {raw_matches}',
             f'MSBM10 wide hats: {sum(differences.values())} on {len(changed)} course PDF pages {changed}',
             'Applying the book MSBM10 ToUnicode map to the source in memory only.',
             'Group | course | candidate | identical pages | normalized identical pages | normalized group match']
    identical = 0
    for i, (reference, candidate) in enumerate(zip(accepted, actual)):
        label = 'Guide' if i==0 else 'Comprehensive Exercises' if i==10 else f'Chapter {i}'
        identical += compare_group(label, reference, candidate, lines, issues)
        if i:
            text = '\n'.join(candidate[1])
            audit_group(str(i) if i<10 else 'C', text, env[i-1], labels, totals, issues)
            tags.update(re.findall(r'\(([1-9]\.\d+)\)', text))
    # The prose cites the textbook's (5.23); that is not an equation in these notes.
    if tags != expected_tags | {'5.23'}:
        issues.append(f'Equation tags: missing {expected_tags-tags}, extra {tags-expected_tags}')
    lines.extend([f'Exact page matches with common MSBM10 mapping: {identical}/{sum(len(p) for _,p in accepted)}',
                  'Numbered headings and boxes: '+', '.join(f'{k}={totals[k]}' for k in (*NUMBERED,'proof','Exercise','Mission Report')),
                  f'Equation numbers in notes: {len(tags & expected_tags)}, plus the textbook reference (5.23).',
                  f'Errors: {len(issues)}', *issues])
    report = '\n'.join(lines)+'\n'
    if not args.self_test:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report, encoding='utf-8')
    print(report.encode('ascii','backslashreplace').decode('ascii'), end='')
    return bool(issues)


if __name__=='__main__':
    raise SystemExit(main())
