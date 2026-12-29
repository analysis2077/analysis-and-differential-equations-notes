"""Checks shared by Parts I, III, IV, V and VI. No TeX jobs."""
import hashlib
import io
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import NamedTuple
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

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



def course_outline(doc, items, depth=0):
    for row in items:
        if isinstance(row, list):
            yield from course_outline(doc, row, depth+1)
        else:
            yield (depth, row.title, doc.get_destination_page_number(row)+1)


ROOT = Path(__file__).resolve().parents[1]

def font_maps(pdf, names):
    maps = {}
    for page in pdf.pages:
        for ref in page['/Resources'].get('/Font', {}).values():
            font = ref.get_object()
            name = str(font.get('/BaseFont')).split('+')[-1]
            if (name in names and name not in maps
                    and font.get('/Subtype') == '/Type1' and '/ToUnicode' in font):
                maps[name] = font['/ToUnicode'].get_data()
                if len(maps) == len(names):
                    return maps
    return maps


def with_book_cmap(source, proof):
    # Compare identical Type 1 math fonts using the proof's character maps.
    # Original files are never written. Never replace an existing mapping.
    raw = proof if isinstance(proof, dict) else font_maps(PdfReader(proof), ('CMMI10', 'MSBM10'))
    maps = {}
    for name, content in raw.items():
        cmap = DecodedStreamObject()
        cmap.set_data(content)
        maps[name] = cmap
    doc = PdfWriter(clone_from=source)
    for page in doc.pages:
        for ref in page['/Resources'].get('/Font', {}).values():
            font = ref.get_object()
            name = str(font.get('/BaseFont')).split('+')[-1]
            if name in maps and font.get('/Subtype')=='/Type1' and '/ToUnicode' not in font:
                font[NameObject('/ToUnicode')] = maps[name]
    data = io.BytesIO()
    doc.write(data)
    return data.getvalue()


def extract(path, mapped=False):
    # Restrict extraction to the text block, leaving heads and folios untouched.
    exe = Path(shutil.which('pdfinfo')).with_name('pdftotext.exe')
    proc = subprocess.run([str(exe) if exe.exists() else 'pdftotext', '-raw','-enc','UTF-8',
                           '-x','0','-y','70','-W','596','-H','703',
                           '-' if mapped else path.name,'-'],cwd=path.parent,
                          input=with_book_cmap(path,mapped) if mapped else None,capture_output=True,check=True)
    return [''] + proc.stdout.decode('utf8').replace('\r','').rstrip('\f').split('\f')


def compare_part(root, vol, proof, file, destinations, links, outline, text, inventory, verify, write_csv, summary, notes):
    code, roman = vol['course'], vol['part']
    part = [r['part'] for r in inventory('volumes')].index(roman)+1
    course = lambda name: [r for r in inventory(name) if r['course']==code]
    orig = next(r for r in course('source-files') if r['kind']=='published-pdf')
    source = root.parents[1]/orig['source']
    verify(hashlib.sha256(source.read_bytes()).hexdigest()==orig['sha256'], 'Published course changed')
    doc = PdfReader(source)
    old_outline = list(course_outline(doc,doc.outline))
    front = int(vol['total_pages'])-int(vol['body_pages'])
    gate = f'part.{part}'
    intro = 'ade.guide.'+code+'.0'
    chapters = [f"chapter.{part}.{r['chapter']}" for r in course('chapters')]
    sections = [f"section.{part}.{r['section']}" for r in course('sections')]
    guide = destinations[intro]
    starts = [destinations[k] for k in chapters]
    first = starts[0]
    delta = first-1-front
    verify(destinations[gate]==1 and ('PART '+roman) in ' '.join(text[1].split()), 'Wrong gate')
    verify(first-guide==old_outline[2][2]-2, 'Different guide length')
    verify(guide>=3 and first>guide,'Check local contents and guide order')
    verify([(r['destination'],r['depth']) for r in outline[:2]]==[(gate,0),(intro,1)],'Unexpected Part/guide bookmark')
    verify([r['destination'] for r in outline if r['parent']==gate]==[intro,*chapters], 'Chapter parent or order')
    for r in outline:
        key = r['destination']
        if key in sections:
            verify(r['parent']==f"chapter.{part}."+key.split('.')[2], 'Section parent '+key)
    toc = [r for r in links if r['page']<guide]
    verify(set(r['page'] for r in toc)==set(range(2,guide)), 'Check contents page range')
    verify(set(r['destination'] for r in toc)==set(chapters+sections), 'Unexpected or missing contents targets')
    verify(all(v>=2 for v in Counter(r['destination'] for r in toc).values()),'Missing title or page link')
    verify([r['target'] for r in toc]==sorted(r['target'] for r in toc),'Contents out of order')
    details = outline[2:]
    verify(len(details)==len(old_outline)-3, 'Body bookmark count changed')
    for i,(b,(depth,title,n)) in enumerate(zip(details,old_outline[3:])):
        verify((b['depth'],b['title'])==(depth+1,title), f'Bookmark {i+1}: {b["title"]} vs {title}')
    summary.extend([f'Part {roman}: 1; contents: 2-{guide-1}; guide: {guide}-{first-1}; chapters: {starts}',
                    f'Printed contents: {len(chapters)} chapters, {len(sections)} sections, {len(toc)} links'])
    old,new = read_aux(root.parents[1]/vol['toc']),read_aux(proof)
    keys = {r['source_key']:r['merged_key'] for r in course('labels')}
    verify(list(old)==list(keys), 'Baseline AUX order changed')
    verify(list(new)==['part:'+code,*keys.values()], 'Unexpected merged labels or order')
    verify(new['part:'+code].anchor==gate and new['part:'+code].number==roman,'Wrong Part label')
    mapping = {}
    label_rows = []
    for key, renamed in keys.items():
        before, after = old[key],new[renamed]
        verify((before.number,before.title)==(after.number,after.title),f'Label content changed: {key}')
        target = destinations.get(after.anchor)
        verify(str(target)==after.folio, f'Wrong destination page for {key}')
        if not before.anchor.startswith(('AMS.','Item.','section*.')):
            prefix, rest = re.split(r'\.(?=\d)',before.anchor,maxsplit=1)
            verify(after.anchor==f'{prefix}.{part}.{rest}',f'Anchor for {key}: {after.anchor} vs {before.anchor}')
        mapping[before.anchor]=after.anchor
        label_rows.append(dict(source=key,merged=renamed,number=after.number,original=int(before.folio)+front,
                               page=target,anchor=after.anchor))
    verify(len(mapping)==len(keys)==len(set(mapping.values())), 'Aliased anchors')
    write_csv('labels.csv',label_rows)
    orig_links = []
    for i,p in enumerate(doc.pages,1):
        if old_outline[2][2]<=i<=front or i==1:
            continue
        for ref in p.get('/Annots',[]):
            a=ref.get_object()
            if a.get('/Subtype')=='/Link':
                dest = str(a['/Dest'] if '/Dest' in a else a['/A']['/D'])
                orig_links.append((i,mapping[dest]))
    refs = [r for r in links if r['page']>=guide]
    verify([to for pg,to in orig_links]==[r['destination'] for r in refs],'Changed guide/body link sequence')
    verify(len([r for r in refs if r['page']<first])==len(course('guide-links')), 'Check guide links')
    summary.append(f'Course labels: {len(keys)} + 1 part label. Guide/body links: {len(refs)}')
    files = proof.with_suffix('.fls').read_text(encoding='utf-8',errors='replace')
    inputs = {s.removeprefix('./') for s in re.findall(r'^INPUT (.+)$',files,re.M)}
    staged = course(code.lower()+'-inputs')
    wanted = {r['target'] for r in staged}
    wanted.update([f'parts/{part:02}-{code.lower()}.tex',f'frontmatter/guides/{code}.tex'])
    verify({s for s in inputs if s.startswith(('parts/','chapters/','figures/','frontmatter/'))}==wanted,
           'Unexpected or missing TeX sources')
    verify(not any(s.startswith('config/sample-') for s in inputs),'Sample overrides loaded')
    for row in staged:
        verify(hashlib.sha256((root/row['target']).read_bytes()).hexdigest()==row['target_sha256'],row['target'])
    original = extract(source)
    candidate = extract(file)
    oldcuts = [int(r['printed_page'])+front for r in course('chapters')]+[len(original)]
    newcuts = starts+[len(candidate)]
    spans = [(2,old_outline[2][2],guide,first)]
    spans += list(zip(oldcuts,oldcuts[1:],newcuts,newcuts[1:]))
    def same(x,y):
        return re.sub(r'[ \t\n]','',''.join(x))==re.sub(r'[ \t\n]','',''.join(y))
    def matches(a):
        return all(same(a[l:h],candidate[m:n]) for l,h,m,n in spans)
    if not matches(original):
        common = extract(source,file)
        if common!=original:
            summary.append('Source Type 1 math ToUnicode maps aligned in memory for text extraction')
            original=common
    result=[]
    for ch,(lo,hi,ml,mh) in enumerate(spans):
        a,b=original[lo:hi],candidate[ml:mh]
        exact=sum(x==y for x,y in zip(a,b))
        equal=same(a,b)
        if not equal:
            x,y=(re.sub(r'[ \t\n]','',''.join(t)) for t in (a,b))
            k=next((i for i,(f,g) in enumerate(zip(x,y)) if f!=g),min(len(x),len(y)))
            verify(False,f'Content of group {ch} at {k}: {x[max(0,k-12):k+18]!r} vs {y[max(0,k-12):k+18]!r}')
        result.append(dict(chapter=ch or 'guide',source_start=lo,source_end=hi-1,start=ml,end=mh-1,
                           exact_pages=exact,normalized_pages=sum(same(x,y) for x,y in zip(a,b)),text_match=equal))
    write_csv('compare.csv',result)
    summary.append(f"Pages excluding running heads and folios: {sum(r['exact_pages'] for r in result)} exact, "
                   f"{sum(r['normalized_pages'] for r in result)} after whitespace normalization / {len(candidate)-guide}")
    shifts = sum(row['page']!=row['original']+delta for row in label_rows)
    summary.append(f'Labels with a changed relative page: {shifts}')
    if not shifts:
        verify(all(i+(guide-2 if i<=front else delta)==r['page'] for (i,k),r in zip(orig_links,refs)),
               'Link source page shift')
        verify(all(n+delta==b['page'] for b,(_,_,n) in zip(details,old_outline[3:])), 'Bookmark page shift')
