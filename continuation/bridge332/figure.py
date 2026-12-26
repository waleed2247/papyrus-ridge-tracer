"""Render the fixed PHerc. 332 benchmark from the two aggregate score tables.

    python figure.py manual.csv mid.csv results.svg

Standard library only. Neither CT nor path coordinates are needed.
"""
import argparse
import csv
from html import escape
from pathlib import Path


METHODS = {
    'bridge': 'Papyrus Ridge',
    'walk': 'Local CT walk',
    'brightness': 'Intensity only',
    'line': 'Straight line',
}
SITES = {f'L{i:02}{suffix}' for i in range(1, 52) for suffix in 'ABC'}
TOTAL = len(SITES)
GOAL = (TOTAL + 1) // 2


def read(path):
    """Require every expected window exactly once, including failures."""
    hits = {method: set() for method in METHODS}
    seen = set()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            key = row['site']
            if key not in SITES or key in seen:
                raise ValueError(f'Unknown or duplicate window in {path}')
            seen.add(key)
            for method in METHODS:
                flag = row[method + '_ok']
                if flag not in ('0', '1'):
                    raise ValueError(f'Expected a binary pass flag in {path}')
                if flag == '1':
                    hits[method].add(key)
    if seen != SITES:
        raise ValueError(f'Incomplete benchmark in {path}')
    return hits


def figure(primary, midpoint):
    ink, muted = '#122E40', '#465C6B'
    accent, control, warning = '#006E68', '#617A92', '#AB4021'
    n = len(primary['bridge'])
    gained = len(primary['bridge'] - primary['walk'])
    lost = len(primary['walk'] - primary['bridge'])
    title = f'Papyrus Ridge passed {n} of {TOTAL} full windows'
    desc = []
    for label, hits in [('Two endpoints', primary), ('With midpoint', midpoint)]:
        desc.append(label + ' — ' + ', '.join(
            f'{name} {len(hits[m])}' for m, name in METHODS.items()) + '.')
    desc.append(f'The primary target required at least {GOAL} passes and a lead over every control.')
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="850" height="610" '
        'viewBox="0 0 850 610" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        '<desc id="desc">' + escape(' '.join(desc)) + '</desc>',
        '<rect width="850" height="610" fill="white"/>',
        '<g font-family="sans-serif">',
    ]

    def text(x, y, words, size=15, color=ink, bold=False, align='start'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                     f'font-weight="{700 if bold else 400}" text-anchor="{align}">'
                     f'{escape(str(words))}</text>')

    def rect(x, y, width, height, color):
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>')

    rect(0, 0, 850, 5, accent)
    text(28, 32, 'PAPYRUS RIDGE   /   PHerc. 332', 14, accent, True)
    text(822, 32, '51 hand-traced lines   ·   3 windows per line', 14, muted, align='end')
    text(28, 69, title, 27, ink, True)
    text(28, 96, 'Each 2.399 mm path had to stay within 38 µm of the reference in both directions.', 16, muted)
    rect(28, 114, 794, 1, '#C8D4D9')

    # Bar lengths encode counts on one common zero-based scale. Only the
    # primary test has a stated target. The secondary budget is separate.
    left, step = 192, 7.6
    if max(len(hit) for group in (primary, midpoint) for hit in group.values()) > 50:
        raise ValueError('Unexpected score range for this fixed figure')
    for group, (top, scores) in enumerate(((147, primary), (350, midpoint))):
        text(28, top, 'Two endpoints' if group == 0 else 'Two endpoints + exact midpoint', 18, ink, True)
        if group == 0:
            text(822, top, f'Primary goal   ≥ {GOAL} passes and a lead over every control', 14, warning, True, 'end')
        else:
            text(822, top, 'Simulated extra point   ·   Both halves must pass', 14, muted, False, 'end')
        for tick in range(0, 81, 20):
            x = left + tick*step
            rect(x, top+18, 1, 124, '#A7BAC5' if tick == 0 else '#DEE6EA')
            text(x, top+161, tick, 13, muted, align='middle')
        for i, (method, label) in enumerate(METHODS.items()):
            y = top + 32 + i*32
            count = len(scores[method])
            strong = method == 'bridge'
            color = accent if strong else control
            text(28, y+5, label, 15, accent if strong else ink, strong)
            rect(left, y-9, round(count*step, 2), 18, color)
            rect(round(left+count*step+5, 2), y-11, 94, 22, 'white')
            text(round(left+count*step+10, 2), y+5, f'{count}  ({count/TOTAL:.1%})', 15,
                 accent if strong else ink, strong)
        if group == 0:
            x = round(left + step*GOAL, 2)
            parts.append(f'<line x1="{x}" y1="{top+18}" x2="{x}" y2="{top+142}" '
                         f'stroke="{warning}" stroke-width="2" stroke-dasharray="5 4"/>')
            rect(618, top+21, 154, 22, 'white')
            text(x-10, top+37, f'{GOAL-n} passes short', 15, warning, True, 'end')
    rect(28, 529, 794, 1, '#C8D4D9')
    text(28, 555, f'With two endpoints, Papyrus Ridge gained {gained} windows and lost {lost} against the local CT walk.',
         15, ink, True)
    text(28, 580, 'Bars count whole windows passing out of 153. Windows on one line are correlated.', 15, muted)
    parts.extend(['</g>', '</svg>'])
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manual', 'mid', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.write_text(figure(read(args.manual), read(args.mid)), encoding='utf-8')
