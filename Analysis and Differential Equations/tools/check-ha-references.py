"""Audit Part VII AUX labels and actual PDF reference links. Does not invoke TeX."""
import argparse
import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT.parent / 'Harmonic Analysis/build/full/Harmonic-Analysis'
PROOF = ROOT / 'build/part-vii/ADE-Part-VII'
REPORT = ROOT / 'build/review/ha/refs.csv'
EXERCISE_CHAPTERS = (1, 2, 3, 4, 5, 6, 8)
COMPREHENSIVE = ('ch:comprehensive-exercises', 'fa:comprehensive')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(name):
    with (ROOT / 'inventory' / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return [r for r in csv.DictReader(f) if r['course'] == 'HA']


class Label(NamedTuple):
    number: str
    folio: str
    title: str
    anchor: str
    line: int


def read_aux(base):
    labels, pairs = {}, []
    pattern = re.compile(r'\\newlabel\{([^{}]+)\}\{\{(.*?)\}\{([^{}]*)\}\{(.*)\}\{([^{}]*)\}\{\}\}')
    for n, line in enumerate(base.with_suffix('.aux').read_text(encoding='utf-8').splitlines(), 1):
        if not line.startswith(r'\newlabel{'):
            continue
        m = pattern.fullmatch(line)
        check(m, f'{base.name}.aux:{n}: unexpected label format')
        key, number, folio, title, anchor = m.groups()
        if key.endswith('@cref'):
            pairs.append(key[:-5])
            continue
        check(key not in labels, 'Duplicate key '+key)
        labels[key] = Label(number, folio, title, anchor, n)
    check(Counter(pairs) == Counter(labels.keys()), f'{base.name}: mismatched @cref labels')
    return labels


class Link(NamedTuple):
    group: str
    key: str
    number: str
    page: int
    anchor: str
    target: int


def audit(base, labels, proof=False):
    pdf = PdfReader(base.with_suffix('.pdf'))
    folios = pdf.page_labels
    pages = {k: pdf.get_destination_page_number(v)+1 for k, v in pdf.named_destinations.items()}
    first = pages['chapter.7.1' if proof else 'chapter.1']
    guide = pages['ade.guide.HA.0'] if proof else 2
    check(first == (guide+2 if proof else 6), f'{base.name}: guide/body order')
    if proof:
        check(pages['part.7']==1 and labels['part:HA'][:2]==('VII','1') and
              labels['part:HA'].anchor=='part.7', 'Unexpected Part VII anchor')
    anchors = defaultdict(list)
    for key, item in labels.items():
        dest = pages.get(item.anchor, 0)
        check(dest > 0 and item.folio == folios[dest-1], f'{key}: PDF/AUX page mismatch')
        if key != 'part:HA':
            anchors[item.anchor].append(key)
    # Each exercise section and the unnumbered heading have two ways to refer to one place.
    expected = {(f'sec:exercises-{ch:02}', f'fa:set:{ch}') for ch in EXERCISE_CHAPTERS}
    expected.add(COMPREHENSIVE)
    shared = {tuple(keys) for keys in anchors.values() if len(keys)>1}
    check(shared==expected and len(anchors)==618, f'Unexpected shared targets: {shared ^ expected}')
    for a, b in shared:
        check(labels[a][:4]==labels[b][:4], f'Inconsistent aliases {a} and {b}')
    comp = labels[COMPREHENSIVE[0]]
    check(comp.number==comp.title=='Comprehensive Exercises' and
          re.fullmatch(r'section\*\.\d+', comp.anchor), 'Unexpected comprehensive heading')
    exercises = [k for k in labels if k.startswith('fa:ex:')]
    check(len(exercises)==133 and exercises[95:]==[f'fa:ex:C.{i}' for i in range(1,39)],
          'Expected 95 chapter exercises and C.1 through C.38')
    for serial, key in enumerate(exercises, 1):
        item = labels[key]
        check(key == 'fa:ex:'+item.number and item.anchor==f'HAexercise.{serial}', 'Exercise '+key)
        check(pages.get(f'fa.problem.{item.number}.2')==pages[item.anchor],
              f'{key}: exercise bookmark and reference land on different pages')

    # Directory links have separate coverage. Here the nine introduction links and
    # every linked number in the body must still resolve to the same actual label.
    links = []
    for n in (guide, guide+1, *range(first, len(pdf.pages)+1)):
        for ref in pdf.pages[n-1].get('/Annots', []):
            obj = ref.get_object()
            if obj.get('/Subtype')!='/Link':
                continue
            dest = obj.get('/Dest')
            if dest is None:
                check(obj['/A']['/S']=='/GoTo', f'Unexpected action on PDF page {n}')
                dest = obj['/A']['/D']
            target = str(dest)
            check(target in anchors, f'PDF page {n}: unlabelled target {target}')
            key = anchors[target][0]
            links.append(Link('guide' if n<first else 'body', key, labels[key].number,
                              n, target, pages[target]))
    check(Counter(l.group for l in links)=={'guide':9,'body':1168}, 'Incorrect guide/body link counts')
    check(all(l.page==guide+1 for l in links[:9]), 'Expected all references on the second guide page')
    check([l.key for l in links[:9]]==[r['key'] for r in inventory('guide-links')],
          'Guide links differ from the source inventory')
    return first, links, pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-only', action='store_true', help='inspect the approved course without writing files')
    args = parser.parse_args()
    record = next(r for r in inventory('source-files') if r['kind']=='published-pdf')
    check(hashlib.sha256(COURSE.with_suffix('.pdf').read_bytes()).hexdigest()==record['sha256'],
          'The reference PDF differs from the accepted edition')
    rows = inventory('labels')
    old = read_aux(COURSE)
    check(len(rows)==626 and list(old)==[r['source_key'] for r in rows], 'Incorrect source key order')
    for r in rows:
        key, item = r['source_key'], old[r['source_key']]
        check(key==r['merged_key'], f'Unexpected change to HA label {key}')
        check((item.number, item.folio, item.anchor, item.line)==
              (r['number'], r['printed_page'], r['source_anchor'], int(r['aux_line'])),
              f'{key}: source label differs from inventory')
    for r in inventory('guide-links'):
        item = old[r['key']]
        check((item.number, item.folio, item.anchor)==(r['number'], r['printed_page'], r['source_anchor']),
              'Guide inventory mismatch: '+r['key'])
    first, reference, course_pages = audit(COURSE, old)
    print('Source: 626 labels, 618 targets, 8 alias pairs, 133 exercises, 9 guide and 1168 body links.')
    if args.source_only:
        return
    new = read_aux(PROOF)
    check(list(new)==['part:HA', *old], 'Incorrect Part VII key order')
    start, links, pages = audit(PROOF, new, proof=True)
    shift = start-first
    for key, before in old.items():
        after = new[key]
        check((before.number,before.title)==(after.number,after.title), 'Number or title differs: '+key)
        if key not in COMPREHENSIVE:
            # HAexercise has one global serial. Chapter-local counters gain the part namespace.
            wanted = before.anchor if key.startswith('fa:ex:') else re.sub(r'\.(?=\d)', '.7.', before.anchor, count=1)
            check(after.anchor==wanted, f'{key}: expected {wanted}, got {after.anchor}')
        check(pages[after.anchor]==course_pages[before.anchor]+shift, 'Changed relative body page: '+key)
    report = []
    for i, (a,b) in enumerate(zip(reference, links),1):
        check(a[:3]==b[:3] and b.target==a.target+shift and
              (a.group=='guide' or b.page==a.page+shift), f'Link {i}: expected {a}, got {b}')
        report.append((*a, b.page, b.anchor, b.target))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['group','key','number','course_from','course_anchor','course_to',
                         'proof_from','proof_anchor','proof_to'])
        writer.writerows(report)
    print('Part VII: all 626 source labels plus part:HA, all @cref pairs and 1177 links verified.')
    print(f'Guide links on page {links[0].page}: {[l.target for l in links[:9]]}')
    print(f'Comprehensive Exercises: page {pages[new[COMPREHENSIVE[0]].anchor]}, all 38 problems verified.')


if __name__ == '__main__':
    main()
