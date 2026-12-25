"""CT only. Separate changing the integration scale from changing the slope estimator."""
import argparse
from collections import Counter
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from patch_study import BAND, CUBES, TILES, SIDE, load_ct, march, mesh, score, tasks
from patch_summary import SOURCE
from wide import pool


def pairs(tile, broad):
    def integrate(a):
        if broad:
            return pool(a)
        return gaussian_filter(a, 2.5, output=a)
    gy = gaussian_filter(tile, 1.2, order=(0,1,0), output=np.float32)
    yy = integrate(gy*gy)
    yy += 1.
    for axis, direction in (("z",(1,0,0)), ("x",(0,0,1))):
        order = (0,2,1) if axis=="z" else (2,0,1)
        g = gaussian_filter(tile, 1.2, order=direction, output=np.float32)
        cross = integrate(g*gy)
        regression = np.clip(-cross/yy, -1.6, 1.6)
        yield axis, "regression", regression.transpose(order)
        del regression
        angle = np.arctan2(2*cross, yy-integrate(g*g))
        np.clip(angle, -2*np.arctan(1.6), 2*np.arctan(1.6), out=angle)
        angle *= -.5
        np.tan(angle,out=angle)
        yield axis, "principal", angle.transpose(order)
        del g, angle, cross


def run(name, cache, mesh_dir):
    values, labels, origin, sha = mesh(mesh_dir/(name+".npz"))
    if SOURCE[name][0]!=sha:
        raise ValueError("mesh digest mismatch")
    ct = load_ct(cache,name)
    weights = np.zeros((SIDE,SIDE))
    goals = np.zeros((3,SIDE,SIDE))
    for z in TILES:
        for x in TILES:
            jobs = list(tasks(values,labels,z,x,Counter()))
            if not jobs:
                continue
            tile = ct[z:z+SIDE,:,x:x+SIDE]
            for broad in (False,True):
                for axis, mode, field in pairs(tile,broad):
                    for ident, direction, target, visible, _, others in jobs:
                        if axis!=direction:
                            continue
                        start = (target if axis=="z" else target.T)[:BAND].copy()
                        fit = march(field,start,goals,weights)[:1]
                        if axis=="x":
                            fit=fit.transpose(0,2,1)
                        metrics = score(fit,target,others,visible,axis)[0]["ct_only"]
                        yield dict(cube=name,z0=z,x0=x,winding=ident,axis=axis,
                                   neighborhood="wide" if broad else "narrow",slope=mode,
                                   visible=int(visible.sum()),**metrics)
                    del field
            print(name, z, x, flush=True)


def main(cache, mesh_dir, out):
    rows = [r for n in CUBES for r in run(n,cache,mesh_dir)]
    for tag, slope, file in (("narrow","regression","patches.csv"),("wide","principal","wide.csv")):
        with Path(__file__).with_name(file).open() as f:
            ref = [r for r in csv.DictReader(f) if r["method"]=="ct_only"]
        keep = [r for r in rows if r["neighborhood"]==tag and r["slope"]==slope]
        if len(keep)!=97 or len(ref)!=97:
            raise ValueError("incomplete comparison")
        keys = ("cube","z0","x0","winding","axis","visible","wrong","sustained","mae","near","end")
        for r,s in zip(keep,ref):
            if any(str(r[k])!=s[k] for k in keys):
                raise ValueError(f"failed diagonal comparison: {r} {s}")
    if len(rows)!=4*97:
        raise ValueError("incomplete grid")
    with out.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cache","mesh_dir","out"):
        p.add_argument(key,type=Path)
    main(**vars(p.parse_args()))
