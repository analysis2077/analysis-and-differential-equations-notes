"""Full-book pagination and navigation checks used by check-sample.py --candidate."""
import csv
import re
import subprocess
from collections import Counter, defaultdict
from itertools import groupby


def roman(n):
    result = ''
    for unit, token in ((100,'c'),(90,'xc'),(50,'l'),(40,'xl'),(10,'x'),(9,'ix'),(5,'v'),(4,'iv'),(1,'i')):
        count, n = divmod(n, unit)
        result += token * count
    return result


def printed_folios(file, first, last):
    # Check what is printed in the right column, independently of the PDF links.
    result = subprocess.run(['pdftotext', '-tsv', '-f', str(first), '-l', str(last),
                             '-enc','UTF-8',file.name,'-'], cwd=file.parent, capture_output=True, check=True)
    entries = defaultdict(list)
    for line in result.stdout.decode('utf-8').splitlines():
        if not line.startswith('5\t'):
            continue
        row = line.split('\t')
        x, y = float(row[6]), float(row[7])
        if 77 < y < 777 and 480 < x < 517 and re.fullmatch(r'\d+|i',row[-1]):
            entries[int(row[1])].append((y, row[-1]))
    return {n:[word for _,word in sorted(words)] for n,words in entries.items()}


def verify_candidate(root, proof, file, pages, labels, destinations, links, outline, page_rows,
                     inventory, verify, write_csv, summary):
    volumes = inventory('stage3')
    guides = [destinations['ade.guide.'+r['course']+'.0'] for r in volumes]
    parts = [f'part.{i}' for i in range(1,8)]
    gates = [destinations[k] for k in parts]
    titles = {r['title']:r for r in outline}
    preface = titles['Preface']
    contents = titles['Contents']['page']
    end = titles['Comprehensive Exercises']
    top = [r['destination'] for r in outline if r['depth']==0]
    verify(top==[titles['Cover']['destination'],preface['destination'],titles['Contents']['destination'],*parts],
           'Top-level bookmarks changed')
    verify(contents==12 and preface['page']==2 and titles['Cover']['page']==1, 'Check accepted front matter')
    verify(labels[1:gates[0]]==['Cover']+[roman(i) for i in range(1,gates[0]-1)], 'Front matter folios')
    verify(labels[gates[0]:]==[str(n) for n in range(1,len(pages)-gates[0]+2)], 'Continuous folios')
    verify([r['page'] for r in page_rows if not r['footer']]==[1,*gates], 'Missing or extra running folio')
    verify(len(set(r['destination'] for r in outline))==len(outline), 'Duplicate bookmarks')
    verify(end['parent']=='part.7' and sum(r['title']=='Comprehensive Exercises' for r in outline)==1,
           'Exercise set must occur once under Part VII')
    links_by_page = defaultdict(list)
    for row in links:
        links_by_page[row['page']].append(row)
        verify(row['target']==destinations.get(row['destination']), 'Unresolved target '+row['destination'])
    sheets, locations = [], []

    def check_toc(scope, first, last, expected):
        all_entries = []
        numbers = printed_folios(file, first, last)
        for n in range(first, last+1):
            keys = [r['destination'] for r in links_by_page[n]]
            ordered = [k for k,_ in groupby(keys)]
            if not ordered:
                verify(False, f'No entries on {scope} contents page {n}')
                continue
            verify(all(v>=2 for v in Counter(keys).values()), f'Missing row or folio link on {n}')
            shown = numbers.get(n,[])
            expected_numbers = [labels[destinations[k]] for k in ordered]
            verify(shown==expected_numbers, f'Printed folios on page {n}: {shown} vs {expected_numbers}')
            all_entries.extend(ordered)
            annots = [a.get_object() for a in pages[n-1].get('/Annots',[])]
            boxes = [tuple(map(float,a['/Rect'])) for a in annots if a['/Subtype']=='/Link']
            verify(len(boxes)==len(keys),f'Unexpected links on contents page {n}')
            for key, (l,b,r,t) in zip(keys,boxes):
                x, y = (l+r)/2, (b+t)/2
                verify(not any(other!=key and x0<x<x1 and y0<y<y1
                               for other,(x0,y0,x1,y1) in zip(keys,boxes)),
                       f'Ambiguous link centre at {key} on page {n}')
            bottom = min(b for l,b,r,t in boxes) - 30*72/25.4
            if n<last:
                verify(not ordered[-1].startswith(('chapter.', 'part.')), f'Orphan heading on {n}')
                verify(bottom < (67 if scope=='global' else 48), f'Check early page break on {n}: {bottom:.1f} pt')
            sheets.append(dict(scope=scope,pdf=n,printed=labels[n],entries=len(ordered),links=len(keys),
                               first=ordered[0],last=ordered[-1],remaining_pt=round(bottom,1)))
        verify(all_entries==expected, f'Order or coverage of {scope} contents: {len(all_entries)} vs {len(expected)}')
        return len(all_entries)

    expected_global = [preface['destination']]
    srows = inventory('sections')
    chapter_starts = []
    total_local = 0
    summary.append(f'Global contents: PDF {contents}-{gates[0]-1}, printed {labels[contents]}-{labels[gates[0]-1]}')
    summary.append('Part | gate PDF | local contents PDF | guide PDF | body PDF | gate and last printed folios')
    # Locate each Part by its actual gate, guide and first chapter anchors.
    for i,v in enumerate(volumes,1):
        code, part = v['course'], v['part']
        gate, guide = gates[i-1],guides[i-1]
        last = gates[i]-1 if i<7 else len(pages)
        start = destinations[f'chapter.{i}.1']
        verify(last-start+1==int(v['body_pages']),f'{code} body page count')
        verify(start-guide==int(v['body_start'])-int(v['guide_start']),f'{code} guide page count')
        expected = []
        for c in range(1, int(v['chapters'])+1):
            key = f'chapter.{i}.{c}'
            expected.append(key)
            chapter_starts.append(key)
            expected.extend(f'section.{i}.'+s['section'] for s in srows
                            if s['course']==code and int(s['chapter'])==c)
        if i==7:
            expected.append(end['destination'])
            verify(last-end['page']==21, 'Expected 22 pages of comprehensive exercises')
        expected_global.extend([f'part.{i}',*expected])
        total_local += check_toc(part,gate+1,guide-1,expected)
        with (root/'build/review'/code.lower()/'bookmarks.csv').open(encoding='utf-8-sig',newline='') as f:
            scoped = list(csv.DictReader(f))
        actual = [r for r in outline if gate <= r['page'] <= last]
        verify(len(scoped)==len(actual), f'{code} bookmark count')
        for a,b in zip(scoped,actual):
            verify((a['title'],int(a['depth']))==(b['title'],b['depth']), f'{code} bookmark: '+a['title'])
            verify((a['page']=='1' and gate==b['page']) or
                   (int(a['page'])-int(v['guide_start'])==b['page']-guide),
                   f'{code} bookmark page: '+a['title'])
        rows = [r for r in links if guide <= r['page'] <= last]
        verify(all(start<=r['target']<=last for r in rows), f'{code}: unexpected cross-Part reference')
        locations.append(dict(part=part,course=code,gate=gate,contents_start=gate+1,contents_end=guide-1,
                              guide=guide,body=start,last=last,printed_gate=labels[gate],printed_body=labels[start],
                              printed_last=labels[last],entries=len(expected),guide_body_links=len(rows)))
        summary.append(f'{part} | {gate} | {gate+1}-{guide-1} | {guide}-{start-1} | {start}-{last} | {labels[gate]}-{labels[last]}')
    verify([r['destination'] for r in outline if re.fullmatch(r'chapter\.\d+\.\d+',r['destination'])]==chapter_starts,
           'Chapter order changed')
    for r in outline:
        k = r['destination']
        if k in chapter_starts:
            verify(r['parent']=='part.'+k.split('.')[1], 'Wrong chapter parent '+k)
        elif re.fullmatch(r'section\.\d+\.\d+\.\d+',k):
            verify(r['parent']=='chapter.'+k.split('.',1)[1].rsplit('.',1)[0], 'Wrong section parent '+k)
    nglobal = check_toc('global',contents,gates[0]-1,expected_global)
    write_csv('contents.csv', sorted(sheets,key=lambda r:r['pdf']))
    write_csv('locations.csv',locations)
    summary.append(f'Printed contents: {nglobal} global and {total_local} local entries')
    summary.append(f'Comprehensive exercises: PDF {end["page"]}-{len(pages)}, printed {end["printed"]}-{labels[-1]}')
    files = proof.with_suffix('.fls').read_text(encoding='utf-8',errors='replace')
    recorded = {s.removeprefix('./') for s in re.findall(r'^INPUT (.+)$',files,re.M)}
    required = {'frontmatter/preface.tex'}
    for i,v in enumerate(volumes,1):
        code = v['course']
        required.update([f'parts/{i:02}-{code.lower()}.tex',f'frontmatter/guides/{code}.tex'])
        required.update(r['target'] for r in inventory(code.lower()+'-inputs'))
    required.update(r['target'] for r in inventory('assets') if r['role']=='figure')
    loaded = {s for s in recorded if s.startswith(('parts/','frontmatter/','chapters/','figures/'))}
    verify(loaded==required, f'Unexpected or missing inputs: {sorted(loaded^required)}')
    verify(not any(s.startswith('config/sample-') for s in recorded), 'Sample overrides in candidate')
    log = proof.with_suffix('.log').read_text(encoding='utf8',errors='replace')
    issues = [line for line in log.splitlines() if re.search(
        r'Warning:|^(?:! |Overfull |Underfull |Missing character:)|duplicate destination',line)
        and not line.startswith('Package aliascnt Warning: The package is obsolete.')]
    verify(not issues,'Review final TeX log: '+str(issues[:20]))
    summary.append(f'Checked {len(required)} Part, front matter, chapter and figure input paths')
