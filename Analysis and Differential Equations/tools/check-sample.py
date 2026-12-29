"""Check the sample, a local Part proof or the entire candidate. No TeX jobs."""
import argparse
import csv
import hashlib
import io
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, Transformation
from pypdf.generic import ContentStream, DecodedStreamObject

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'build/sample/ADE-Sample.pdf'
CHECKS = ROOT / 'build/review/checks'
PARTS = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']
with (ROOT / 'inventory/volumes.csv').open(encoding='utf-8-sig', newline='') as f:
    VOLUMES = {r['part']: r for r in csv.DictReader(f)}
CHAPTERS = [[1, 14], [1], [1], [1, 13], [1], [1], [1, 8]]
opts = argparse.ArgumentParser(description=__doc__)
opts.add_argument('pdf', type=Path, nargs='?')
scope = opts.add_mutually_exclusive_group()
scope.add_argument('--candidate', action='store_true', help='complete seven-part candidate')
for roman, volume in VOLUMES.items():
    scope.add_argument('--part-'+roman.lower(), dest='part', action='store_const',
                       const=roman, help='complete '+volume['course']+' proof')
opts.add_argument('--probe', action='store_true', help='test on a course PDF, with no output files')
args = opts.parse_args()
proof = SAMPLE
if args.candidate:
    proof = ROOT / 'build/candidate/Analysis-and-Differential-Equations.pdf'
    CHECKS = ROOT / 'build/review/candidate'
    CHAPTERS = [list(range(1, int(v['chapters']) + 1)) for v in VOLUMES.values()]
if args.part:
    volume = VOLUMES[args.part]
    course, chapter_count = volume['course'].lower(), int(volume['chapters'])
    CHECKS = ROOT / 'build/review' / course
    CHAPTERS[PARTS.index(args.part)] = list(range(1,chapter_count+1))
    proof = ROOT / f'build/part-{args.part.lower()}/ADE-Part-{args.part}.pdf'
file = (args.pdf or proof).resolve()
pdf = PdfReader(file)
pages = list(pdf.pages)
labels = [''] + pdf.page_labels
refs = {p.indirect_reference.idnum: n for n, p in enumerate(pages, 1)}
problems, notes, summary = [], [], []
destinations, links, outline, page_rows = {}, [], [], []
metadata = pdf.metadata or {}


def object_of(x):
    return x.get_object() if hasattr(x, 'get_object') else x


def verify(condition, message):
    if not condition:
        problems.append(message)


def inventory(name):
    with (ROOT / 'inventory' / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def verify_labels():
    db = {row['merged_key']: row['number'] for row in inventory('labels')}
    aux = proof.with_suffix('.aux').read_text(encoding='utf-8')
    seen, part_labels = set(), set()
    for line in aux.splitlines():
        if not line.startswith(r'\newlabel{') or '@cref}' in line:
            continue
        match = re.fullmatch(r'\\newlabel\{(.+?)\}\{\{(.*?)\}\{([^{}]*)\}\{.*\}\{([^{}]+)\}\{\}\}', line)
        if not match:
            problems.append('Unparsed label '+line[:64])
            continue
        key, number, folio, anchor = match.groups()
        verify(key not in seen and key not in part_labels, 'Duplicate label '+key)
        if key.startswith('part:'):
            part_labels.add(key)
        else:
            # amsmath writes the custom tag in an extra group.
            if anchor.startswith('AMS.') and number.startswith('{') and number.endswith('}'):
                number = number[1:-1]
            verify(db.get(key) == number, 'Number differs from course for '+key)
            seen.add(key)
        verify(anchor in destinations and labels[destinations[anchor]] == folio,
               'PDF page differs from AUX for '+key)
    if args.candidate:
        verify(seen==set(db) and part_labels=={'part:'+v['course'] for v in VOLUMES.values()},
               'Incomplete or unexpected candidate labels')
    else:
        verify(len(seen)==469 and len(part_labels)==7, 'Unexpected sample label count')
    summary.append(f'Course labels: {len(seen)}  Added part labels: {len(part_labels)}')


def verify_art():
    # Match the RGB pixels of the images actually painted on each opening.
    assets = inventory('assets')
    expected = defaultdict(list)
    if not args.part:
        expected[1] = [r['target'] for r in assets if r['role']=='cover']
    openings = inventory('asset-openings')
    for i, part in enumerate(PARTS, 1):
        if args.part and part != args.part:
            continue
        gate = destinations[f'part.{i}']
        expected[gate] = [r['target'] for r in assets
                          if part in r['part'].split('|') and r['role'] in ('part', 'logo')]
        for r in openings:
            if r['part'] != part or r['chapter'] not in list(map(str, CHAPTERS[i-1]))+['C']:
                continue
            if r['chapter']=='C':
                page = next(row['page'] for row in outline if row['title']=='Comprehensive Exercises')
            else:
                page = destinations[f"chapter.{i}.{r['chapter']}"]
            expected[page] = [r[field] for field in ('banner','portrait') if r[field]]
    def pixels(image):
        return image.size, hashlib.sha256(image.convert('RGB').tobytes()).digest()
    total = 0
    for n, paths in expected.items():
        actual, wanted = [], []
        page = pages[n-1]
        data = page.get_contents().get_data()
        for tag, ref in page['/Resources']['/XObject'].items():
            obj = object_of(ref)
            if obj.get('/Subtype') != '/Image' or ref.idnum in checked:
                continue
            times = len(re.findall(re.escape(tag.encode('ascii'))+rb'\s+Do\b', data))
            if obj.get('/Filter') == '/DCTDecode':
                with Image.open(io.BytesIO(obj.get_data())) as im:
                    sig = pixels(im)
            else:
                sig = ((obj['/Width'], obj['/Height']), hashlib.sha256(obj.get_data()).digest())
            actual.extend([sig]*times)
        for path in paths:
            with Image.open(ROOT / path) as im:
                wanted.append(pixels(im))
        verify(Counter(wanted) == Counter(actual), f'Artwork mismatch on PDF page {n}: {paths}')
        total += len(actual)
    # Two gate assets, one banner and one portrait per numbered chapter.
    # FA ch. 11 omits a portrait. HA adds an unnumbered illustrated opening.
    counts = (36,19)
    if args.candidate:
        counts = (1+2*len(PARTS)+sum(1+bool(r['portrait']) for r in openings),
                  1+len(PARTS)+len(openings))
    if args.part:
        extra = int(args.part=='VII')
        counts = (2+2*chapter_count+extra-int(args.part=='VI'), 1+chapter_count+extra)
    verify((total,len(expected)) == counts, 'Unexpected number of opening images')
    summary.append(f'Artwork placements: {total} on {len(expected)} openings')


def write_csv(name, rows):
    if args.probe or not rows:
        return
    with (CHECKS / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def verify_part_contents():
    """Check the flow of the local contents, including wrapped titles."""
    guide = destinations[f'ade.guide.{volume["course"]}.0']
    rows, seen = [], set()
    for n in range(2, guide):
        targets = [r['destination'] for r in links if r['page'] == n]
        verify(bool(targets), f'Empty contents page {n}')
        if not targets:
            continue
        counts = Counter(targets)
        verify(seen.isdisjoint(counts) and min(counts.values()) >= 2,
               f'Split contents entry or missing title or page link on page {n}')
        seen.update(counts)
        boxes = [object_of(ref) for ref in object_of(pages[n-1].get('/Annots', []))]
        bottom = min(float(a['/Rect'][1]) for a in boxes if a.get('/Subtype') == '/Link')
        # 30 mm bottom margin. Allow a chapter and its first section to move together.
        remaining = bottom - 30 * 72 / 25.4
        if n < guide-1:
            verify(not targets[-1].startswith('chapter.'), f'Isolated chapter title on contents page {n}')
            verify(remaining < 48, f'Check early contents break on page {n} ({remaining:.1f} pt unused)')
        rows.append(dict(page=n, entries=len(counts), first=targets[0], last=targets[-1],
                         remaining_pt=round(remaining,1)))
    write_csv('contents.csv', rows)
    summary.append('Contents entries per page: ' + ' + '.join(str(r['entries']) for r in rows))


def rendered_text():
    # Use Poppler's Windows build, which handles UTF-8 and CJK paths.
    info = shutil.which('pdfinfo')
    sibling = Path(info).with_name('pdftotext.exe') if info else None
    pop = sibling if sibling and sibling.is_file() else 'pdftotext'
    result = subprocess.run([str(pop), '-layout', '-enc', 'UTF-8', file.name, '-'],
                            capture_output=True, cwd=file.parent, check=True)
    if result.stderr:
        notes.append(result.stderr.decode('utf8', errors='replace')[:500])
    fields = result.stdout.decode('utf8').replace('\r', '').split('\f')
    if fields and not fields[-1].strip():
        fields.pop()
    if len(fields) != len(pages):
        raise ValueError(f'Poppler returned {len(fields)} pages, expected {len(pages)}')
    return [''] + fields


def raw_names(node):
    node = object_of(node)
    yield from object_of(node.get('/Names', []))[::2]
    for kid in object_of(node.get('/Kids', [])):
        yield from raw_names(kid)


catalog = pdf.trailer['/Root']
if '/Names' in catalog and '/Dests' in catalog['/Names']:
    raw = list(raw_names(catalog['/Names']['/Dests']))
    verify(len(set(raw)) == len(raw), 'Duplicate name in the destination tree')
for name, target in pdf.named_destinations.items():
    index = pdf.get_destination_page_number(target)
    verify(index is not None and 0 <= index < len(pages), f'Unknown destination {name}')
    destinations[name] = index + 1 if index is not None else 0


def goto(item):
    """Direct Dest, GoTo action, named destination, or direct destination array."""
    data = item.get('/Dest')
    if data is None:
        action = object_of(item.get('/A', {}))
        if action.get('/S') != '/GoTo':
            return '', None
        data = action.get('/D')
    data = object_of(data)
    if isinstance(data, dict):
        data = object_of(data.get('/D'))
    if isinstance(data, list) and data:
        return '(array)', refs.get(getattr(data[0], 'idnum', None), 0)
    key = str(data).lstrip('/')
    return key, destinations.get(key, 0)


def walk(item, parent=()):
    while item:
        item = object_of(item)
        title = str(item.get('/Title', ''))
        key, n = goto(item)
        verify(bool(n) and bool(title.strip()), f'Invalid bookmark {title} ({key})')
        verify('??' not in title and '\ufffd' not in title, f'Invalid bookmark text {title}')
        outline.append(dict(depth=len(parent), parent=parent[-1] if parent else '',
                            title=title, destination=key, page=n or 0, printed=labels[n or 0]))
        if item.get('/First'):
            walk(item['/First'], parent + (key,))
        item = item.get('/Next')


if '/Outlines' in catalog:
    walk(catalog['/Outlines'].get('/First'))
verify(bool(outline), 'No bookmarks')
depths = Counter(r['depth'] for r in outline)
bookmarks = {r['destination']: r for r in outline}

# Compare the image's actual RGB and soft mask against the specified ODE original.
with Image.open(ROOT / 'assets/watermark/watermark_1.png') as im:
    rgb, alpha, dimensions = im.convert('RGB').tobytes(), im.convert('RGBA').getchannel('A').tobytes(), im.size
checked = set()


def watermarks(page, n):
    """Audit the actual Do operations and the graphics state, not resource presence alone."""
    res = page['/Resources']
    resources = object_of(res.get('/XObject', {}))
    stream = page.get_contents()
    data = stream.get_data() if stream is not None else b''
    executions = []
    for tag, ref in resources.items():
        obj = object_of(ref)
        if (obj.get('/Width'), obj.get('/Height')) != dimensions:
            continue
        if ref.idnum not in checked:
            verify(obj.get_data() == rgb and '/SMask' in obj and obj['/SMask'].get_data() == alpha,
                   f'Watermark pixel mismatch, page {n}')
            checked.add(ref.idnum)
        executions.extend(re.finditer(re.escape(tag.encode('ascii')) + rb'\s+Do\b', data))
    verify(len(executions) == int(bool(args.part) or n != 1), f'Watermark count {len(executions)} on page {n}')
    if not executions:
        return 0, ''
    # XeLaTeX paints the page background before the text. Only parse up through the image.
    prefix = DecodedStreamObject()
    prefix.set_data(data[:executions[0].end()])
    stack, transform, opacity = [], Transformation(), 1
    for operands, op in ContentStream(prefix, pdf).operations:
        if op == b'q':
            stack.append((transform, opacity))
        elif op == b'Q':
            transform, opacity = stack.pop()
        elif op == b'cm':
            transform = Transformation(tuple(map(float, operands))).transform(transform)
        elif op == b'gs':
            state = res['/ExtGState'][operands[0]]
            opacity = float(state.get('/ca', opacity))
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    cx, cy = transform.apply_on([.5, .5])
    verify(abs(opacity - .09) < .001, f'Watermark opacity {opacity} on page {n}')
    verify(abs(transform.ctm[0] - w * .7) < .25 and abs(cx - w / 2) < .25
           and abs(cy - h / 2 + 22 * 72 / 25.4) < .25, f'Watermark placement on page {n}')
    return len(executions), opacity

text = rendered_text()
marks = defaultdict(list)
for r in outline:
    marks[r['page']].append(r['title'])
for n, p in enumerate(pages, 1):
    for box in (p.mediabox, p.cropbox):
        verify(abs(float(box.width) - 595.28) < 1 and abs(float(box.height) - 841.89) < 1,
               f'Non-A4 page {n}')
    count, opacity = watermarks(p, n)
    for annot in object_of(p.get('/Annots', [])):
        obj = object_of(annot)
        if obj.get('/Subtype') != '/Link':
            continue
        key, to = goto(obj)
        if to is None:
            notes.append(f'Non-GoTo link on page {n}')
            continue
        verify(to > 0, f'Unresolved link from {n} to {key}')
        links.append(dict(page=n, printed=labels[n], destination=key, target=to, target_printed=labels[to]))
    body = text[n].strip()
    verify(bool(body), f'No text on page {n}')
    verify(not re.search(r'\?\?|\x00|undefined reference', body, re.I), f'Suspect text on page {n}')
    if '\ufffd' in body:
        notes.append(f'Replacement character in extracted text on page {n}')
    footer = re.search(r'Archive\s+Page\s+([ivxlcdm]+|\d+)\s*$', body, re.I)
    if footer:
        verify(footer[1] == labels[n], f'Footer on page {n} is {footer[1]}, label {labels[n]}')
    if n != 1 and len(body.split()) < 14 and footer:
        notes.append(f'Sparse text on page {n}: '+ ' '.join(body.split())[:120])
    page_rows.append(dict(page=n, printed=labels[n], footer=footer[1] if footer else '',
                          marks=' | '.join(marks[n]), watermark=count, opacity=opacity, text_length=len(body),
                          start=' '.join(body.split())[:90], end=' '.join(body.split())[-90:]))

summary.extend([f'File: {file.name}', f'SHA-256: {hashlib.sha256(file.read_bytes()).hexdigest()}',
                *[f'{k}: {v}' for k, v in metadata.items()],
                f'Pages checked: {len(pages)}  Visible folios: {sum(bool(r["footer"]) for r in page_rows)}',
                f'Watermark draws: {sum(r["watermark"] for r in page_rows)}  Image objects: {len(checked)}',
                f'Named destinations: {len(destinations)}  Internal GoTo links: {len(links)}',
                f'Bookmarks: {len(outline)}  Levels: {dict(depths)}',
                f'Pages containing ??: {[n for n, s in enumerate(text) if "??" in s]}'])
if not args.probe:
    CHECKS.mkdir(parents=True, exist_ok=True)
    verify('Analysis and Differential Equations' in metadata.get('/Title', ''), 'Wrong title')
    verify(metadata.get('/Author') == 'Analysis2077', 'Wrong author')
    verify(len(checked)==1, 'Expected one shared watermark object')
if not args.probe and args.part:
    verify(labels[1:]==list(map(str, range(1,len(pages)+1))), 'Part folios must start at 1')
    verify_part_contents()
    verify([r['page'] for r in page_rows if not r['footer']]==[1], 'Check unnumbered pages')
    if args.part not in ('II','VII'):
        from check_parts import compare_part
        compare_part(ROOT, volume, proof, file, destinations, links, outline,
                     text, inventory, verify, write_csv, summary, notes)
        if not problems:
            verify_art()
if not args.probe and args.candidate:
    from check_candidate import verify_candidate
    verify_candidate(ROOT, proof, file, pages, labels, destinations, links, outline, page_rows,
                     inventory, verify, write_csv, summary)
    verify_labels()
    verify_art()
if not args.probe and not args.part and not args.candidate:
    part_keys = [f'part.{i}' for i in range(1,8)]
    parts = [destinations.get(k,0) for k in part_keys]
    verify(all(parts) and parts == sorted(set(parts)), f'Part order: {parts}')
    verify([r['destination'] for r in outline if re.fullmatch(r'part\.\d+',r['destination'])] == part_keys,
           'Unexpected part bookmarks')
    chapter_keys = [f'chapter.{i}.{c}' for i, nums in enumerate(CHAPTERS,1) for c in nums]
    verify([r['destination'] for r in outline if re.fullmatch(r'chapter\.\d+\.\d+',r['destination'])] == chapter_keys,
           'Unexpected numbered chapter bookmarks')
    for row in outline:
        key = row['destination']
        if key in part_keys:
            verify(row['depth'] == 0, 'Part bookmark nested under '+row['parent'])
        elif key in chapter_keys:
            verify(row['parent'] == 'part.'+key.split('.')[1], 'Chapter parent mismatch '+key)
        elif re.fullmatch(r'section\.\d+\.\d+\.\d+',key):
            verify(row['parent'] == 'chapter.'+key.split('.',1)[1].rsplit('.',1)[0],
                   'Section parent mismatch '+key)
    if all(parts):
        verify(labels[1:3]==['Cover','i'] and len(set(labels[1:]))==len(pages), 'Check PDF page labels')
        sections = inventory('sections')
        for n in range(parts[0],len(pages)+1):
            verify(labels[n] == str(n-parts[0]+1), f'Page label mismatch on {n}')
        global_pages = sorted({r['page'] for r in links if r['page'] < parts[0] and r['destination'] in part_keys+chapter_keys})
        verify(bool(global_pages), 'No links to parts or chapters from global contents')
        summary.append('Global contents (PDF/printed): '+', '.join(f'{n}/{labels[n]}' for n in global_pages))
        global_targets = {r['destination'] for r in links if r['page'] in global_pages}
        summary.append('Part | gate | local contents | guide | chapters (PDF/printed)')
        for i, (key,gate) in enumerate(zip(part_keys,parts),1):
            end = parts[i] if i < 7 else len(pages)+1
            verify(key in global_targets, f'{key} missing from global contents links')
            keys = [k for k in chapter_keys if k.startswith(f'chapter.{i}.')]
            chapters = [destinations.get(k,0) for k in keys]
            if not all(chapters):
                problems.append('Missing chapter in '+key)
                continue
            contents = sorted({r['page'] for r in links if gate < r['page'] < chapters[0] and r['destination'] in keys})
            guides = [r for r in outline if gate < r['page'] < chapters[0] and r['page'] not in contents]
            verify(bool(contents), 'No local contents links in '+key)
            verify(len(guides)==1 and guides[0]['parent']==key, 'Check guide parent in '+key+': '+str(guides))
            local_targets = {r['destination'] for r in links if r['page'] in contents}
            required = {f"section.{i}.{r['section']}" for r in sections
                        if r['part']==PARTS[i-1] and r['chapter']=='1'}
            verify(required <= global_targets & local_targets & set(bookmarks), 'Check section links in '+key)
            verify(all(t.startswith((f'chapter.{i}.', f'section.{i}.')) or t.startswith('section*.')
                       for t in local_targets), 'Another part in contents of '+key)
            if i == 7:
                last = [r for r in outline if 'Comprehensive Exercises' in r['title']]
                verify(len(last)==1 and last[0]['parent']==key, 'Comprehensive Exercises bookmark')
                if last:
                    keys.append(last[0]['destination'])
                    chapters.append(last[0]['page'])
            for k, n in zip(keys, chapters):
                verify(k in global_targets and k in local_targets, 'Check both contents links to '+k)
                verify(gate < n < end, 'Out of order '+k)
            def locations(numbers):
                return ', '.join(f'{n}/{labels[n]}' for n in numbers)
            summary.append(' | '.join((PARTS[i-1],locations([gate]),locations(contents),
                                       locations([r['page'] for r in guides]),locations(chapters))))
        if not problems:
            verify_labels()
            verify_art()
if not args.probe and args.part=='II':
    chapters = [f'chapter.2.{n}' for n in CHAPTERS[1]]
    sections = [f"section.2.{r['section']}" for r in inventory('sections') if r['course']=='ODE']
    supplements = {}
    for i in CHAPTERS[1]:
        src = (ROOT / f'chapters/ode/ODE-{i:02}.tex').read_text(encoding='utf-8')
        for title, key in re.findall(r'^\\pdfbookmark\[1\]\{([^{}]+)\}\{(ode\.supplement\.[\d.]+)\}', src, re.M):
            supplements[key+'.1'] = (f'chapter.2.{i}', title)
    verify(len(supplements)==9 and len(sections)==30, 'Incomplete ODE inventory')
    verify(destinations.get('part.2')==1 and 'PART II' in ' '.join(text[1].split()), 'Part II gate')
    intro = 'ade.guide.ODE.0'
    verify(len(outline)==48 and set(bookmarks)=={'part.2',intro,*chapters,*sections,*supplements},
           'Check Part II outline against source')
    verify([r['page'] for r in outline]==sorted(r['page'] for r in outline), 'Unexpected bookmark order')
    for key, row in bookmarks.items():
        if key == 'part.2':
            verify(row['depth']==0,'Part parent')
        elif key in chapters or key == intro:
            verify(row['parent']=='part.2', 'Incorrect parent of '+key)
        elif key in sections:
            verify(row['parent']=='chapter.2.'+key.split('.')[2], 'Incorrect parent of '+key)
        elif key in supplements:
            verify((row['parent'],row['title'])==supplements[key], 'Check supplement '+key)
    guide = destinations.get(intro,0)
    starts = [destinations.get(key,0) for key in chapters]
    verify(guide==3 and starts[0]==guide+2, 'Expected local contents and two guide pages')
    toc = [r['destination'] for r in links if r['page'] < starts[0]]
    verify(Counter(toc)==Counter({k:2 for k in chapters+sections}),
           'Expected title and folio links for each of the 37 contents entries')
    verify(all(r['page']==2 for r in links if r['page'] < starts[0]), 'Links outside Part II contents')
    verify(len(links)==630, 'Expected 74 contents links and 556 body links')
    summary.append(f'Part II: 1  Contents: 2  Guide: {guide}-{starts[0]-1}  Chapters: {starts}')
    summary.append('Supplements: '+str([destinations.get(k) for k in supplements]))
    if not problems:
        verify_art()
if not args.probe and args.part=='VII':
    verify(destinations.get('part.7')==1 and 'PART VII' in ' '.join(text[1].split()), 'Part VII gate')
    verify(len(pages)==453 and destinations.get('ade.guide.HA.0')==4, 'Check HA guide and folios')
    verify('on the preceding page' in ' '.join(text[5].split()), 'Check guide page reference')
    ends = [r for r in outline if r['title']=='Comprehensive Exercises']
    verify(len(ends)==1 and ends[0]['parent']=='part.7' and ends[0]['page']==432,
           'Comprehensive Exercises must be one unnumbered heading inside Part VII')
    chapters = [f'chapter.7.{n}' for n in CHAPTERS[6]]
    starts = [destinations.get(k) for k in chapters]
    verify(starts==[6,62,106,148,195,243,288,327,392], 'Changed chapter pagination')
    sections = [r for r in inventory('sections') if r['course']=='HA']
    expected = []
    for i, key in enumerate(chapters,1):
        expected.append(key)
        expected.extend('section.7.'+r['section'] for r in sections if int(r['chapter'])==i)
    if ends:
        expected.append(ends[0]['destination'])
    actual = [r['destination'] for r in links if r['page'] in (2,3)]
    verify(actual==[key for key in expected for _ in range(2)], 'Check contents links and order')
    verify(len(links)==1331 and sum(r['page']==5 for r in links)==9, 'Check HA link counts')
    # Compare the actual TeX inputs with the inventories.
    files = proof.with_suffix('.fls').read_text(encoding='utf-8',errors='replace')
    inputs = {s.removeprefix('./') for s in re.findall(r'^INPUT (.+)$',files,re.M)}
    expected_files = {r['target'] for r in inventory('ha-inputs')}
    expected_files.update(r['target'] for r in inventory('assets') if r['role']=='figure' and r['course']=='HA')
    expected_files.update(['parts/07-ha.tex','frontmatter/guides/HA.tex'])
    verify({s for s in inputs if s.startswith(('parts/','chapters/','figures/','frontmatter/'))}==expected_files,
           'Unexpected or missing HA sources')
    verify(not any(s.startswith('config/sample-') for s in inputs), 'Unexpected sample overrides')
    toc = proof.with_suffix('.aux').read_text(encoding='utf-8')
    verify(toc.count(r'\@writefile{toc}{\contentsline {chapter}{Comprehensive Exercises}')==1 and
           toc.count(r'\@writefile{toc}{\contentsline {chapter}')==10, 'Check global contents records')
    summary.append(f'Part VII: 1  Contents: 2-3  Guide: 4-5  Chapters: {starts}  Exercises: 432')
    summary.append('Guide links: 9. Body links: 1168.')
    if not problems:
        verify_art()
if not args.probe:
    write_csv('pages.csv',page_rows)
    write_csv('bookmarks.csv',outline)
    write_csv('links.csv',links)
    write_csv('destinations.csv',[dict(key=k,page=v,printed=labels[v]) for k,v in destinations.items()])

summary.extend([f'Errors: {len(problems)}', *problems, f'Review notes: {len(notes)}', *notes])
report = '\n'.join(summary)+'\n'
if not args.probe:
    (CHECKS/'summary.txt').write_text(report,encoding='utf8')
print(report.encode('ascii', 'backslashreplace').decode('ascii'),end='')
raise SystemExit(int(bool(problems)))
