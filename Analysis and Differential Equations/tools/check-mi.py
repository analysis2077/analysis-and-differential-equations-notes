"""Validate the MI guide, signed-measure references and Chapter 4 exercises."""
import re
import subprocess
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / 'build/part-v/ADE-Part-V.pdf'
REPORT = ROOT / 'build/review/mi/special.txt'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    doc = PdfReader(PROOF)
    extracted = subprocess.check_output(
        ['pdftotext', '-layout', '-enc', 'UTF-8', PROOF.name, '-'], cwd=PROOF.parent)
    pages = [''] + [' '.join(s.split()) for s in extracted.decode('utf-8').split('\f')]
    check(len(doc.pages) == 304, 'Expected a 304-page MI proof')
    destinations = {key:doc.get_destination_page_number(d)+1
                    for key,d in doc.named_destinations.items()}
    labels = {}
    for line in PROOF.with_suffix('.aux').read_text(encoding='utf-8').splitlines():
        m = re.fullmatch(r'\\newlabel\{([^{}]+)\}\{\{(.*?)\}\{(\d+)\}\{.*\}\{([^{}]+)\}\{\}\}',line)
        if m:
            key, num, pg, anchor = m.groups()
            labels[key] = (num.strip('{}'), int(pg), anchor)
    links = {}
    for n,page in enumerate(doc.pages,1):
        for ann in page.get('/Annots', []):
            item = ann.get_object()
            if item.get('/Subtype') == '/Link':
                target = item.get('/Dest') or item['/A']['/D']
                links.setdefault(str(target), []).append(n)
    report = []
    for key,num,pg,sources in [
            ('ex:signed-measure-from-density','3.3',123,[124]),
            ('eq:variation-increment','3.24',166,[169,170]),
            ('ch:mi:integration','2',51,None)]:
        no,folio,anchor = labels[key]
        check((no,folio,destinations[anchor]) == (num,pg,pg), f'Unexpected destination for {key}')
        found = [n for n in links[anchor] if n > 5]
        check(found == sources if sources else len(found)==2 and all(121 <= n <= 180 for n in found),
              f'{key}: unexpected links from {found}')
        report.append(f'{key} ({num}): {found} -> {pg}')
    check('(3.24)' in pages[166] and all('By (3.24)' in pages[n] for n in (169,170)),
          'Missing original equation tag or reference text')
    check('Example 3.3' in pages[123] and 'example 3.3' in pages[124].lower(), 'Check Example 3.3')
    for n,markers in [(3,['Measure and Integration']), (4,['Scope']),
                      (5,['Reader route','Main references','Output'])]:
        check(all(marker in pages[n] for marker in markers), f'Wrong guide layout: page {n}')
        report.append(f'Guide, page {n}: '+', '.join(markers))
    src = (ROOT / 'chapters/mi/MI-04.tex').read_text(encoding='utf8')
    exercises = re.findall(r'\\begin\{exercise\}\[([^\]]+)\]\s*\\label\{([^}]+)\}', src)
    check(len(exercises)==len(set(k for _,k in exercises))==19, 'Expected 19 exercise labels')
    for title,key in exercises:
        num,n,anchor = labels[key]
        title = title.replace(r'$\sigma$', 'σ')
        heading = f'Exercise {num} {title}'
        check(n == destinations[anchor] and pages[n].count(heading)==1, f'Heading missing: {heading}')
        check(key not in pages[n], f'Label leaked into body: {key}')
        if num == '4.69':
            check(n==203 and 'Idea.' in pages[n].split(heading)[1].split('Exercise 4.70')[0],
                  'Check linked hint for 4.69')
        report.append(f'{n}: {heading} ({key})')
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text('\n'.join(report)+'\n', encoding='utf8')
    print('\n'.join(report[:6]))
    print('Verified 19 exercise titles and labels, including 4.69 and its hint.')


if __name__ == '__main__':
    main()
