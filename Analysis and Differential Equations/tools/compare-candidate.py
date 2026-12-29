"""Compare each guide and chapter of the full PDF with its stage 3 proof.

No TeX jobs. The existing bounded Poppler extraction discards running heads
and folios, not digits in equations or references. All ranges are PDF pages.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

from pypdf import PdfReader
from check_parts import check, course_outline, extract, font_maps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'build/candidate/Analysis-and-Differential-Equations.pdf'
REVIEW = ROOT / 'build/review/candidate'


def inventory(name):
    with (ROOT / 'inventory' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def read_pdf(path, parts, chapters, cmap_source=None):
    """Use actual named destinations, not a conjectured global page offset."""
    pdf = PdfReader(path)
    dest = pdf.named_destinations
    pages = extract(path, cmap_source)  # physical pages indexed from 1
    check(len(pages) == len(pdf.pages) + 1, f'{path.name}: incomplete extraction')

    def page(key):
        index = pdf.get_destination_page_number(dest[key])
        check(index is not None and 0 <= index < len(pdf.pages), 'Bad destination ' + key)
        return index + 1

    gates = [page(f'part.{i}') for i, _ in parts] + [len(pages)]
    ranges = {}
    for (i, part), gate, end in zip(parts, gates, gates[1:]):
        code = part['course']
        names = ['guide']
        starts = [page(f'ade.guide.{code}.0')]
        for row in chapters:
            if row['course'] != code:
                continue
            if row['kind'] == 'unnumbered':
                # section*.N is global and differs between proof and book.
                [start] = [n for _, title, n in course_outline(pdf, pdf.outline)
                           if title == 'Comprehensive Exercises']
                names.append('C')
            else:
                start = page(f"chapter.{i}.{row['chapter']}")
                names.append(row['chapter'])
            starts.append(start)
        starts.append(end)
        check(gate < starts[0] and starts == sorted(set(starts)),
              f'{path.name}: invalid {code} guide or chapter positions')
        for name, lo, hi in zip(names, starts, starts[1:]):
            ranges[code, name] = (lo, hi)
    return pages, ranges


def compact(text):
    # Math glyphs can be represented by control codes. Preserve those codes.
    return re.sub(r'[ \t\n]+', '', text)


def difference(left, right):
    if left == right:
        return 'exact', '', ''
    a, b = compact(left), compact(right)
    if a == b:
        return 'whitespace', '', ''
    pos = next((i for i, (x,y) in enumerate(zip(a,b)) if x != y), min(len(a),len(b)))
    kind = 'digits' if re.sub(r'\d+', '#', a) == re.sub(r'\d+', '#', b) else 'text'
    return kind, a[max(0,pos-22):pos+38], b[max(0,pos-22):pos+38]


def compare(part, proof, book, rows, changes):
    local, index = proof
    actual, combined = book
    code = part['course']
    for key, (lo, hi) in index.items():
        start, end = combined[key]
        same = 0
        for j in range(max(hi-lo, end-start)):
            old, new = lo+j, start+j
            if old >= hi or new >= end:
                status, x, y = 'extra page' if old >= hi else 'missing page', '', ''
            else:
                status, x, y = difference(local[old], actual[new])
            if status == 'exact':
                same += 1
            else:
                changes.append(dict(course=code, chapter=key[1],
                                    proof_page=old if old < hi else '',
                                    candidate_page=new if new < end else '',
                                    difference=status, proof_excerpt=x, candidate_excerpt=y))
        continuous = compact(''.join(local[lo:hi])) == compact(''.join(actual[start:end]))
        rows.append(dict(part=part['part'], course=code, chapter=key[1],
                         proof_first=lo, proof_last=hi-1, candidate_first=start, candidate_last=end-1,
                         exact_pages=same, same_text_ignoring_whitespace=continuous))


def write_csv(name, rows, columns):
    with (REVIEW / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', nargs='?', type=Path, default=DEFAULT)
    parser.add_argument('--self-test', action='store_true',
                        help='verify the stage 3 proofs against inventory only, without writing reports')
    args = parser.parse_args()
    parts = list(enumerate(inventory('stage3'), 1))
    chapters = inventory('chapters')
    check(len(parts) == 7 and len(chapters) == 73, 'Unexpected project scope')
    rows, changes, report = [], [], []
    if args.self_test:
        check(difference('C.38', 'C.37')[0] == 'digits', 'Failed to detect changed digits')
        check(difference('a\nb', 'ab')[0] == 'whitespace', 'Failed to detect changed layout')
        check(difference('x+y', 'x-y')[0] == 'text', 'Failed to detect changed expression')
        report.append('Proof inventory self-test only. No candidate examined.')
    else:
        path = args.pdf.resolve()
        # Extract the book unchanged. Check the actual PDF maps before
        # borrowing them for the older proof subsets that have no map.
        maps = font_maps(PdfReader(path), ('CMSY8', 'CMEX8'))
        for name, code in [('CMSY8', b'<30> <2032>'), ('CMEX8', b'<52> <222B>')]:
            check(code in maps.get(name, b''), f'Missing book ToUnicode mapping: {name}')
        book = read_pdf(path, parts, chapters)
        report.append('Proofs only: supply missing CMSY8/CMEX8 maps in memory before extraction.')
        report.extend([path.name, 'SHA-256: ' + hashlib.sha256(path.read_bytes()).hexdigest(),
                       'PDF page numbers. Text block only, excluding running heads and folios.'])
    for i, part in parts:
        code = part['course']
        path = ROOT / part['pdf']
        check(hashlib.sha256(path.read_bytes()).hexdigest() == part['sha256'], f'Changed proof: {path.name}')
        proof = read_pdf(path, [(i, part)], chapters, None if args.self_test else maps)
        pages, ranges = proof
        expected = [int(part['guide_start'])] + [
            int(part['body_start']) + int(r['printed_page']) - 1
            for r in chapters if r['course'] == code]
        check([a for a,b in ranges.values()] == expected and len(pages)-1 == int(part['pages']),
              f'Unexpected {code} proof pagination')
        check(all(p.strip() and 'Archive Page ' not in p for p in pages[expected[0]:]),
              f'Unexpected blank page or folio inside {code} proof text block')
        compare(part, proof, proof if args.self_test else book, rows, changes)
        hits = sum(r['exact_pages'] for r in rows if r['course'] == code)
        report.append(f'{code} guide + body: {hits}/{len(pages)-expected[0]} exact pages')
    total = sum(r['proof_last']-r['proof_first']+1 for r in rows)
    check(len(rows) == 80 and total == 4061, 'Unexpected number of guides, chapters or pages')
    report.append(f"Total: {sum(r['exact_pages'] for r in rows)}/{total} exact pages, "
                  f"{len(changes)} differences")
    for r in changes[:8]:
        report.append(f"{r['course']} {r['chapter']}, proof {r['proof_page']} vs candidate "
                      f"{r['candidate_page']}: {r['difference']} "
                      f"{r['proof_excerpt']!a} -> {r['candidate_excerpt']!a}")
    summary = '\n'.join(report) + '\n'
    if not args.self_test:
        REVIEW.mkdir(parents=True, exist_ok=True)
        write_csv('comparison.csv', rows, list(rows[0]))
        write_csv('comparison-differences.csv', changes, ['course', 'chapter', 'proof_page',
                  'candidate_page', 'difference', 'proof_excerpt', 'candidate_excerpt'])
        (REVIEW / 'comparison.txt').write_text(summary, encoding='utf-8')
    print(summary, end='')
    raise SystemExit(int(bool(changes)))


if __name__ == '__main__':
    main()
