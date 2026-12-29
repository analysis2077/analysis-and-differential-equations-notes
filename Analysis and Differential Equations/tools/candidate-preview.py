"""Render candidate contact sheets from actual PDF bookmarks, targets and page labels.

Run from the project directory with python -B tools/candidate-preview.py.
Use --only Contents to refresh one sheet. No TeX jobs or edits to the PDF.
"""
import argparse
import runpy
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw
from pypdf import PdfReader


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = Path('build/candidate/Analysis-and-Differential-Equations.pdf')
OUTPUT = Path('build/review/candidate/previews')
SIZES = {'Parts': (4, 720), 'Contents': (4, 840), 'Chapters': (4, 755),
         'Boundaries': (4, 665), 'Reading': (4, 800)}
sample = runpy.run_path(str(PROJECT / 'tools/sample-preview.py'))
render, label_font = sample['render'], sample['label_font']


def pages_for(pdf):
    """Return 1-based physical pages. A gate's folio is set even when hidden."""
    reader = PdfReader(pdf)
    labels = [''] + list(reader.page_labels)
    named = reader.named_destinations
    outline = {}

    def collect(items):
        for item in items:
            if isinstance(item, list):
                collect(item)
            elif item.title in ('Preface', 'Contents', 'Comprehensive Exercises'):
                outline[item.title] = item

    collect(reader.outline)

    def page(name):
        anchor = named.get(name) or outline.get(name)
        if anchor is None:
            raise ValueError(f'Missing bookmark or destination {name}')
        index = reader.get_destination_page_number(anchor)
        if index is None or index < 0:
            raise ValueError(f'Unresolved bookmark or destination {name}')
        return index + 1

    gates = [page(f'part.{i}') for i in range(1, 8)]
    preface, contents = page('Preface'), page('Contents')
    if not (1 < preface < contents < gates[0] and gates == sorted(set(gates))):
        raise ValueError('Unexpected reading order of front matter and part gates')
    # Find the author's subtitle explanation even if the preface is repaginated.
    ongoing = next((p for p in range(preface+1, contents)
                    if 'unfinished' in reader.pages[p-1].extract_text().lower()), None)
    if ongoing is None:
        raise ValueError('No explanation of Unfinished in the preface')
    local = []
    for part, course in [(3, 'BPDE'), (4, 'ACA')]:
        first = gates[part-1] + 1
        guide = page(f'ade.guide.{course}.0')
        if first >= guide:
            raise ValueError(f'Missing local contents for Part {part}')
        local.extend((first, max(first+1, guide-1)))
    sheets = {
        'Parts': [1, *gates],
        'Contents': list(range(contents, gates[0])),
        'Chapters': [page(f'chapter.{i}.{c}') for i, c in
                     enumerate((11, 5, 9, 13, 5, 11, 8), 1)] + [page('Comprehensive Exercises')],
        'Boundaries': [p for gate in gates[1:] for p in (gate-1, gate)],
        'Reading': [preface, ongoing, labels.index('999'), labels.index('1000'),
                    *local, page('ade.guide.MI.0'), page('figure.6.1.1'),
                    page('fa.problem.C.31.2'), len(reader.pages)],
    }
    return sheets, labels


def sheet(pdf, pages, labels, cols, width):
    """Match the stage 2 and 3 boards, adding the book folio to each caption."""
    cols = min(cols, len(pages))
    margin, gap = round(width * .039), round(width * .031)
    size = round(width * .027)
    font = label_font(size)
    caption = round(size * 2.2)
    with ThreadPoolExecutor(max_workers=3) as pool:
        images = list(pool.map(lambda n: render(pdf, n, width), pages))
    height = max(image.height for image in images)
    rows = (len(pages) + cols - 1) // cols
    w = 2 * margin + cols * width + (cols-1) * gap
    h = 2 * margin + rows * (height+caption) + (rows-1) * gap
    board = Image.new('RGB', (w, h), '#F1F3F6')
    draw = ImageDraw.Draw(board)
    for i, (n, image) in enumerate(zip(pages, images)):
        row, col = divmod(i, cols)
        count = min(cols, len(images)-row*cols)
        left = (w - count*width - (count-1)*gap) // 2
        x = left + col*(width+gap)
        y = margin + row*(height+caption+gap)
        draw.rectangle((x-1, y-1, x+width, y+image.height), outline='#CAD0DA')
        board.paste(image, (x, y))
        folio = labels[n] if n == 1 else f'Archive Page  {labels[n]}'
        draw.text((x+width//2, y+height+caption//2), f'PDF  {n}     /     {folio}',
                  anchor='mm', font=font, fill='#455568')
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, default=SOURCE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    parser.add_argument('--only', choices=SIZES)
    args = parser.parse_args()
    pdf = (PROJECT / args.pdf).resolve()
    dest = (PROJECT / args.out).resolve()
    if not pdf.is_file() or not shutil.which('pdftoppm'):
        parser.error('Provide an existing PDF and place Poppler pdftoppm on PATH.')
    if not dest.is_relative_to(PROJECT):
        parser.error('The output directory must be within the project.')
    sheets, labels = pages_for(pdf)
    dest.mkdir(parents=True, exist_ok=True)
    for name, numbers in sheets.items():
        if args.only and args.only != name:
            continue
        board = sheet(pdf, numbers, labels, *SIZES[name])
        target = dest / f'ADE-Candidate-{name}.png'
        board.save(target, compress_level=4)
        locations = ', '.join(f'{n}/{labels[n]}' for n in numbers)
        print(f'{target.name} {board.width}x{board.height}  PDF/folio {locations}', flush=True)
        board.close()


if __name__ == '__main__':
    main()
