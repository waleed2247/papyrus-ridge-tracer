"""Run a read-only comparison and write new review files, never a segmentation."""
import argparse
import csv
import json
from pathlib import Path

from . import load_grid, review
from .core import digest
from .viewer import render
from .loader import MANIFEST, verified

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / 'trials' / 'PHerc139-six'


def six(segments):
    with (EVIDENCE / 'outcomes.csv').open(encoding='utf8', newline='') as f:
        sites = list(csv.DictReader(f))
    if [r['site'] for r in sites] != list('123456'):
        raise ValueError('Expected all six archived sites in order')
    for n in (70,71):
        meshes = [verified(segments / f'w{k:03}') for k in (n,n-1,n+1)]
        for row in sites:
            if row['winding'] != f'w{n:03}':
                continue
            idx = row['site']
            # Only known coordinates, no CT preferences or reviews enter the algorithm.
            v = review(*meshes,(int(row['row']),int(row['column'])))
            if (v.report['window_sha256'] != MANIFEST['native_windows'][idx]
                    or v.report.get('sampled_sha256') != row['sampled_input_sha256']
                    or 'ridge' not in v.previews
                    or digest(v.previews['ridge'][::3,::3]) != row['proposal_sha256']):
                raise ValueError(f'Archive mismatch on site {idx}')
            yield int(idx),v
        del meshes


def voluta(turns139,turns1667):
    for name, base, n, r, c in [
            ('PHerc0139',turns139,64,85,477),
            ('PHerc1667',turns1667,16,271,158),
            ('PHerc1667',turns1667,26,439,182),
            ('PHerc1667',turns1667,34,477,106),
            ('PHerc1667',turns1667,36,304,190)]:
        grids = [verified(base / f'{name}_t{k:03}') for k in (n,n-1,n+1)]
        yield f't{n:03}', review(*grids,(r,c))
        del grids


def save(out, records, sources):
    loc = out.resolve()
    if (out.exists() or out.is_symlink() or
            any(loc.is_relative_to(p.resolve()) for p in sources)):
        raise ValueError('Use a new directory outside the input trees')
    entries = []
    for site,v in records:
        item = dict(v.report,site=site,original_xyz=v.original.tolist(),
                    alternatives_xyz={k:q.tolist() for k,q in v.previews.items()})
        entries.append(item)
        print(site, v.report['decision'], *v.report['reasons'])
    if not entries:
        raise ValueError('No sites')
    summary = [{k:v for k,v in e.items() if k not in ('original_xyz','alternatives_xyz')}
               for e in entries]
    data = [('review.html',render(entries)),
            ('report.json',json.dumps(summary,indent=2,allow_nan=False)+'\n'),
            ('diagnostics.json',json.dumps(entries,allow_nan=False,separators=(',',':'))+'\n')]
    loc.mkdir(parents=True, exist_ok=False)
    for name, text in data:
        with (loc / name).open('x',encoding='utf8') as f:
            f.write(text)
    print('Inspect',loc / 'review.html')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd',required=True)
    s = commands.add_parser('six',help='Replay the six known spiral-fit-repair v1.3 sites')
    s.add_argument('segments',type=Path)
    v = commands.add_parser('voluta',help='Replay the five VOLUTA development sites')
    v.add_argument('turns139',type=Path)
    v.add_argument('turns1667',type=Path)
    one = commands.add_parser('one',help='Inspect a site on three adjacent native grids')
    for name in ('target','inner','outer'):
        one.add_argument(name,type=Path)
    one.add_argument('--center',type=int,nargs=2,required=True,metavar=('ROW','COLUMN'))
    one.add_argument('--tear',action='store_true',help='Known tear or cut. Suppresses proposals.')
    for cmd in (s,v,one):
        cmd.add_argument('--out',type=Path,required=True)
    a = parser.parse_args()
    if a.cmd=='six':
        save(a.out, six(a.segments), [a.segments])
    elif a.cmd=='voluta':
        save(a.out, voluta(a.turns139,a.turns1667),[a.turns139,a.turns1667])
    else:
        paths = (a.target,a.inner,a.outer)
        grids = [load_grid(p) for p in paths]
        save(a.out, [(1, review(*grids,tuple(a.center),tear=a.tear))], paths)


if __name__ == '__main__':
    main()
