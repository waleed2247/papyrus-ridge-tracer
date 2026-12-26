"""Render the fixed PHerc. 139 seven-miss audit. Run python track_plot.py > track_plot.svg."""
import csv
from html import escape
from pathlib import Path
import re

with Path(__file__).with_name('track_support.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if r['selected'] == '0']
missed = [r for r in rows if r['failed'] == '1' and r['either'] == '0']

# Geometry groups from stress_fits.csv. Verify both seed widths for each repeated fit.
groups = [('058', '0', 'wide_principal'), ('058', '0', 'wide_regression'),
          ('058', '2', 'narrow_principal'), ('059', '1', 'wide_regression'),
          ('059', '1', 'narrow_principal')]
data = []
for r in missed:
    w, seed, layer = re.fullmatch(r'0139_w(\d+)__\d+_extend_side_k(\d+)_s\d+__L(\d+)', r['case']).groups()
    group = groups.index((w, layer, r['mode']))
    data.append((group, int(seed), r))
data.sort(key=lambda x: x[:2])
if len(rows) != 39 or [d[:2] for d in data] != [(0,40),(0,64),(1,40),(1,64),(2,40),(3,64),(4,64)]:
    raise ValueError('Expected seven specific missed fits')

ink, muted, teal, amber = '#172f41', '#526678', '#00786f', '#a8490d'


def label(x, y, text, size=19, color=ink, weight=400, anchor='start'):
    print(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
          f'text-anchor="{anchor}">{escape(str(text))}</text>')


def rect(x, y, w, h, fill, radius=0):
    print(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"/>')


print('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" '
      'font-family="Arial, Liberation Sans, sans-serif" role="img" aria-labelledby="title desc">')
print('<title id="title">Seven benchmark failures passed both OneSheet checks</title>'
      '<desc id="desc">Six fits had track votes on fewer than half the vertices. '
      'Scoring cutter retention only on the extension caught the seventh. '
      'Seven fits represent five distinct extensions.</desc>')
rect(0, 0, 1200, 700, '#fff')
label(34, 38, 'PHERC. 139    /    39 ALTERNATIVE CT FITS', 17, teal, 700)
label(34, 85, 'Seven benchmark failures passed both OneSheet checks', 36, ink, 700)
label(34, 123, 'Six had less than 50% track coverage. Scoring the cutter only on new growth caught the seventh.', 22, muted)
rect(24, 153, 1152, 51, '#eaf0f4', 5)
for x, name in [(36, 'Fit'), (94, 'Patch'), (223, 'CT method'), (429, 'Seed'),
                (583, 'Votes / vertices'), (755, '50%'), (1006, 'Coverage'), (1157, 'Agreement')]:
    label(x, 185, name, 17, ink, 700, 'middle' if x == 755 else 'end' if x >= 429 else 'start')
for j, (group, seed, r) in enumerate(data):
    w, layer, mode = groups[group]
    seen, total = int(r['seen']), int(r['vertices'])
    sparse = 2 * seen < total
    if sparse != (j < 6) or (r['target_cut'] == 'flag') != (j == 6):
        raise ValueError('Review triggers changed')
    y = 238 + j * 49
    color = teal if sparse else amber
    if j == 6:
        rect(24, y-31, 1152, 48, '#fff4e8', 4)
    elif j in (2, 4, 5):
        rect(24, y-32, 1152, 1, '#d4dfe5')
    label(43, y, 'ABCDE'[group], 20, color, 700)
    label(94, y, f'w{w} L{layer}', 19, ink, 700)
    label(223, y, mode.replace('_',' '), 18)
    label(429, y, seed, 18, muted, 400, 'end')
    label(583, y, f'{seen} / {total}', 18, muted, 400, 'end')
    rect(605, y-15, 300, 17, '#e1e8ed', 3)
    rect(605, y-15, round(300*seen/total, 2), 17, color, 3)
    rect(754, y-21, 2, 29, ink)
    label(1006, y, f'{seen/total:.1%}', 20, color, 700, 'end')
    label(1157, y, f'{float(r["agreement"]):.1%}', 20, ink, 700, 'end')
rect(24, 568, 1152, 1, '#bdcdd7')
label(34, 603, 'Fits A and B each appear twice with different seed widths (40 or 64 columns). Seven fits cover five distinct extensions.', 19)
label(34, 636, 'Coverage is the fraction of valid vertices with a track vote, including the seed. Agreement is measured among voters.', 19, muted)
label(34, 669, 'We tested the review rules after seeing the results. The benchmark compares each fit to a reference mesh.', 19, muted)
print('</svg>')
