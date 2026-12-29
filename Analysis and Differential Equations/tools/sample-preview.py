"""Render selected physical PDF pages with Poppler. No TeX process is run.

Example from the project directory:
    python tools/sample-preview.py --pages 1,12-14,57,60 --cols 3 --width 740 --out output/ADE-Preview.png

Input and output paths resolve against this project, even when called elsewhere.
A bare output filename goes to build/review/previews.
"""
import argparse
import io
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PROJECT = Path(__file__).resolve().parents[1]
REVIEW = PROJECT / "build/review/previews"


def page_numbers(parts):
    pages = []
    for item in re.split(r"[,\s]+", " ".join(parts).strip()):
        match = re.fullmatch(r"([1-9]\d*)(?:-([1-9]\d*))?", item)
        if not match:
            raise ValueError(f"Invalid physical page or range: {item!r}")
        first = int(match[1])
        last = int(match[2] or match[1])
        step = 1 if last >= first else -1
        pages.extend(range(first, last + step, step))
    return pages


def label_font(size):
    for name in ("segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render(pdf, number, width):
    # Render twice as wide and downsample for small type and hairlines.
    command = [
        "pdftoppm", "-singlefile", "-f", str(number), "-l", str(number),
        "-scale-to-x", str(2 * width), "-scale-to-y", "-1", "-png", str(pdf),
    ]
    result = subprocess.run(command, capture_output=True, cwd=pdf.parent)
    if result.returncode or not result.stdout:
        reason = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"Could not render PDF page {number}. {reason}")
    with Image.open(io.BytesIO(result.stdout)) as page:
        height = round(page.height * width / page.width)
        return page.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)


def sheet(pdf, pages, cols, width):
    cols = min(cols, len(pages))
    margin = max(16, round(width * .039))
    gutter = max(14, round(width * .031))
    size = max(12, round(width * .027))
    font = label_font(size)
    label_height = round(size * 2.2)
    rows = (len(pages) + cols - 1) // cols
    with ThreadPoolExecutor(max_workers=min(3, len(pages))) as pool:
        images = list(pool.map(lambda n: render(pdf, n, width), pages))
    heights = [max(im.height for im in images[i:i+cols]) for i in range(0, len(images), cols)]
    w = 2 * margin + cols * width + (cols - 1) * gutter
    h = 2 * margin + sum(heights) + rows * label_height + (rows - 1) * gutter
    board = Image.new("RGB", (w, h), "#F1F3F6")
    pen = ImageDraw.Draw(board)
    y = margin
    for row, row_height in enumerate(heights):
        group = images[row*cols:(row+1)*cols]
        left = (w - len(group) * width - (len(group) - 1) * gutter) // 2
        for col, page in enumerate(group):
            index = row * cols + col
            x = left + col * (width + gutter)
            pen.rectangle((x-1, y-1, x+width, y+page.height), outline="#CAD0DA")
            board.paste(page, (x, y))
            pen.text((x + width // 2, y + page.height + label_height // 2),
                     f"PDF  {pages[index]}", fill="#455568", font=font, anchor="mm")
        y += row_height + label_height + gutter
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf", type=Path, default=Path("build/sample/ADE-Sample.pdf"))
    parser.add_argument("--pages", required=True, nargs="+", help="1-based page numbers and inclusive ranges.")
    parser.add_argument("--cols", type=int, default=3)
    parser.add_argument("--width", type=int, default=720, help="Width of each rendered page in pixels.")
    parser.add_argument("--out", type=Path, required=True, help="PNG filename or project-relative path.")
    args = parser.parse_args()
    pdf = (PROJECT / args.pdf).resolve()
    dest = ((REVIEW if args.out.parent == Path(".") else PROJECT) / args.out).resolve()
    if not pdf.is_file():
        parser.error(f"Missing PDF: {pdf}")
    if dest.suffix.lower() != ".png" or not dest.is_relative_to(PROJECT):
        parser.error("Use a PNG destination in the project.")
    if args.cols <= 0 or args.width <= 0:
        parser.error("Width and column count must be positive.")
    if not shutil.which("pdftoppm"):
        parser.error("Please put Poppler pdftoppm on PATH.")
    try:
        pages = page_numbers(args.pages)
        board = sheet(pdf, pages, args.cols, args.width)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    dest.parent.mkdir(parents=True, exist_ok=True)
    board.save(dest, compress_level=4)
    print(f"{dest.relative_to(PROJECT)}  {board.width}x{board.height}  PDF {pages}")


if __name__ == "__main__":
    main()
