"""Compare local Part VII navigation with the approved HA course PDF and its TeX sources."""
import argparse
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
PROOF = ROOT / 'build/part-vii/ADE-Part-VII.pdf'
REPORT = ROOT / 'build/review/ha/navigation.csv'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(name):
    with (ROOT / 'inventory' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return [x for x in csv.DictReader(f) if x['course'] == 'HA']


def events(path):
    # The helper increments the same study counter for headings and figure captions.
    for line in path.read_text(encoding='utf-8').splitlines():
        item = re.match(r'^\\(HAIdea|HARemark|HAvisualcaption|input|begin\{HAexercise\}|HAExerciseGroup)\{(.+)', line)
        if item:
            kind, tail = item.groups()
            if kind == 'input':
                figure = tail.split('}')[0]
                check(figure.startswith('figures/'), 'Unexpected input: ' + figure)
                yield from events(WORKSPACE / 'Book/Harmonic Analysis' / (figure+'.tex'))
            else:
                yield kind, tail.removesuffix('}')


def source_order():
    chapters = inventory('chapters')
    check(len(chapters)==10 and chapters[-1]['kind']=='unnumbered', 'Unexpected chapter inventory')
    expected, study = [], {}
    for row in chapters:
        chap = row['chapter'] or 'C'
        key = 'chapter.'+chap if chap != 'C' else row['toc_target']
        expected.append((key, ''))
        for sec in inventory('sections'):
            if sec['chapter']==chap:
                expected.append((sec['toc_target'], key))
        exercise_parent = expected[-1][0]
        count = 0
        for kind, title in events(WORKSPACE / row['source']):
            if kind == 'HAExerciseGroup':
                exercise_parent = 'fa.group.' + title.split('}')[0] + '.1'
                expected.append((exercise_parent, key))
            elif kind == 'begin{HAexercise}':
                count += 1
                check(title.split('}')[0]==f'{chap}.{count}', 'Unexpected exercise in '+row['source'])
                expected.append((f'fa.problem.{chap}.{count}.2', exercise_parent))
            else:
                study[f'study.{len(study)+1}'] = (int(chap), kind, title)
        check(count==int(row['ha_exercise_pairs']), 'Unexpected exercise count in '+chap)
    check(Counter(x[1] for x in study.values()) == {'HAIdea':61,'HARemark':203,'HAvisualcaption':50},
          'Unexpected study target counts')
    check([k for k,_ in expected if k.startswith('fa.group.')] ==
          [f'fa.group.C.{i}.1' for i in (1,10,20,31)], 'Wrong comprehensive exercise groups')
    check(len(expected)==214, 'Expected 10 chapter entries, 67 sections, 4 groups, 133 exercises')
    return expected, study


def read_pdf(path):
    pdf = PdfReader(path)
    positions = {}
    for k, target in pdf.named_destinations.items():
        page = pdf.get_destination_page_number(target)
        check(page is not None and page>=0, f'Missing page for {k}')
        positions[k] = (page+1, float(target.left or 0), float(target.top or 0))

    def walk(ref, parent=''):
        while ref:
            obj = ref.get_object()
            key = str(obj['/Dest'] if '/Dest' in obj else obj['/A']['/D'])
            check(key in positions, 'Missing bookmark target '+key)
            yield key, parent, str(obj['/Title'])
            if '/First' in obj:
                yield from walk(obj['/First'], key)
            ref = obj.get('/Next')

    outline = list(walk(pdf.trailer['/Root']['/Outlines']['/First']))
    check(len({key for key,_,_ in outline})==len(outline), 'Duplicate bookmark targets')
    return outline, positions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path, nargs='?', default=PROOF)
    parser.add_argument('--self-test', action='store_true', help='Check the accepted course alone')
    args = parser.parse_args()
    record, = [r for r in inventory('source-files') if r['kind']=='published-pdf']
    path = WORKSPACE / record['source']
    check(hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256'], 'Source PDF changed')
    source, study = source_order()
    old, positions = read_pdf(path)
    check([r[0] for r in old[:3]]==['course.cover.0','section*.1','course.contents.0'], 'Original front matter')
    old = old[3:]
    check([r[:2] for r in old]==source, 'Original outline differs from the chapter and exercise sources')
    starts = [positions[key][0] for key,parent in source if not parent]
    for key,(chapter,kind,title) in study.items():
        page, left, top = positions[key]
        check(starts[chapter-1] <= page < starts[chapter] and top>0, 'Wrong chapter for '+key)
        check((left>85)==(kind=='HAvisualcaption'), 'Caption position mismatch at '+key)
    check(sorted(study, key=lambda k: (positions[k][0],-positions[k][2]))==list(study), 'Study order')
    exercises = [k for k,_,_ in old if k.startswith('fa.problem.')]
    for i,key in enumerate(exercises,1):
        check(positions[key][0]==positions[f'HAexercise.{i}'][0], 'Exercise anchor mismatch: '+key)
    print('Course validated against source: 214 body bookmarks, 133 exercises, 314 study anchors.')
    if args.self_test:
        return

    new, proof = read_pdf(args.pdf)
    check(new[:2]==[('part.7','','VII Harmonic Analysis'),
                    ('ade.guide.HA.0','part.7','Introduction to Harmonic Analysis')], 'Part/guide hierarchy')
    check(proof['part.7'][0]==1 and proof['ade.guide.HA.0'][0]==proof['chapter.7.1'][0]-2,
          'Incorrect Part VII gate or guide position')
    check(len(new)==216, f'Expected 216 bookmarks, found {len(new)}')
    comprehensive, = [k for k,p,t in new if t=='Comprehensive Exercises']
    check(re.fullmatch(r'section\*\.\d+',comprehensive), 'Comprehensive Exercises should be unnumbered')

    def mapped(key):
        if key=='section*.2':
            return comprehensive
        return re.sub(r'^(chapter|section|subsection)\.', r'\1.7.', key)

    for (key,parent,title), actual in zip(old,new[2:]):
        expected = mapped(key), mapped(parent) if parent else 'part.7', title
        check(expected==actual, f'Bookmark {key}: expected {expected}, got {actual}')
    offset = proof['chapter.7.1'][0] - starts[0]
    rows = []
    def compare(key, title):
        target = mapped(key)
        before, after = positions[key], proof[target]
        check(before[0]+offset==after[0] and max(abs(x-y) for x,y in zip(before[1:],after[1:]))<=.05,
              f'{target}: course {before}, proof {after}, expected page offset {offset}')
        rows.append((key,target,title,*before,*after))
    for key,_,title in old:
        compare(key,title)
    for prefix, count in [('study.',314),('HAexercise.',133),('subsection.',109),('Item.',9),('fa.',137)]:
        keys = [k for k in positions if k.startswith(prefix)]
        check(len(keys)==count and {mapped(k) for k in keys}=={k for k in proof if k.startswith(prefix)},
              'Incorrect anchor set for '+prefix)
        if prefix!='fa.':  # Group and problem targets already compared as bookmarks.
            for key in keys:
                compare(key, ' '.join(study[key][1:]) if key in study else '')
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    with REPORT.open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f)
        w.writerow(['source','proof','title','source_page','source_x','source_y','proof_page','proof_x','proof_y'])
        w.writerows(rows)
    print(f'Part VII: {len(new)} bookmarks. {len(rows)} body destinations matched by name, page and position.')
    print('Comprehensive Exercises:',proof[comprehensive][0], 'groups:',[proof[k][0] for k,_,_ in new if k.startswith('fa.group.')])


if __name__=='__main__':
    main()
