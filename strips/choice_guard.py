"""Audit four-block agreement on the seed row. See CHOICE_GUARD.md."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from ablation import pairs
from choice_report import key, MODES, results
from patch_study import BAND, SIDE, TILES, load_ct, march, mesh, score, tasks
from patch_summary import SOURCE
from transfer_patches import sources

BASE = MODES[0]


def pilot_residuals(field, band):
    """Like choose.band_error, retaining 224 absolute errors before averaging."""
    if band.shape != (BAND, SIDE):
        raise ValueError("wrong band shape")
    y = band[0].copy()
    across = np.arange(SIDE)
    for j in range(BAND-1):
        i = np.minimum(y.astype(int), 510)
        f = y-i
        v = field[j]
        step = y + (1-f)*v[across,i] + f*v[across,i+1]
        y = np.clip(gaussian_filter1d(step.astype("f4"), 1.), 0, 511)
    return abs(y-band[-1])


def choose_guarded(residuals):
    """Only the supplied band's last-row residuals enter this decision."""
    if set(residuals) != set(MODES):
        raise ValueError("expected all four methods")
    for r in residuals.values():
        if r.shape != (SIDE,) or not np.isfinite(r).all() or (r < 0).any():
            raise ValueError("invalid absolute errors")
    winner = min(MODES, key=lambda k: residuals[k].mean(dtype=float))
    diff = residuals[BASE].astype(float) - residuals[winner]
    gain = diff.reshape(4, SIDE//4).mean(axis=1)
    return winner, winner if (gain > 0).all() else BASE, gain


def evaluate(field, band, axis, target, visible, competitor, others, ref):
    surface = march(field, band, np.zeros((3,SIDE,SIDE)), np.zeros((SIDE,SIDE)))[:1]
    if axis == "x":
        surface = surface.transpose(0,2,1)
    metrics, hits = score(surface, target, others, visible, axis)
    recorded = dict(visible=int(visible.sum()), **metrics["ct_only"])
    if any(str(v) != ref[k] for k,v in recorded.items()):
        raise ValueError(f"unmatched grid result {recorded} != {ref}")
    gap = abs(competitor-target)
    close = visible & (gap >= 12) & (gap <= 15)
    first = (slice(BAND,BAND+50), slice(None))
    if axis == "x":
        first = first[::-1]
    return dict(close_n=int(close.sum()), close_hits=int((hits[0]&close).sum()),
                first_n=int(visible[first].sum()), first_hits=int(hits[0][first].sum()))


def run(args):
    name, sha, cache, mesh_dir = args
    pilots, grid = results()
    expected = {key(r):r for r in pilots}
    values, labels, _, digest = mesh(mesh_dir/(name+".npz"))
    if digest != sha:
        raise ValueError("mesh digest mismatch")
    ct = load_ct(cache, name)
    rows = []
    for z in TILES:
        for x in TILES:
            trials = list(tasks(values, labels, z, x, Counter()))
            if not trials:
                continue
            tile = ct[z:z+SIDE,:,x:x+SIDE]
            errors, extra = {}, {}
            for broad in (False,True):
                for axis, slope, field in pairs(tile,broad):
                    method = ("wide" if broad else "narrow")+"_"+slope
                    for w,d,target,visible,comp,others in trials:
                        if d != axis:
                            continue
                        band = (target if axis=="z" else target.T)[:BAND].copy()
                        k = (name,str(z),str(x),axis,str(w))
                        r = pilot_residuals(field,band)
                        if round(float(r.mean(dtype=float)),7) != float(expected[k][method]):
                            raise ValueError(f"unmatched pilot {k} {method}")
                        errors.setdefault(k,{})[method] = r
                        if method in (BASE,expected[k]["selected"]):
                            extra.setdefault(k,{})[method] = evaluate(
                                field,band,axis,target,visible,comp,others,grid[k][method])
                    del field
            for k,e in errors.items():
                winner, choice, gain = choose_guarded(e)
                if winner != expected[k]["selected"]:
                    raise ValueError("pilot selection mismatch")
                a,b = extra[k][BASE], extra[k][winner]
                if any(a[m]!=b[m] for m in ("close_n","first_n")):
                    raise ValueError("inconsistent subgroup sizes")
                rows.append(dict(cube=name,z0=str(z),x0=str(x),sheet=k[-1],axis=k[3],
                    selected=winner, guarded=choice,
                    **{f"gain{i+1}":float(v) for i,v in enumerate(gain)},
                    close_n=a["close_n"],base_close=a["close_hits"],band_close=b["close_hits"],
                    first_n=a["first_n"],base_first=a["first_hits"],band_first=b["first_hits"]))
            del trials
            print(name,z,x,len(rows),flush=True)
    return rows


def main(cache, mesh_dir, out, jobs):
    digests = dict(sources(),**{c:v[0] for c,v in SOURCE.items()})
    cases = [(c,v,cache,mesh_dir) for c,v in sorted(digests.items(),reverse=True)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for result in pool.map(run,cases) for r in result]
    expected = [key(r) for r in results()[0]]
    lookup = {key(r):r for r in rows}
    if len(rows) != len(expected) or set(lookup) != set(expected):
        raise ValueError("unmatched tasks")
    with out.open("x",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(lookup[k] for k in expected)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("cache","mesh_dir","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--jobs",type=int,default=1)
    main(**vars(p.parse_args()))
