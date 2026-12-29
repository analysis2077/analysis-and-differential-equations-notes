"""Check the MA-specific layout, glyph mapping and final Chapter 6 selection."""
from pathlib import Path
import argparse
import csv
import re
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'build/part-i/ADE-Part-I.pdf'
REPORT = ROOT / 'build/review/ma/special.txt'
TITLE = '2.2 The Most Important Classes of Real Numbers and Computational Aspects of Operations with Real Numbers'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def outline(items):
    for item in items:
        if isinstance(item, list):
            yield from outline(item)
        else:
            yield item


def header_boxes(file, first, special):
    # Limit memory use on long volumes. Read TSV one line at a time, retaining
    # only running headers and words from the special chapter openings.
    heads, words = {}, {}
    with subprocess.Popen(['pdftotext','-tsv','-enc','UTF-8','-f',str(first),file.name,'-'],
                          cwd=file.parent,stdout=subprocess.PIPE) as task:
        for line in task.stdout:
            if not line.startswith(b'5\t'):
                continue
            pieces = line.rstrip(b'\r\n').split(b'\t',11)
            if len(pieces)!=12:
                continue
            p = int(pieces[1])
            y = float(pieces[7])
            if y >= 75 and p not in special:
                continue
            x, width, height = map(float,[pieces[6],pieces[8],pieces[9]])
            text = pieces[-1].decode('utf-8')
            if y < 75:
                heads.setdefault(p,[]).append((text,x,x+width,y,y+height))
            else:
                words.setdefault(p,[]).append((text,x,x+width,y,y+height))
        check(task.wait()==0, 'pdftotext TSV extraction failed')
    return heads, words


def main():
    opts = argparse.ArgumentParser(description=__doc__)
    opts.add_argument('file',type=Path,nargs='?',default=DEFAULT)
    file = opts.parse_args().file.resolve()
    pdf = PdfReader(file)
    info = []
    targets = {k:pdf.get_destination_page_number(d)+1 for k,d in pdf.named_destinations.items()}
    marks = [(item.title,pdf.get_destination_page_number(item)+1) for item in outline(pdf.outline)]
    with (ROOT/'inventory/chapters.csv').open(encoding='utf-8-sig', newline='') as f:
        chapters = [r for r in csv.DictReader(f) if r['course']=='MA']
    starts = [targets[f'chapter.1.{i}'] for i in range(1,16)]
    intro = targets['ade.guide.MA.0']
    check(intro==4 and starts[0]-intro==3, 'Expected two pages of contents and three introduction pages')
    front = starts[0]-1
    check(len(pdf.pages)-front==1167, 'Check Part I body length')
    check(starts==[front+int(r['printed_page']) for r in chapters], 'Chapter start change '+str(starts))
    info.append('Chapter starts: '+str(starts))
    expected, actual = [], []
    for row in chapters:
        ch = row['chapter']
        expected.append(f'chapter.1.{ch}')
        expected.extend(f'section.1.{ch}.{s}' for s in range(1,int(row['sections'])+1))
    for n in range(2,intro):
        entries = []
        for item in pdf.pages[n-1].get('/Annots',[]):
            obj = item.get_object()
            key = str(obj.get('/Dest') or obj['/A']['/D'])
            # Title, wrapping lines and page number all link to the same entry.
            if not entries or key != entries[-1]:
                entries.append(key)
        check(entries and not entries[-1].startswith('chapter.'), f'Empty page or orphan chapter in contents {n}')
        info.append(f'Local ToC page {n}: {len(entries)} entries, {entries[0]} to {entries[-1]}.')
        actual.extend(entries)
    check(actual==expected, 'Missing, duplicated or out-of-order Part I contents')
    ch6 = (ROOT/'chapters/ma/MA-06.tex').read_text(encoding='utf-8')
    sections = [(4,'Some Applications of Integration',front+423),(5,'Improper Integrals',front+443)]
    for number, heading, p in sections:
        section = r'\section{'+heading+'}'
        check(ch6.count(section)==1, f'Check source copies of {heading}')
        body = ch6.split(section)[1].split(r'\section{')[0]
        for env in ('exercise','solution'):
            check(body.count(r'\begin{'+env+'}')==2, f'Check {env} in {heading}')
        check(marks.count((f'6.{number} '+heading,p))==1, f'Bookmark mismatch: {heading}')
        check(targets[f'section.1.6.{number}']==p, f'Page mismatch: {heading}')
        info.append(f'6.{number} {heading}: one section on {p}, two exercises with solutions.')
    equations = {k for k in targets if k.startswith('equation.1.6.')}
    check(equations=={f'equation.1.6.{i}' for i in range(1,65)}, 'Chapter 6 equations')
    info.append('Chapter 6: equation targets 6.1 through 6.64 verified.')
    fonts = {}
    for page in pdf.pages:
        for value in page['/Resources'].get('/Font',{}).values():
            font = value.get_object()
            if font['/BaseFont'].endswith('MSBM10'):
                fonts[value.idnum] = font['/ToUnicode'].get_data()
    cmap = (ROOT/'config/cmap/msbm10').read_bytes()
    def mappings(b):
        # The common CMap adds \nmid for ACA. Older MA proofs do not use it.
        return re.findall(rb'<[0-9A-F]+>',re.sub(rb'<2D>\s*<2224>',b'',b))
    check(fonts and all(mappings(actual)==mappings(cmap) for actual in fonts.values()),'MSBM10 map')
    info.append('MSBM10 ToUnicode entries for MA agree with the local course map.')
    ch11, ch14 = starts[10], starts[13]
    special = {p for _,_,p in sections} | {ch11,ch14,ch14+1}
    heads, words = header_boxes(file, starts[0], special)
    for _, heading, n in sections:
        check(heading in ' '.join(w[0] for w in words[n]), f'Expected {heading} on page {n}')
    # Odd pages before the first section of a chapter have no right mark.
    before_first = {p for i,start in enumerate(starts,1)
                    for p in range(start+1,targets[f'section.1.{i}.1']) if p%2}
    check(set(heads)==set(range(starts[0],len(pdf.pages)+1))-set(starts)-before_first,
          'Missing or unexpected running heads')
    info.append(f'Odd pages before first section (no section mark): {sorted(before_first)}.')
    titles = {}
    for p, line in heads.items():
        check(all(x>=79 and right<=516.4 and y>=45 and bottom<=70 for _,x,right,y,bottom in line),
              f'Header outside bounds on {p}: {line}')
        titles[p]=' '.join(w[0] for w in line)
    long_titles=[p for p,t in titles.items() if t==TITLE]
    check(len(long_titles)>=10, f'Check long section 2.2 running mark: {long_titles}')
    info.append(f'All {len(heads)} body headers within bounds. Full 2.2 mark on {long_titles}.')
    check(('11 Surfaces and Differential Forms in Rⁿ',ch11) in marks,'Chapter 11 bookmark text')
    chapter_title = [w for w in words[ch11] if 306<=w[3]<342]
    check('Surfaces and Differential Forms in R n' in ' '.join(w[0] for w in chapter_title),
          'Chapter 11 title: '+repr(chapter_title))
    check(max(w[2] for w in chapter_title)<=502,'Chapter 11 title width')
    info.append(f'Chapter 11 title and superscript on {ch11}, bookmark verified.')
    first=' '.join(w[0] for w in words[ch14])
    route=' '.join(w[0] for w in words[ch14+1])
    check('Neru' in first and 'CHAPTER DUTY' in first and 'organize families of continuous functions.' in first,
          'Chapter 14 upper card must stay on the opening page')
    check('UNIFORM CONTROL OF LIMITING PROCESSES' in route and 'OUTPUT' in route
          and all(m in route for m in ('01','02','03','04')), 'Chapter 14 route page')
    info.append(f'Neru card on {ch14}. All four route stages and output on {ch14+1}.')
    REPORT.parent.mkdir(exist_ok=True,parents=True)
    REPORT.write_text('\n'.join(info)+'\n',encoding='utf-8')
    print('\n'.join(info))


if __name__=='__main__':
    main()
