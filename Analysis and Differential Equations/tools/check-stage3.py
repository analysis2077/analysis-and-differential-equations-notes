"""Check seven independent builds and their published proofs. Never runs TeX."""
import argparse
import csv
import hashlib
import io
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INV = ROOT / 'inventory'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_part(i, volume, labels, combined):
    part, code = volume['part'], volume['course']
    course = code.lower()
    base = ROOT / 'build' / ('part-' + part.lower()) / ('ADE-Part-' + part)
    review = ROOT / 'build' / 'review' / course
    pdf = Path('output/pdf') / (base.name + '.pdf')
    summary = (review / 'summary.txt').read_text(encoding='utf-8').splitlines()
    sha = digest(ROOT / pdf)
    require(sha == digest(base.with_suffix('.pdf')) and 'SHA-256: ' + sha in summary, pdf)
    require('Errors: 0' in summary and 'Review notes: 0' in summary, review)
    log = base.with_suffix('.log').read_text(encoding='utf-8', errors='replace')
    for line in log.splitlines():
        if re.search(r'Warning:|^(?:! |Overfull |Underfull |Missing character:)|duplicate destination', line):
            require(line.startswith('Package aliascnt Warning: The package is obsolete.'), f'{code} {line}')

    staged = rows(INV / (course + '-inputs.csv'))
    driver = (ROOT / 'parts' / f'{i:02}-{course}.tex').read_text(encoding='utf-8')
    ordered = re.findall(r'^\\input\{(chapters/[^{}]+)\}', driver, re.M)
    require([x + '.tex' for x in ordered] == [x['target'] for x in staged], code + ' input order')
    original = [x for x in rows(INV / 'inputs.csv') if x['course'] == code]
    require(len(original) == len(staged) == int(volume['inputs']), code + ' input count')
    for source, target in zip(original, staged):
        # The unnumbered exercise set uses C only as a file and exercise prefix.
        if source['role'] == 'unnumbered':
            require(code == 'HA' and not source['chapter'], source)
            source = dict(source, chapter='C')
        require(all(source[k] == target[k] for k in ('part','course','input_id','chapter','sections','source')), target)
        require(digest(ROOT.parents[1] / source['source']) == source['sha256'] == target['source_sha256'], source)
        require(digest(ROOT / target['target']) == target['target_sha256'], target)

    expected = [r['merged_key'] for r in labels if r['course'] == code] + ['part:' + code]
    aux = base.with_suffix('.aux').read_text(encoding='utf-8')
    keys = re.findall(r'^\\newlabel\{([^{}]+)\}', aux, re.M)
    require(Counter(keys) == Counter(expected + [key + '@cref' for key in expected]), code + ' AUX keys')
    combined.update(keys)

    pages = rows(review / 'pages.csv')
    bookmarks = rows(review / 'bookmarks.csv')
    links = rows(review / 'links.csv')
    destinations = {r['key']: r['page'] for r in rows(review / 'destinations.csv')}
    require(all(p['page'] == p['printed'] == str(j) and p['watermark'] == '1'
                for j,p in enumerate(pages, 1)), code + ' folios or watermark')
    require(all(destinations.get(r['destination']) == r['target'] for r in links), code + ' links')
    require(all(destinations.get(r['destination']) == r['page'] for r in bookmarks), code + ' bookmarks')
    metrics = {'Pages checked': len(pages), 'Bookmarks': len(bookmarks), 'Internal GoTo links': len(links),
               'Named destinations': len(destinations)}
    for name, value in metrics.items():
        require(any(f'{name}: {value} ' in line + ' ' for line in summary), f'{code} {name}')
    guide = int(destinations[f'ade.guide.{code}.0'])
    start = int(destinations[f'chapter.{i}.1'])
    contents = rows(review / 'contents.csv')
    require([int(r['page']) for r in contents] == list(range(2, guide)), code + ' contents pages')
    require(sum(int(r['entries']) for r in contents) ==
            int(volume['chapters']) + int(volume['sections']) + (code == 'HA'), code + ' contents entries')
    # The standalone volume's front matter can have a different number of pages.
    require(len(pages) - start + 1 == int(volume['body_pages']), code + ' body pages')
    if code in ('HA', 'ODE'):
        require('Errors: 0' in (review / 'compare.txt').read_text(encoding='utf-8').splitlines(), code)
    else:
        matches = rows(review / 'compare.csv')
        require(sum(int(r['exact_pages']) for r in matches) == len(pages) - guide + 1, code + ' page text')
        require('Labels with a changed relative page: 0' in summary, code + ' relative page')
    for name in ['Chapters','Reading']:
        preview = ROOT / 'output/previews' / f'{base.name}-{name}.png'
        require(preview.stat().st_size > 0, preview)
    return dict(part=part, course=code, inputs=len(staged), chapters=int(volume['chapters']),
                sections=int(volume['sections']), guide_start=guide, body_start=start,
                body_pages=int(volume['body_pages']), pages=len(pages), labels=len(expected)-1,
                bookmarks=len(bookmarks), links=len(links), destinations=len(destinations),
                pdf=pdf.as_posix(), sha256=sha)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh only inventory/stage3.csv')
    args = parser.parse_args()
    volumes, labels = rows(INV / 'volumes.csv'), rows(INV / 'labels.csv')
    require([v['part'] for v in volumes] == 'I II III IV V VI VII'.split(), 'Unexpected Part order')
    combined = Counter()
    report = [check_part(i,v,labels,combined) for i,v in enumerate(volumes, 1)]
    require(len(combined) == 2 * (len(labels) + len(volumes)) and max(combined.values()) == 1,
            'Repeated label or cleveref key across Parts')
    totals = {k:sum(r[k] for r in report) for k in ('inputs','chapters','sections','body_pages','pages',
                                                   'labels','bookmarks','links','destinations')}
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(report[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(report)
    dest = INV / 'stage3.csv'
    if args.write:
        dest.write_bytes(stream.getvalue().encode('utf-8'))
    require(dest.read_text(encoding='utf-8') == stream.getvalue(), 'Stale ' + str(dest))
    print('Verified 7 independent proofs:', totals)
    print('All content and Part keys, including paired @cref keys, are unique. No TeX invoked.')


if __name__ == '__main__':
    main()
