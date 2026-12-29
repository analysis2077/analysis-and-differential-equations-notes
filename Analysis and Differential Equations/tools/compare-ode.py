"""Compare Part II with the accepted ODE PDF. This tool never invokes TeX."""
import argparse
import csv
import hashlib
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'build/part-ii/ADE-Part-II.pdf'
REPORT = ROOT / 'build/review/ode/compare.txt'
NUMBERED = ('definition', 'assumption', 'theorem', 'lemma', 'proposition',
            'corollary', 'observation', 'example', 'exercise', 'remark', 'figure')
# Only match running heads and folios, never a whole arbitrary first/last line.
HEAD = re.compile(r'^(?:Chapter [1-7] \| .+|[1-7]\.[1-7] [^\n]+)\n')
FOOT = re.compile(r'\nArchive Page (?:[ivxlcdm]+|[0-9]+)\s*\Z')


def inventory(name):
    with (ROOT / 'inventory' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return [r for r in csv.DictReader(f) if r['course'] == 'ODE']


def extract(pdf):
    # Use raw reading order to retain glyphs in mathematical displays, including
    # super/subscripts. Use an ASCII relative filename for Windows TeX Live.
    exe = shutil.which('pdftotext')
    if not exe:
        raise SystemExit('Put Poppler pdftotext on PATH.')
    result = subprocess.run([exe, '-raw', '-enc', 'UTF-8', pdf.name, '-'],
                            cwd=pdf.parent, capture_output=True, check=True)
    if result.stderr:
        raise SystemExit(result.stderr.decode('utf8', 'replace'))
    pages = result.stdout.decode('utf8').replace('\r', '').rstrip(' \n\f').split('\f')
    starts = [(int(m[1]), n) for n, s in enumerate(pages)
              if (m := re.match(r'^CHAPTER (\d+)\n', s))]
    if [i for i, _ in starts] != list(range(1, 8)):
        raise ValueError(f'Expected all seven chapter openings in {pdf.name}, got {starts}')
    cuts = [n for _, n in starts] + [len(pages)]
    # The course has Contents after the preface, the book has it before the guide.
    guide = next(n for n, s in enumerate(pages[:cuts[0]])
                 if s.startswith('Ordinary Differential Equations\nThis part develops'))
    groups = [(guide, guide + 2)] + list(zip(cuts, cuts[1:]))
    parts = []
    for group, (lo, hi) in enumerate(groups):
        body = []
        for n in range(lo, hi):
            page = FOOT.sub('', pages[n])
            if n > lo:
                page = (HEAD.sub('', page) if group else
                        re.sub(r'^(?:Preface|Ordinary Differential Equations)\n', '', page))
            body.append(page)
        parts.append((lo + 1, body))
    return parts


def normalize(text):
    # Some extracted math glyphs are control codes, so remove only ordinary
    # horizontal and vertical spacing characters, not every Unicode whitespace.
    return re.sub(r'[ \t\n]+', '', text)


def counts(ch, text):
    # A quoted theorem on a new line can repeat its heading. Count identifiers
    # once per kind and chapter, then check against the TeX inventory.
    ids = re.findall(r'^(' + '|'.join(t.title() for t in NUMBERED)
                     + rf') ({ch}\.\d+)\b', text, re.M)
    result = Counter(kind.lower() for kind, number in set(ids))
    result['proof'] = len(re.findall(r'^Proof(?:\.| of Theorem \d+\.\d+\.)', text, re.M))
    result['proofidea'] = len(re.findall(
        r'^(?:Solution idea|Strategy Briefing|Proof mechanism|Comparison mechanism)$', text, re.M))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', nargs='?', type=Path, default=DEFAULT)
    parser.add_argument('--self-test', action='store_true', help='audit the source only, without writing a report')
    args = parser.parse_args()
    record = next(r for r in inventory('source-files') if r['kind'] == 'published-pdf')
    source = ROOT.parents[1] / record['source']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['sha256']:
        raise SystemExit('The published ODE PDF has changed since the inventory.')
    accepted = extract(source)
    actual = accepted if args.self_test else extract(args.pdf.resolve())
    env = inventory('environments')
    expected_tags = {r['number'] for r in inventory('labels') if r['source_anchor'].startswith('equation.')}
    issues, lines, totals, tags = [], [], Counter(), set()
    lines.append('Source self-test' if args.self_test else f'Compared {source.name} with {args.pdf.name}')
    lines.append('PDF pages, excluding running heads and Archive Page folios. Normalized text also excludes ordinary whitespace.')
    lines.append('Group | course | candidate | identical pages | normalized identical pages | normalized chapter text match')
    for ch, ((a, before), (b, after)) in enumerate(zip(accepted, actual)):
        label = f'Chapter {ch}' if ch else 'Guide'
        left, right = [normalize(p) for p in before], [normalize(p) for p in after]
        exact_pages = sum(x == y for x, y in zip(before, after))
        equal_pages = sum(x == y for x, y in zip(left, right))
        x, y = ''.join(left), ''.join(right)
        lines.append(f'{label} | {a}-{a+len(left)-1} | {b}-{b+len(right)-1} | '
                     f'{exact_pages}/{len(left)} | {equal_pages}/{len(left)} | {x==y}')
        if x != y:
            i = next((k for k, (s, t) in enumerate(zip(x, y)) if s != t), min(len(x), len(y)))
            for name, text, pages, start in [('course', x, left, a), ('candidate', y, right, b)]:
                page, end = start, 0
                for page, chunk in enumerate(pages, start):
                    end += len(chunk)
                    if end > i:
                        break
                issues.append(f'{label}, {name} PDF {page}, first difference near {text[max(0,i-30):i+50]!r}')
        if ch:
            whole = '\n'.join(after)
            seen = counts(ch, whole)
            for kind in (*NUMBERED, 'proof', 'proofidea'):
                expected = int(env[ch-1][kind])
                if seen[kind] != expected:
                    issues.append(f'{label}: {kind} expected {expected}, found {seen[kind]}')
            totals.update(seen)
            tags.update(re.findall(r'\(([1-7]\.\d+)\)', whole))
    if tags != expected_tags:
        issues.append(f'Parenthesized equation numbers: missing {sorted(expected_tags-tags)}, extra {sorted(tags-expected_tags)}')
    lines.append('Numbered headings and proof boxes: ' + ', '.join(f'{k}={totals[k]}' for k in (*NUMBERED, 'proof', 'proofidea')))
    lines.append(f'Distinct parenthesized equation numbers: {len(tags)}')
    lines.append(f'Errors: {len(issues)}')
    report = '\n'.join(lines + issues) + '\n'
    if not args.self_test:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report, encoding='utf-8')
    print(report.encode('ascii', 'backslashreplace').decode('ascii'), end='')
    return bool(issues)


if __name__ == '__main__':
    raise SystemExit(main())
