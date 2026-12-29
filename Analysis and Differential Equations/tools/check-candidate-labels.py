"""Check the combined AUX against the accepted Part proofs. Does not run TeX."""
import csv
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
BOOK = BUILD / 'candidate' / 'Analysis-and-Differential-Equations.aux'
REPORT = BUILD / 'review' / 'candidate'
LABEL = re.compile(r'\\newlabel\{([^{}]+)\}\{\{(.*?)\}\{([^{}]*)\}\{(.*)\}\{([^{}]*)\}\{\}\}')
FIRST = re.compile(r'\\@writefile\{toc\}\{\\contentsline \{chapter\}.*\}\{(\d+)\}\{chapter\.(\d+)\.1\}')
SEQUENTIAL = re.compile(r'(AMS|Item|section\*)\.\d+')
ALIASES = {(f'sec:exercises-{n:02}', f'fa:set:{n}') for n in (1, 2, 3, 4, 5, 6, 8)}
ALIASES.add(('ch:comprehensive-exercises', 'fa:comprehensive'))


class Entry(NamedTuple):
    number: str
    page: int
    title: str
    anchor: str
    cleveref: str


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def inventory(name):
    with (ROOT / 'inventory' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def read_aux(path):
    data = path.read_bytes()
    lines = data.decode('utf-8').splitlines()
    require(lines and lines[-1].startswith(r'\gdef \@abspage@last{'), f'{path.name}: incomplete AUX')
    first, raw, entries = {}, {}, {}
    for line_no, line in enumerate(lines, 1):
        m = FIRST.match(line)
        if m:
            page, part = map(int, m.groups())
            require(part not in first, f'Duplicate Chapter 1 for Part {part}')
            first[part] = page
        if line.startswith(r'\newlabel{'):
            m = LABEL.fullmatch(line)
            require(m, f'{path.name}:{line_no}: unexpected label syntax')
            key, *fields = m.groups()
            require(key not in raw, f'{path.name}:{line_no}: duplicate {key}')
            raw[key] = fields
    keys = [k for k in raw if not k.endswith('@cref')]
    require(list(raw) == [v for k in keys for v in (k, k+'@cref')], f'Unpaired @cref in {path.name}')
    for k in keys:
        num, page, title, anchor = raw[k]
        cn, cp, ct, ca = raw[k+'@cref']
        # The inner counter can reflect a page before TeX placed a float.
        # The final printed page in the @cref tuple must match the label.
        require(re.fullmatch(r'\[1\]\[\d+\]\[\]' + page, cp), f'{path.name}: @cref page for {k}')
        require(anchor and cn.endswith(num) and not ct and not ca, f'{path.name}: @cref fields for {k}')
        entries[k] = Entry(num, int(page), title, anchor, cn)
    return entries, first, hashlib.sha256(data).hexdigest()


def main():
    parts = inventory('stage3')
    labels = inventory('labels')
    require(len(parts) == 7 and len(labels) == 7001, 'Unexpected inventory size')
    book, first, sha = read_aux(BOOK)
    require(list(first) == list(range(1, 8)), 'Unexpected Part sequence in AUX')
    report = [f'AUX SHA-256: {sha}']
    order, rows = [], []
    targets = defaultdict(list)
    for i, part in enumerate(parts, 1):
        roman, code = part['part'], part['course']
        offsets = {}
        entries = {r['merged_key']: r for r in labels if r['part'] == roman}
        proof, starts, _ = read_aux(BUILD / ('part-'+roman.lower()) / ('ADE-Part-'+roman+'.aux'))
        part_key = 'part:' + code
        require(len(entries) == int(part['labels']) and list(proof) == [part_key, *entries],
                f'{code}: proof differs from the inventory')
        require(starts[i] == int(part['body_start']), f'{code}: proof body start')
        order.extend(proof)
        gate = book[part_key].page
        require(book[part_key].number == roman and book[part_key].anchor == f'part.{i}', part_key)
        require(gate < first[i] and (i != 1 or gate == 1), f'Invalid gate for Part {roman}')
        if i < len(parts):
            limit = book['part:' + parts[i]['course']].page
        else:
            limit = None
        start_row = len(rows)
        for key, old in proof.items():
            new = book[key]
            require((new.number, new.title, new.cleveref) == (old.number, old.title, old.cleveref),
                    f'{code}: changed number, title or @cref counter for {key}')
            if key != part_key:
                r = entries[key]
                # The AMS tag is wrapped in an extra brace group in the AUX.
                number = '{'+r['number']+'}' if old.anchor.startswith('AMS.') else r['number']
                require(number == old.number and int(r['printed_page']) == old.page - starts[i] + 1,
                        f'{code}: inventory number or page for {key}')
                require(first[i] <= new.page and (limit is None or new.page < limit),
                        f'{key} outside Part {roman}: {new.page}')
            old_seq = SEQUENTIAL.fullmatch(old.anchor)
            if old_seq:
                new_seq = SEQUENTIAL.fullmatch(new.anchor)
                require(new_seq and new_seq[1] == old_seq[1], f'{key}: changed anchor type')
                # Only the starting value of a document-wide counter can change.
                diff = int(new.anchor.split('.')[1]) - int(old.anchor.split('.')[1])
                require(offsets.setdefault(old_seq[1], diff) == diff, f'{key}: anchor sequence changed')
            else:
                require(new.anchor == old.anchor, f'{key}: {old.anchor} became {new.anchor}')
            targets[new.anchor].append(key)
            delta = 0 if key == part_key else (new.page - first[i]) - (old.page - starts[i])
            rows.append(dict(part=roman, course=code, key=key, number=new.number,
                             proof_page=old.page, page=new.page, body_shift=delta,
                             proof_anchor=old.anchor, anchor=new.anchor))
        changed = sum(r['body_shift'] != 0 for r in rows[start_row:])
        report.append(f'Part {roman} {code}: gate {gate}, body {first[i]}, '
                      f'{len(entries)} labels, {changed} changed relative body pages')
    # Figures and tables are written at shipout and can move past a text label.
    require(set(order) == set(book), 'Candidate label coverage differs from the seven Parts')
    def text_order(keys):
        return [k for k in keys if not book[k].anchor.startswith(('figure.', 'table.'))]
    require(text_order(order) == text_order(book), 'Order of non-floating labels changed')
    shared = {tuple(v) for v in targets.values() if len(v) > 1}
    require(shared == ALIASES, f'Unexpected shared or missing destinations: {shared ^ ALIASES}')
    require(len(book) == 7008 and len(targets) == 7000, 'Unexpected label or anchor count')
    count = sum(r['body_shift'] != 0 for r in rows)
    report += [f'{len(labels)} content labels + {len(parts)} Part labels, {len(book)} @cref partners.',
               f'{len(targets)} distinct label anchors, {len(shared)} approved HA alias pairs.',
               f'Changed relative body pages: {count}']
    REPORT.mkdir(parents=True, exist_ok=True)
    with (REPORT/'labels.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = '\n'.join(report) + '\n'
    (REPORT/'labels.txt').write_text(summary, encoding='utf-8')
    print(summary, end='')
    require(not count, 'Check changed pages in labels.csv against the current TeX pass')


if __name__ == '__main__':
    main()
