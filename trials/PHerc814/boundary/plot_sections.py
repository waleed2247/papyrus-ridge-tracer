"""Draw two CT sections and the recorded per-vertex profiles as an offline SVG.

Usage: python -B plot_sections.py /path/to/boundary814 sections.svg
Requires Python 3.10+ and NumPy. Uses no image assets, fonts or network requests.
The selection is descriptive. Both panels have complete sampling.
"""
from pathlib import Path
import csv
from html import escape
import sys
import numpy as np


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def profile(raw, is_native):
    """Recompute display traces and drops from archived profile samples."""
    x = np.arange(-144, 145, 8) if is_native else np.arange(-150, 151, 3)
    width = 3 if is_native else 5
    require(raw.shape == (len(x), 5) and np.isfinite(raw).all(), "Incomplete profiles")
    y = np.median(raw, axis=1)
    window = np.lib.stride_tricks.sliding_window_view(np.pad(y, width//2, mode='edge'), width)
    smooth = np.median(window, axis=1)
    centre = np.median(smooth[np.abs(x) <= 8])
    drop = min(smooth[x <= -30].max(), smooth[x >= 30].max()) - centre
    return x, smooth, drop


def load(base, tile, alert):
    with (base / 'results/vertices.csv').open(encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['id'] == tile]
    by_rc = {(int(r['tile_row']), int(r['tile_col'])): r for r in rows}
    rim = [(r, c) for r in range(11) for c in range(11) if min(r, c, 10-r, 10-c) < 2]
    require(len(rows) == 72 and sorted(by_rc) == rim, "Ring mismatch")
    idx, row = next((i, by_rc[rc]) for i, rc in enumerate(rim)
                    if by_rc[rc]['alert'] == str(alert) and by_rc[rc]['comparison_trough'] == 'True')
    def read(folder, field):
        with np.load(base / folder / (tile + '.npz'), allow_pickle=False) as f:
            return f[field][idx]
    grid = read('sections', 'ct')
    raw = read('arrays', 'native')
    native = profile(raw, True)
    fine = profile(read('outcomes', 'check'), False)
    require(grid.shape == (37,49) and grid.dtype == np.uint8 and grid.min() > 0, "Section missing samples")
    require(grid[18,24] == round(raw[18,0]), "Crosshair mismatch")
    require(abs(float(row['drop']) - native[2]) < 1e-9 and fine[2] >= 40, "Unexpected drop")
    return row, grid, native, fine


def draw(base):
    out = []
    put = out.append
    ink, secondary, teal, rust = '#17363b', '#3e595d', '#006961', '#a3421b'
    put('<svg xmlns="http://www.w3.org/2000/svg" width="1090" height="939" viewBox="0 0 1090 939" role="img" aria-labelledby="title desc">')
    put('<title id="title">PHerc. 814. A repeated warning and a missed trough.</title>')
    put('<desc id="desc">Both points have a trough in the 2.399 micrometre scan. The detector alerted at U01 and missed U11. Crosshairs mark the original mesh coordinates. Graphs below show local intensity profiles in each scan.</desc>')
    put('<rect width="1090" height="939" fill="#f7f7f1"/>')
    put('<g font-family="Arial, Helvetica, sans-serif">')
    def label(x, y, text, size=18, color=ink, weight=400, anchor='start'):
        put(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')
    def line(x1,y1,x2,y2,color='#c2ceca',w=1):
        put(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{w}"/>')
    label(36,33,'PAPYRUS RIDGE    /    PHerc. 814    /    TRIAL 2',16,teal,700)
    label(1054,33,'BOUNDARY INSPECTION',16,secondary,700,'end')
    line(36,48,1054,48)
    label(36,92,'Why an unflagged point still needs review',36,ink,700)
    label(36,125,'Both points show a trough in the second scan. Only the first triggered a warning in the original scan.',20)
    for left, tile, alert in [(36,'U01',True), (564,'U11',False)]:
        row, grid, native, fine = load(base, tile, alert)
        color = teal if alert else rust
        line(left,154,left+490,154,color,4)
        label(left,186,tile + ('   /   Warning corroborated' if alert else '   /   Trough missed'),25,color,700)
        label(left,212,'Mesh ' + row['segment'] + '   ·   Row ' + row['row'] + '   ·   Column ' + row['col'],18,secondary)
        # Each native sample occupies one square with its exact 8-bit grayscale value.
        put(f'<g transform="translate({left} 227) scale(10)" shape-rendering="crispEdges">')
        for v in np.unique(grid):
            path = ''.join(f'M{c} {r}h1v1h-1Z' for r,c in np.argwhere(grid == v))
            put(f'<path d="{path}" fill="#{int(v):02x}{int(v):02x}{int(v):02x}"/>')
        put('</g>')
        # The true central sample stays visible between the crosshair arms.
        for col, width in [('#1c2526',7),('#ffd151',3.5)]:
            put(f'<path transform="translate({left+245} 412)" d="M-28 0H-8M8 0H28M0 -28V-8M0 8V28" fill="none" stroke="{col}" stroke-width="{width}"/>')
        put(f'<rect x="{left+12}" y="543" width="135" height="43" rx="4" fill="#10282a" fill-opacity="0.93"/>')
        label(left+79.5,564,'100 µm',16,'white',700,'middle')
        line(left+79.5-500/9.362,576,left+79.5+500/9.362,576,'white',4)
        label(left,626,'Intensity along the surface normal',19,ink,700)
        x0,x1=left+42,left+475
        y0,y1=757,646
        def x(d):return x0+(d+150)/300*(x1-x0)
        def y(v):return y0-v/255*(y0-y1)
        for tick in (0,128,255):
            line(x0,y(tick),x1,y(tick),'#c3ceca')
            label(x0-8,y(tick)+5,str(tick),15,secondary,400,'end')
        put(f'<path d="M{x(0)} {y1-3}V{y0}" stroke="{ink}" stroke-width="1.7" stroke-dasharray="4 4"/>')
        for tick, val in [(-150,'−150 µm'),(0,'Mesh point'),(150,'+150 µm')]:
            label(x(tick),780,val,16,secondary,400,('start' if tick<0 else 'end' if tick>0 else 'middle'))
        for a,(ds,vv,drop) in enumerate((native,fine)):
            scol = '#596174' if not a else '#006d63'
            dash = ' stroke-dasharray="7 4"' if not a else ''
            pts = ' '.join(f'{x(d):.2f},{y(v):.2f}' for d,v in zip(ds,vv))
            put(f'<polyline points="{pts}" fill="none" stroke="{scol}" stroke-width="3" stroke-linejoin="round"{dash}/>')
            xe=left+4+243*a
            put(f'<path d="M{xe} 807h32" stroke="{scol}" stroke-width="3"{dash}/>')
            label(xe+40,813,('2.399 µm' if a else '9.362 µm') + ' scan',17,scol,700)
        label(left,844,f'Second-scan drop   {fine[2]:.1f}   /   threshold   40',20,ink,700)
    line(36,863,1054,863)
    label(36,891,'Amber crosshairs mark the source vertices on enlarged 9.362 µm CT sections. Mesh indices start at zero.',18,secondary)
    label(36,918,'Curves show smoothed local medians in each scan’s own intensity units. Neither scan identifies the writing face.',18,secondary)
    put('</g></svg>')
    return '\n'.join(out)+'\n'


if __name__ == '__main__':
    if len(sys.argv)!=3:
        raise SystemExit(__doc__)
    result=draw(Path(sys.argv[1])/'followup')
    require(len(result.encode('utf-8'))<180000, 'SVG too large')
    Path(sys.argv[2]).write_text(result, encoding='utf-8')
