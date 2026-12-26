"""Show PHerc139 track support on the 52 handoff patches. Uses OneSheet's existing caches.

python track_overlay.py /path/to/onesheet /path/to/handoff /new/output
Run from OneSheet's environment. No network, track solving or writes to the inputs.
"""
import argparse
from collections import Counter, defaultdict
import re
import csv
from hashlib import sha256
from pathlib import Path
from types import ModuleType

import numpy as np
from scipy.spatial import cKDTree
import tifffile


# Hash the grid values so TIFF compression or metadata can differ.
# The last digest in each pair checks the published patches.csv, including seen.
PINS = {
    '3500_5350': ('004e091aa630d896c0f424d8d0d4117e41688d622bb087456b3010d97453d198',
                  '9bee0e9769599684a4501c347e910b540a1767b4c5eccac07643ebab03d0a469'),
    '4760_6660': ('f4fdf9a8be47d1c803a7084b6161da822355cde7aeea279f818f06d51dd7a03b',
                  'bd6f928ac2fac42bb5d71a9ceced24fd3318e61a34f84cbb7fcceb62fac8fc0f'),
    '5780_7610': ('cad161b4f1cd7fef7abe988d43b1cb082f833ebe9872b51e3c5d250d9560da6f',
                  '98a2314bbe9d33f027d7f35bda56920d89d11641de6941e3a4769485c81d6c0f'),
}
FIELDS = ['patch', 'row', 'col', 'state', 'vote', 'majority']


def upstream(path):
    # Load only the verified OneSheet functions. A local edit to main() to
    # write the extra seen column has no effect on this check.
    source = path.read_bytes().replace(b'\r\n', b'\n').partition(b'def main():')[0]
    if sha256(source).hexdigest() != '2f20b2457bb8576f4642574d77f7622b1cae48eaa224bb6ade3921cb712812fe':
        raise ValueError('Expected link_windings.py from OneSheet v0.20.0')
    link = ModuleType('link_windings')
    exec(compile(source, str(path), 'exec'), vars(link))
    return link


def inputs(folder, table):
    h = sha256()
    for f in sorted((folder/'patches').glob('*/*.tif')):
        h.update((f.parent.name+'/'+f.name+'\n').encode())
        grid = tifffile.imread(f)
        if grid.dtype.kind != 'f' or grid.itemsize != 4:
            raise ValueError(f'Expected float32 at {f}')
        h.update(str(grid.shape).encode())
        h.update(grid.astype('<f4').tobytes())
    raw = table.read_bytes().replace(b'\r\n', b'\n')
    if (h.hexdigest(), sha256(raw).hexdigest()) != PINS.get(folder.name):
        raise ValueError(f'Check the original grids and published seen table for {folder}')
    return list(csv.DictReader(raw.decode().splitlines()))


class Capture:
    """Record the exact query result used by OneSheet, including any tied neighbors."""
    def __init__(self, tracks):
        self.tree = cKDTree(tracks)

    def query(self, *args, **kwargs):
        self.result = self.tree.query(*args, **kwargs)
        return self.result


def replay(link, folder, axis):
    tracks, number, sense = link.tracks(folder/'windings')
    low, high = int(tracks[:, 0].min()), int(tracks[:, 0].max()) + 1
    patches = sorted(f.parent for f in (folder/'patches').glob('*/meta.json'))
    grids, indices = [], []
    for i, p in enumerate(patches):
        grid = np.stack([tifffile.imread(p/(k+'.tif')) for k in 'zyx'], -1)
        valid = (grid > 0).all(-1)
        inside = (grid[..., 0] >= low) & (grid[..., 0] < high)
        if (inside & ~valid).any():
            raise ValueError('Unexpected invalid point in track height range')
        grids.append(grid[inside].astype('f4'))
        indices.extend((i, int(r), int(c), inside[r,c]) for r,c in zip(*np.where(valid)))
    points = np.concatenate(grids)
    owner = np.repeat(np.arange(len(patches)), [len(p) for p in grids])
    angle, _ = link.Axis(axis).polar(points)
    tree = Capture(tracks)
    win, share, seen, middle = link.number_patches(
        points, owner, angle, len(patches), tree, number, sense)
    d, nearest = tree.result
    hit = np.isfinite(d)
    # Put each hit on the branch of the full patch, as in number_patches.
    delta = angle[hit] - link.near(angle[hit], middle[owner[hit]])
    votes = number[nearest[hit]] + sense * np.rint(delta / link.TURN).astype(int)
    data, counts = [], [Counter() for _ in patches]
    j = k = 0
    for i, r, c, inside in indices:
        state, vote = 'outside', ''
        if inside:
            state = 'miss'
            if hit[j]:
                vote = int(votes[k])
                state = 'agree' if vote == win[i] else 'dissent'
                counts[i][vote] += 1
                k += 1
            j += 1
        data.append((patches[i].name, r, c, state, vote, int(win[i]) if seen[i] else ''))
    if (j,k) != (len(d),len(votes)):
        raise ValueError('Vertex count mismatch')
    summary = []
    for i, p in enumerate(patches):
        hist = counts[i]
        top = min(hist, key=lambda v: (-hist[v], v), default=0)
        n = hist.total()
        ratio = hist[top] / n if n else 0.0
        if (top, n, ratio) != (win[i], seen[i], share[i]):
            raise ValueError(f'Vote reconstruction mismatch for {p.name}')
        summary.append((p.name, float(np.round(ratio,4)), top, int(n>=30 and ratio>=.95), n))
    return data, summary


def checked(link, folder, table, axis):
    expected = inputs(folder, table)
    rows, summary = replay(link, folder, axis or folder/'axis.json')
    published = [(x['patch'], float(x['agree']), int(x['winding']), int(x['used']),
                  int(x['seen'])) for x in expected]
    if summary != published:
        raise ValueError(f'Seen, winding, agreement or decision mismatch in {folder}')
    return rows



def labels(path):
    raw = path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest() != '33ee8c23e268826e4569f22bb8dc1e9cbedd9308440e7f9ef968e246d88cfca9':
        raise ValueError('Expected OneSheet results/extension-changed.csv at dd5ddaa')
    return {r['patch']:r for r in csv.DictReader(raw.decode().splitlines())}


def dimensions(case):
    match = re.fullmatch(r'0139_(w\d+)__\d+_extend_side_k(40|64)_s(40|80)__(L\d+)',case)
    if not match:
        raise ValueError('Unknown case format')
    w,k,s,level = match.groups()
    return f'{w} {level} · {k} + {s}', int(k)//4, int(s)//4


def regions(items, key):
    """Count hits per region with the original patch angle convention fixed."""
    name, seed, size = dimensions(key['case'])
    y = min(v[1] for v in items)
    x = min(v[2] for v in items)
    expected = {(r,c) for r in range(y,y+size) for c in range(x,x+seed+size)}
    if len(items)!=len(expected) or {(v[1],v[2]) for v in items}!=expected:
        raise ValueError('Expected the complete stride-four handoff rectangle')
    for region in ('all','seed','growth'):
        rows = [v for v in items if region=='all' or (v[2]<x+seed)==(region=='seed')]
        votes = Counter(v[4] for v in rows if v[4]!='')
        n = votes.total()
        main = min(votes, key=lambda i:(-votes[i],i),default='')
        count = votes[main]
        yield dict(patch=key['patch'],case=key['case'],mode=key['mode'],region=region,
                   vertices=len(rows),outside=sum(v[3]=='outside' for v in rows),
                   miss=sum(v[3]=='miss' for v in rows),seen=n,coverage=round(n/len(rows),6),
                   winding=main,top=count,agreement=round(count/n,6) if n else '',
                   agree_with_patch=sum(v[3]=='agree' for v in rows),
                   used=int(n>=30 and 20*count>=19*n),sparse=int(2*n<len(rows)))


STYLE = """
body{margin:0 auto;padding:24px;max-width:1080px;background:#f2f6f8;color:#142741;
font:16px/1.45 system-ui,sans-serif}h2{scroll-margin-top:100px}h1{font-size:30px;margin-bottom:2px}h2{margin:30px 0 12px}
nav{display:flex;gap:8px;flex-wrap:wrap}a{color:#165e68}nav a{background:white;padding:5px 10px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(390px,100%),1fr));gap:15px}
article{background:white;padding:16px;border:1px solid #dae3eb;border-radius:10px}
h3{margin:0;font-size:17px;text-transform:capitalize}small{color:#4e637d}
aside{position:sticky;top:0;padding:12px 0;background:#f2f6f8;display:flex;gap:10px;flex-wrap:wrap;
border-bottom:1px solid #c2ced8;font-size:14px}svg{width:100%;display:block;margin:12px 0}
i{width:13px;height:13px;display:inline-block;margin-right:5px;vertical-align:-1px}
table{width:100%;text-align:right;border-collapse:collapse;font-size:14px}
td,th{padding:5px;border-top:1px solid #e3e9ee}th:first-child{text-align:left}
@media print{article{break-inside:avoid}aside{position:static}}
"""
COLORS = {'agree':'#00796f','dissent':'#cb431f','miss':'#c6d3e0','outside':'#344461'}
LEGEND = ['Patch majority','Other vote','No hit','Outside track Z range']


def panel(items, key, stats):
    _,seed,size = dimensions(key['case'])
    mode = key['mode'].replace('_',' ')
    tag = 'control' if key['control']=='1' else 'alternate'
    x,y = min(v[2] for v in items),min(v[1] for v in items)
    w,h = seed+size,size
    body = [f"<article><h3>{mode} · {tag}</h3><small>{key['patch']}</small>",
            f'<svg viewBox="0 0 {w*10} {h*10+17}" role="img" aria-label="Track votes by patch vertex">',
            f'<g font-size="8" text-anchor="middle" fill="#142741"><text x="{seed*5}" y="10">Start</text>',
            f'<text x="{seed*10+size*5}" y="10">Growth →</text></g>']
    for _,r,c,state,vote,_ in items:
        # A square is one sampled mesh vertex. Do not interpolate unobserved positions.
        body.append(f'<rect x="{(c-x)*10+1}" y="{(r-y)*10+16}" width="8" height="8" '
                    f'fill="{COLORS[state]}"><title>Row {r} · col {c} · {state} {vote}</title></rect>')
    body.append(f'<path d="M {seed*10} 14 v {h*10+2}" stroke="#101b36" stroke-width="1.3"/></svg>')
    body.append('<table><tr><th>Region</th><th>Hit / total</th><th>Cover</th><th>Top vote</th></tr>')
    for t,label in zip(stats, ('Patch','Start','Growth')):
        top = f"{t['top']}/{t['seen']} on {t['winding']}" if t['seen'] else '—'
        body.append(f"<tr><th>{label}</th><td>{t['seen']}/{t['vertices']}</td>"
                    f"<td>{t['coverage']:.1%}</td><td>{top}</td></tr>")
    return ''.join(body)+'</table></article>'


def render(rows, keys):
    by_patch = defaultdict(list)
    for row in rows:
        by_patch[row[0]].append(row)
    if by_patch.keys()!=keys.keys():
        raise ValueError('Patch list mismatch')
    by_case = defaultdict(list)
    totals = []
    for p,k in keys.items():
        items = by_patch[p]
        stats = list(regions(items,k))
        totals.extend(stats)
        by_case[k['case']].append(panel(items,k,stats))
    titles = [dimensions(c)[0] for c in by_case]
    nav = ''.join(f'<a href="#s{i}">{name}</a>' for i,name in enumerate(titles))
    legend = ''.join(f'<span><i style="background:{c}"></i>{s}</span>'
                     for c,s in zip(COLORS.values(),LEGEND))
    charts = ''.join(f'<h2 id="s{i}">{titles[i]} <a href="#top">↑</a></h2><main>{"".join(parts)}</main>'
                     for i,parts in enumerate(by_case.values()))
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PHerc. 139 · Track support</title><style>{STYLE}</style>
<body id="top"><h1>PHerc. 139 · Where do the tracks run out?</h1>
<p>Each square is a sampled vertex, every fourth row and column. The divider separates
the approved start from new growth. Titles give widths on the original grid.
Hover for sampled row, column and vote.</p><nav>{nav}</nav>
<p>Colors use the full patch majority. Tables find the leading vote again within each region,
keeping the patch angle convention. Coverage includes all valid samples, even outside the track
range. A missing vote alone cannot establish a sheet change.</p>
<aside>{legend}</aside>{charts}
<p>OneSheet · lattice-unroll · Papyrus Ridge · Vesuvius Challenge · CC BY-NC 4.0</p></body></html>"""
    return page,totals


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('onesheet','grids','out'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--axis', type=Path, help='override all windows with the same original axis file')
    a = cli.parse_args()
    if a.out.exists():
        cli.error('Please choose a new output directory')
    link = upstream(a.onesheet/'src/winding/link_windings.py')
    keys = labels(a.onesheet/'results/extension-changed.csv')
    rows = []
    for w in PINS:
        table = a.onesheet/'results/extension-changed'/w/'linked/patches.csv'
        rows.extend(checked(link,a.grids/w,table,a.axis))
    write_outputs(rows,keys,a.out)


def write_outputs(rows,keys,out):
    page,stats = render(rows,keys)
    out.mkdir()
    with (out/'track_votes.csv').open('x',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(FIELDS)
        writer.writerows(rows)
    with (out/'regions.csv').open('x',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=stats[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(stats)
    (out/'index.html').write_text(page,encoding='utf-8')
    print(f'Checked {len(keys)} patches and saved {len(rows)} vertices in {out}')


if __name__ == '__main__':
    main()
