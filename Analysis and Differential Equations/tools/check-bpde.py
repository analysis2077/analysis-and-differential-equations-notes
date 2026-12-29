"""Targeted checks for the isolated Part III proof, without invoking TeX."""
import re
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / 'chapters/bpde'
PROOF = ROOT / 'build/part-iii/ADE-Part-III.pdf'
SOURCE = ROOT.parent / 'Basic Partial Differential Equations/output/pdf/Basic-Partial-Differential-Equations.pdf'
REPORT = ROOT / 'build/review/bpde/details.txt'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def target(doc, dest):
    return doc.get_destination_page_number(dest)+1, float(dest.left), float(dest.top)


def details(doc):
    """Collect only the five manual level-2 entries and their parent section."""
    result = {}
    def walk(nodes, parent=''):
        title = ''
        for item in nodes:
            if isinstance(item, list):
                walk(item, title)
            else:
                title = item.title
                if title in titles:
                    require(title not in result, 'Duplicate bookmark '+title)
                    result[title] = (parent.split()[0], target(doc,item))
    walk(doc.outline)
    return result


def body_links(doc):
    for n,p in enumerate(doc.pages, 1):
        if n < 6:
            continue
        for ref in p.get('/Annots', []):
            link = ref.get_object()
            if link.get('/Subtype')=='/Link':
                yield n, str(link.get('/Dest') or link['/A']['/D'])


def scoped(key):
    kind, rest = key.split('.',1)
    return kind+'.3.'+rest


def first_links(doc):
    return [(n,key) for n,key in body_links(doc) if n<35]


course = PdfReader(SOURCE)
proof = PdfReader(PROOF)
lines = []
require(len(proof.pages)==len(course.pages)==292,'Check pagination')
for name in ('chapter.1','chapter.9'):
    require(target(course,course.named_destinations[name])==target(proof,proof.named_destinations[scoped(name)]),
            'Check -final chapter '+name)
calls = re.findall(r'\\BPDEChapterNumber\{(\d+)\}\{([^{}]+)\}',(BODY/'BPDE-01.tex').read_text(encoding='utf-8'))
original = first_links(course)
actual = first_links(proof)
require(len(calls)==10 and [k for _,k in original]==['chapter.'+i for i,_ in calls],'Original chapter calls')
require([(p,scoped(k)) for p,k in original]==actual, 'Check first-chapter links')
lines.append('First chapter (PDF source -> target)')
for start,key in actual:
    end,_,_ = target(proof,proof.named_destinations[key])
    lines.append(f'{start} -> {end} ({key})')

titles = {}
for ch,section in [(7,'7.2'), (8,'8.3')]:
    src=(BODY/f'BPDE-{ch:02}.tex').read_text(encoding='utf-8')
    for title,key in re.findall(r'\\BPDEDetailBookmark\{([^{}]+)\}\{([^{}]+)\}',src):
        titles[title]=(section,key+'.2')
before,after=details(course),details(proof)
require(len(titles)==5 and before==after and list(after)==list(titles),'Detail bookmark order or position')
lines.append('Manual bookmarks')
for title,(section,key) in titles.items():
    pos=target(proof,proof.named_destinations[key])
    require(after[title]==(section,pos),'Parent section or destination of '+title)
    lines.append(f'{section} | {title} | PDF {pos[0]}')

links=list(body_links(proof))
lines.append('Figure and equation targets')
for kind,nums in [('figure',[f'2.{n}' for n in range(1,12)]),
                  ('equation',['5.12','6.26','9.1','9.2'])]:
    for number in nums:
        key=f'{kind}.{number}'
        dest=target(course,course.named_destinations[key])
        require(dest==target(proof,proof.named_destinations[scoped(key)]),key+' moved')
        rows=[p for p,k in links if k==scoped(key)]
        if kind=='equation':
            require(rows==[p for p,k in body_links(course) if k==key] and bool(rows),key+' references')
        lines.append(f'{key} | PDF {dest[0]} | linked from {rows}')

REPORT.parent.mkdir(exist_ok=True,parents=True)
REPORT.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Part III: 10 chapter links, 5 manual bookmarks, 11 figures and 4 numbered equation targets verified.')
