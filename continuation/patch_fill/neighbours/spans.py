"""Nominate short endpoint strips for raw CT inspection. Never fit or edit."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from continuation.patch_fill.neighbours.core import _measure, digest
from continuation.patch_fill.neighbours.loader import verified
from continuation.patch_fill.neighbours.markers import locate
from continuation.patch_fill.neighbours.session import _RowIndex


SIDES = (('left', -1), ('right', 1))
FIELDS = ['place','winding','row','column','x','y','z'] + [
    side+'_'+k for side,_ in SIDES
    for k in ('offset','row','column','x','y','z')] + [
    'pair_available','reason','whole_mesh_check','decision']


def _options(valid, trusted):
    """A candidate end covers all ten native target positions."""
    if valid.shape != (5,61) or trusted.shape != (5,61):
        raise ValueError('Expected five rows and 61 columns')
    ok = (valid & trusted).all(axis=0)
    for side,sign in SIDES:
        for d in range(4,30):
            cols = [30+sign*d,30+sign*(d+1)]
            if ok[cols].all():
                yield side,d,cols


def _measure_points(points, previous, following, *, verify=False):
    pad = 500 / 2.399
    lo = np.nextafter(float(points[:,2].min()) - pad, -np.inf)
    hi = np.nextafter(float(points[:,2].max()) + pad, np.inf)
    values = _measure(points, previous.crop(lo,hi), following.crop(lo,hi),
                      2.399, host_diagonal=True)
    if verify:
        full = _measure(points, previous.grid, following.grid, 2.399, host_diagonal=True)
        if not all(np.array_equal(a,b) for a,b in zip(values,full)):
            raise ValueError('Whole and cropped neighbour queries disagree')
    gaps, support, oppose = values
    return support & oppose & np.isfinite(gaps).all(axis=1) & (gaps >= 30).all(axis=1)


def _nominate(xyz, valid, trusted, row, col, previous, following, *, verify=False):
    options = list(_options(valid,trusted))
    wanted = np.zeros((5,61),dtype=bool)
    for _,_,cols in options:
        wanted[:,cols] = True
    good = np.zeros_like(wanted)
    if wanted.any():
        good[wanted] = _measure_points(xyz[wanted],previous,following,verify=verify)
    ends = {}
    out = dict(whole_mesh_check=bool(verify and wanted.any()), decision='HOLD')
    for side,d,cols in options:
        if side not in ends and good[:,cols].all():
            ends[side] = cols
            out.update({side+'_offset':d,side+'_row':row,side+'_column':col+cols[0]-30})
            out.update({side+'_'+axis:float(q) for axis,q in zip('xyz',xyz[2,cols[0]])})
    if len(ends)==2:
        span = valid[:,ends['left'][1]:ends['right'][1]+1]
        reason = 'inspect_in_ct' if span.all() else 'missing_xyz_in_span'
    elif ends:
        reason = next(iter(ends)) + '_only'
    else:
        reason = 'neither'
    return dict(out,pair_available=reason=='inspect_in_ct',reason=reason)


def evaluate(pack_root):
    root = Path(pack_root)
    rows = [r for r in locate(root) if r.eligible]
    if len(rows)!=104 or len({(r.winding,r.row,r.column) for r in rows})!=104:
        raise ValueError('Unexpected marker set')
    results = {}
    for turn in (69,70,71):
        target = verified(root/'segments'/f'w{turn:03}')
        previous,following = (_RowIndex(verified(root/'segments'/f'w{k:03}'))
                              for k in (turn-1,turn+1))
        checked = set()
        for m in rows:
            if m.winding!=turn:
                continue
            i,j = m.row,m.column
            if digest(target.xyz[i-15:i+16,j-15:j+16])!=m.window_sha256:
                raise ValueError('Marker window changed')
            if i<2 or j<30 or i+2>=len(target.xyz) or j+30>=target.xyz.shape[1]:
                raise ValueError('Span falls outside the pinned pack')
            sl = np.s_[i-2:i+3,j-30:j+31]
            def inspect(verify):
                return _nominate(target.xyz[sl],target.valid[sl],target.trusted[sl],
                                 i,j,previous,following,verify=verify)
            rec = inspect(False)
            # Check the first queried example of each outcome per winding.
            if rec['reason'] not in checked and any(_options(target.valid[sl],target.trusted[sl])):
                rec = inspect(True)
                checked.add(rec['reason'])
                print('Verified',m.place,turn,rec['reason'],file=sys.stderr,flush=True)
            x,y,z = map(float,target.xyz[i,j])
            results[m.place] = dict(place=m.place,winding=turn,row=i,column=j,
                                    x=x,y=y,z=z,**rec)
        del target,previous,following
    return [results[m.place] for m in rows]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack_root',type=Path)
    rows = evaluate(parser.parse_args().pack_root)
    w = csv.DictWriter(sys.stdout,fieldnames=FIELDS,lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
