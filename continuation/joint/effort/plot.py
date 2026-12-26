"""Plot the exact-guide curves for the 43 new PHerc. 332 windows."""
import argparse
import csv
import math
from pathlib import Path
from xml.sax.saxutils import escape

INK, MUTED, GRID = '#142c41', '#486075', '#dce5ed'
MARGIN, NEAREST, RANDOM = '#af431b', '#00746b', '#626e86'
SERIES = {('margin', 'priority'): MARGIN, ('nearest', 'priority'): NEAREST,
          ('nearest', 'random_mean'): RANDOM}


def read(path):
    values = {c: {} for c in SERIES.values()}
    with path.open(newline='', encoding='utf-8') as stream:
        for r in csv.DictReader(stream):
            color = SERIES.get((r['rule'], r['order']))
            if color is None or r['condition'] != 'center':
                continue
            n, area, failed = int(r['requests']), float(r['area']), float(r['failed'])
            if int(r['size']) != 43 or n in values[color]:
                raise ValueError('Not a unique 43-window comparison')
            if not (115 <= area <= 119 and 9.5 <= failed <= 15.5):
                raise ValueError('Value outside plot range')
            values[color][n] = (area, failed)
    if any(set(a) != set(range(44)) for a in values.values()):
        raise ValueError('Expected every request count from 0 through 43')
    if len({v[0] for v in values.values()}) != 1:
        raise ValueError('Different starting surfaces')
    for n, pair in values[RANDOM].items():
        for i, v in enumerate(pair):
            a, b = (values[NEAREST][k][i] for k in (0, 43))
            if not math.isclose(v, a + (b-a)*n/43, abs_tol=2e-9, rel_tol=0):
                raise ValueError('Unexpected random-order expectation')
    return values


def plot(values, target):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1220 628" width="1220" height="628">',
           '<title>PHerc. 332. Connected reference area and failed patches by request count</title>',
           '<desc>Exact simulated guide points on 43 new graph windows. The ranked margin rule '
           'did not meet its area target at 21 requests. The nearest rule improved on zero guides '
           'but fell short of its full-guidance result.</desc>',
           '<rect width="1220" height="628" fill="#fafcfe"/>',
           '<g font-family="DejaVu Sans, sans-serif">']

    def text(x, y, s, size=17, color=INK, weight=400, anchor='start'):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')

    def line(x, y, u, v, color, w=1.3, dash=''):
        dotted = ' stroke-dasharray="7 5"' if dash else ''
        out.append(f'<path d="M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}" stroke="{color}" stroke-width="{w}"{dotted}/>')

    text(36, 42, 'PHerc. 332   /   What changes with more guide requests?', 28, weight=700)
    text(36, 76, '43 new graph windows  ·  One simulated point on the reference per request  ·  Fixed wide at zero requests', 18, MUTED)
    for x, c, label in [(36, MARGIN, 'Ranked, 3-voxel margin'), (385, NEAREST, 'Ranked, nearest surface'),
                        (745, RANDOM, 'Random order, nearest surface (mean)')]:
        line(x, 116, x+45, 116, c, 3.5, c == RANDOM)
        text(x+56, 122, label, 17, c, 700)
    for i, (label, ticks, lo, hi) in enumerate([
            ('Connected reference area (mm²)', range(115,120), 115,119),
            ('Failed patches out of 43', range(10,16), 9.5,15.5)]):
        left = 82 + i*600
        x = lambda k: left + k*440/43
        y = lambda v: 473 - (v-lo)*263/(hi-lo)
        text(left-46, 174, label, 21, weight=700)
        text(left+509, 174, 'Lower is better' if i else 'Higher is better', 15, MUTED, 400, 'end')
        for t in ticks:
            line(left, y(t), x(43), y(t), GRID)
            text(left-13, y(t)+6, str(t), 16, MUTED, anchor='end')
        line(left, 473, x(43), 473, '#acbbc9')
        for k in (0, 10, 21, 32, 43):
            main = k in (21,43)
            if main:
                line(x(k), 201, x(k), 473, '#95a9bb', 1.5, True)
            text(x(k), 502, str(k), 18, INK if main else MUTED, 700 if main else 400, 'middle')
        text(left+220, 534, 'Guide requests', 18, weight=700, anchor='middle')
        for c in (RANDOM, MARGIN, NEAREST):
            path = f'M{left} {y(values[c][0][i]):.2f}'
            for k in range(1,44):
                px, py = x(k), y(values[c][k][i])
                path += f'H{px:.2f}V{py:.2f}' if i and c != RANDOM else f'L{px:.2f} {py:.2f}'
            style = 'stroke-dasharray="7 5" stroke-width="2.8"' if c == RANDOM else 'stroke-width="3.6"'
            out.append(f'<path d="{path}" fill="none" stroke="{c}" stroke-linejoin="round" {style}/>')
        for c in (MARGIN, NEAREST):
            for k in (21,43):
                point = values[c][k][i]
                px, py = x(k), y(point)
                out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="6" fill="{c}" stroke="white" stroke-width="2"/>')
                side = k == 43
                lift = -14 if (c == NEAREST) != bool(i) else 25
                before = not i and not side
                text(px-12 if before else px+13, py+(6 if side else lift), f'{point:.0f}' if i else f'{point:.2f}', 18, c, 700, 'end' if before else 'start')
    line(36, 555, 1184, 555, GRID)
    text(36, 582, 'At the planned 21 requests the margin rule reduced failures but recovered less connected area than zero guides.', 17, weight=700)
    text(36, 609, 'Area excludes the 11 × 11 guide region in every case. A patch fails at 148 or more errors among 1,479 positions.', 16, MUTED)
    target.write_text('\n'.join(out + ['</g></svg>','']), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('curves', type=Path)
    parser.add_argument('svg', type=Path)
    args = parser.parse_args()
    plot(read(args.curves), args.svg)
