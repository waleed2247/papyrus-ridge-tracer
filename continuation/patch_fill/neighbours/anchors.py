"""Can a larger square find a supported rim? Prints CSV, reads original grids only."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from continuation.patch_fill.neighbours.core import _measure, digest
from continuation.patch_fill.neighbours.loader import verified
from continuation.patch_fill.neighbours.markers import locate


RADII = tuple(range(15,46,3))
FIELDS = ['place','winding','row','column','first_radius','rim_size','weak_neighbour',
          'not_bracketed','below_30um','any_failure','min_gap_um','outcome'] + [
          f'weak_r{radius}' for radius in RADII]


def _first(mesh, row, column):
    """Return a log of target checks and just the first supported rim."""
    log = {}
    h,w = mesh.valid.shape
    for r in RADII:
        key = f'weak_r{r}'
        if row<r or column<r or row+r>=h or column+r>=w:
            log[key] = 'edge'
            continue
        sl = np.s_[row-r:row+r+1, column-r:column+r+1]
        if not mesh.valid[sl].all():
            log[key] = 'incomplete'
            continue
        rim = np.ones((2*r+1,2*r+1), dtype=bool)
        rim[4:-4,4:-4] = False
        log[key] = int((~mesh.trusted[sl][rim]).sum())
        if log[key] == 0:
            points = mesh.xyz[sl][rim]
            log.update(first_radius=r, rim_size=len(points))
            return log, points
    log['outcome'] = 'no_target_rim'
    return log, None


def _support(points, previous, following):
    """Use both whole source meshes. No crop or candidate interpolation."""
    gaps, supported, opposed = _measure(points, previous, following, 2.399,
                                       host_diagonal=True)
    close = (gaps < 30).any(axis=-1)
    failed = ~supported | ~opposed | close | ~np.isfinite(gaps).all(axis=-1)
    least = gaps.min()
    return dict(weak_neighbour=int((~supported).sum()), not_bracketed=int((~opposed).sum()),
                below_30um=int(close.sum()), any_failure=int(failed.sum()),
                min_gap_um=round(float(least),5) if np.isfinite(least) else None,
                outcome='neighbour_hold' if failed.any() else 'supported_rim')


def evaluate(root):
    root = Path(root)
    rows = [r for r in locate(root) if r.eligible]
    if len(rows)!=104 or len({(r.winding,r.row,r.column) for r in rows})!=104:
        raise ValueError('Expected all 104 distinct eligible centres')
    results, checks = {}, {}
    for n in (69,70,71):
        mesh = verified(root / 'segments' / f'w{n:03}')
        for m in rows:
            if m.winding!=n:
                continue
            i,j = m.row,m.column
            if digest(mesh.xyz[i-15:i+16,j-15:j+16]) != m.window_sha256:
                raise ValueError('Unexpected centre or winding')
            log, points = _first(mesh,i,j)
            if log['weak_r15'] != m.weak_rim_points:
                raise ValueError('Original rim mismatch')
            results[m.place] = dict(place=m.place, winding=n, row=i,column=j, **log)
            if points is not None:
                checks.setdefault(n,[]).append((m.place,points))
        del mesh
    print(f'{len(rows)} windows, {sum(map(len,checks.values()))} first supported target rims',
          file=sys.stderr, flush=True)
    for n,pairs in checks.items():
        a,b = (verified(root / 'segments' / f'w{k:03}') for k in (n-1,n+1))
        for place,points in pairs:
            results[place].update(_support(points,a,b))
        del a,b
    return [results[m.place] for m in rows]


if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('pack_root',type=Path)
    records = evaluate(arg.parse_args().pack_root)
    out = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator='\n')
    out.writeheader()
    out.writerows(records)
