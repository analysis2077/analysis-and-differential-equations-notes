"""Compare the Part II proof with the approved ODE AUX and PDF. No TeX jobs."""
import csv
import re
from bisect import bisect_right
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / 'Ordinary Differential Equations/build/full/Ordinary-Differential-Equations'
PROOF = ROOT / 'build/part-ii/ADE-Part-II'
REPORT = ROOT / 'build/review/ode/refs.csv'


def check(condition, message):
    if not condition:
        raise ValueError(message)


class Label(NamedTuple):
    number: str
    folio: str
    title: str
    anchor: str
    line: int


def read_aux(base):
    labels, paired = {}, []
    for n, line in enumerate(base.with_suffix('.aux').read_text(encoding='utf-8').splitlines(), 1):
        if not line.startswith(r'\newlabel{'):
            continue
        m = re.fullmatch(r'\\newlabel\{([^{}]+)\}\{\{(.*?)\}\{([^{}]*)\}\{(.*)\}\{([^{}]*)\}\{\}\}', line)
        check(m, f'{base.name}.aux:{n}: unparsed label')
        key, number, folio, title, anchor = m.groups()
        if key.endswith('@cref'):
            paired.append(key[:-5])
            continue
        check(key not in labels, f'Duplicate label: {key}')
        labels[key] = Label(number, folio, title, anchor, n)
    check(Counter(paired) == Counter(labels.keys()), f'{base.name}: missing or extra @cref labels')
    return labels


def body_links(base, labels, original):
    pdf = PdfReader(base.with_suffix('.pdf'))
    folios = pdf.page_labels
    pages = {k: pdf.get_destination_page_number(v) + 1 for k, v in pdf.named_destinations.items()}
    anchors = {}
    for key, item in labels.items():
        anchor = item.anchor
        check(anchor not in anchors, f'{key}: duplicate AUX anchor {anchor}')
        check(anchor in pages and pages[anchor] > 0 and folios[pages[anchor]-1] == item.folio,
              f'{key}: destination {anchor} missing or not on folio {item.folio}')
        anchors[anchor] = original.get(key, key)
    starts = [pages[item.anchor] for item in labels.values() if item.anchor.startswith('chapter.')]
    check(len(starts) == 7 and starts == sorted(set(starts)), f'Chapter starts: {starts}')
    links = []
    for n in range(starts[0], len(pdf.pages) + 1):
        chapter = bisect_right(starts, n)
        for ref in pdf.pages[n-1].get('/Annots', []):
            link = ref.get_object()
            if link.get('/Subtype') != '/Link':
                continue
            target = link.get('/Dest')
            if target is None:
                check(link['/A']['/S'] == '/GoTo', f'Unexpected action on PDF page {n}')
                target = link['/A']['/D']
            key = anchors.get(str(target))
            check(key is not None, f'PDF page {n}: unlabeled target {target}')
            links.append((chapter, key, n, str(target), pages[str(target)]))
    return links


def main():
    with (ROOT / 'inventory/labels.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['course'] == 'ODE']
    old, new = read_aux(SOURCE), read_aux(PROOF)
    keys = {r['source_key']: r['merged_key'] for r in rows}
    check(len(rows) == len(keys) == len(set(keys.values())) == 920, 'ODE label inventory mismatch')
    check(list(old) == list(keys), 'Source AUX order or labels changed')
    check(list(new) == ['part:ODE', *keys.values()], 'Unexpected Part II label set or order')
    check(new['part:ODE'].number == 'II' and new['part:ODE'].anchor == 'part.2', 'Incorrect Part II label')
    for row in rows:
        key = row['source_key']
        before, after = old[key], new[keys[key]]
        check((before.number.strip('{}'), before.folio, before.anchor, before.line) ==
              (row['number'], row['printed_page'], row['source_anchor'], int(row['aux_line'])),
              f'{key}: baseline differs from inventory')
        check((before.number, before.title) == (after.number, after.title), f'{key}: changed number or title')
        # Local counters gain a part prefix. Starred sections and AMS tags are global serials.
        prefix, suffix = re.split(r'\.(?=\d)', before.anchor, maxsplit=1)
        if prefix in ('section*', 'AMS'):
            check(after.anchor.startswith(prefix+'.'), f'{key}: wrong target type {after.anchor}')
        else:
            check(after.anchor == prefix+'.2.'+suffix, f'{key}: wrong target {after.anchor}')

    original = body_links(SOURCE, old, {})
    merged = body_links(PROOF, new, {v: k for k, v in keys.items()})
    check(len(original) == len(merged) == 556, f'Body link counts: {len(original)} vs {len(merged)}')
    report = []
    for index, (a, b) in enumerate(zip(original, merged), 1):
        # For this isolated proof the four introductory pages leave the original
        # PDF page positions unchanged. The later combined book will have an offset.
        check(a[:3] == b[:3] and a[4] == b[4], f'Body link {index}: expected {a}, found {b}')
        chapter, key, n, anchor, dest = b
        report.append((chapter, key, keys[key], old[key].number, a[2], a[4], n, anchor, dest))

    counts = Counter(row[0:2] for row in report)
    route = [(row[3],row[8]) for row in report if row[6] == 334]
    check(route == [('3',106),('4',178),('5',239)], f'Chapter 7 route targets: {route}')
    for chapter, key, count in [(3, 'eq:nth-order-companion-system', 4),
                                (4, 'eq:nth-order-linear-companion-system', 1),
                                (6, 'thm:compact-self-adjoint-spectral', 1),
                                (7, 'ch:first-order-systems-higher-order-equations', 1)]:
        check(counts[chapter, key] == count, f'Incorrect number of links to {key} in Chapter {chapter}')
        hits = [row for row in report if row[:2] == (chapter, key)]
        print(f'Chapter {chapter}: {keys[key]} ({hits[0][3]}), PDF {[r[6] for r in hits]} -> {hits[0][8]}')
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['chapter', 'source_key', 'merged_key', 'number', 'original_pdf_from',
                         'original_pdf_to', 'proof_pdf_from', 'proof_anchor', 'proof_pdf_to'])
        writer.writerows(report)
    print(f'{len(old)} ODE labels plus part:ODE, all @cref pairs and {len(report)} body links verified.')
    print('Links per chapter:', dict(Counter(r[0] for r in report)))


if __name__ == '__main__':
    main()
