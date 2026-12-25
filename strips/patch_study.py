"""S5 local surface propagation on a fixed grid. See PATCHES.md."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "review"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_ct import load_ct
from wide import wide_fields

CUBES = ("s5_06994_00994_04994_512", "s5_07994_01994_05494_512")
TILES = (32, 256)
MODES = ("ct_only", "straight", "refined", "reflected")
SIDE, BAND = 224, 24


def mesh(path):
    """Project each triangle to ZX. Fold ambiguity is recorded per winding."""
    with np.load(path, allow_pickle=False) as data:
        tri, ids, origin = (data[k] for k in ("triangles_zyx", "winding", "origin_zyx"))
    h = hashlib.sha256()
    for a in (tri, ids, origin):
        h.update(np.ascontiguousarray(a))
    labels, index = np.unique(ids, return_inverse=True)
    low = np.full((len(labels), 512, 512), np.inf, dtype="f4")
    high = np.full_like(low, -np.inf)
    for ident, abc in zip(index, tri.astype(float)):
        a, b, c = abc
        u, v = b-a, c-a
        det = u[0]*v[2] - u[2]*v[0]
        if abs(det) < 1e-8:
            continue
        i, _, j = np.maximum(0, np.ceil(abc.min(0)-1e-6)).astype(int)
        k, _, l = np.minimum(511, np.floor(abc.max(0)+1e-6)).astype(int)
        if i > k or j > l:
            continue
        z = np.arange(i, k+1)[:, None] - a[0]
        x = np.arange(j, l+1) - a[2]
        s, t = (z*v[2] - x*v[0])/det, (x*u[0] - z*u[2])/det
        valid = (s >= -1e-7) & (t >= -1e-7) & (s+t <= 1+1e-7)
        depth = a[1]+s*u[1]+t*v[1]
        valid &= (depth >= 0) & (depth <= 511)
        lo, hi = low[ident, i:k+1, j:l+1], high[ident, i:k+1, j:l+1]
        np.minimum(lo, depth, out=lo, where=valid)
        np.maximum(hi, depth, out=hi, where=valid)
    low[(high-low) > .05] = np.inf
    return low, labels, origin, h.hexdigest()


def tasks(values, labels, z0, x0, counts):
    a = values[:, z0:z0+SIDE, x0:x0+SIDE]
    for i, winding in enumerate(labels):
        target = a[i]
        if not np.isfinite(target).all():
            counts["missing_or_folded"] += 2
            continue
        if target.min() < 5 or target.max() > 506:
            counts["margin"] += 2
            continue
        if any(np.abs(np.diff(target, axis=j)).max() > 2 for j in (0,1)):
            counts["steep"] += 2
            continue
        others = a[np.arange(len(labels)) != i]
        diff = abs(others-target)
        comp = np.take_along_axis(others, diff.argmin(0)[None], axis=0)[0]
        gap = abs(comp-target)
        visible = (gap>=10) & (gap<=36)
        for axis in ("z", "x"):
            good = visible.copy()
            (good if axis=="z" else good.T)[:BAND] = False
            if good.sum() < .5*(SIDE-BAND)*SIDE:
                counts["too_few_competitors"] += 1
                continue
            counts["eligible"] += 1
            yield int(winding), axis, target, good, comp, others


def fields(tile):
    """Each output is [marching row, transverse coordinate, local Y]."""
    gy = gaussian_filter(tile, 1.2, order=(0,1,0), output=np.float32)
    den = gy**2
    gaussian_filter(den, 2.5, output=den)
    den += 1
    for axis, deriv in (("z",(1,0,0)), ("x",(0,0,1))):
        v = gaussian_filter(tile, 1.2, order=deriv, output=np.float32)
        v *= -gy
        gaussian_filter(v, 2.5, output=v)
        v /= den
        np.clip(v,-1.6,1.6,out=v)
        yield axis, v.transpose((0,2,1) if axis=="z" else (2,0,1))
        del v


def traces(options, z0, x0, axis):
    """Extract monotonically advancing pieces crossing the end of the seed band."""
    order = [0,1,2] if axis=="z" else [2,1,0]
    start = BAND-1
    for seed, options_for_seed in options.items():
        p = (options_for_seed["combined"] - np.array([z0,0,x0]))[:,order]
        if p[:,0].min() > start or p[:,0].max() < start+12:
            continue
        for direction in (1,-1):
            q = p[::direction]
            for k in np.where((q[:-1,0] <= start) & (q[1:,0] > start))[0]:
                stop = k+1
                while stop+1 < len(q) and q[stop+1,0] > q[stop,0]:
                    stop += 1
                t = q[k:stop+1]
                r = np.arange(start, min(SIDE, int(np.floor(t[-1,0]))+1))
                y, c = [np.interp(r,t[:,0],t[:,j]) for j in (1,2)]
                end = int(np.flatnonzero(np.r_[(c<0)|(c>SIDE-1),True])[0])
                if end >= 13:
                    yield seed, r[:end], y[:end], c[:end]


def guidance(start, pieces):
    """Seed band and proposed paths are the only geometric inputs."""
    grid = np.arange(SIDE)
    slope = (start[-1]-start[-12])/11.
    cross = np.gradient(start[-1])
    weight = np.zeros((SIDE,SIDE),float)
    total = np.zeros((3,SIDE,SIDE),float)
    used = []
    for seed, rows, y, c in pieces:
        anchor = np.interp(c[0],grid,start[-1])
        if abs(anchor-y[0]) > 6:
            continue
        used.append(int(seed))
        straight = (anchor + (rows-rows[0])*np.interp(c[0],grid,slope)
                    + (c-c[0])*np.interp(c[0],grid,cross))
        trace = anchor+y-y[0]
        proposal = np.array([straight,trace,2*straight-trace])
        offset = grid-c[:,None]
        w = np.exp(-.5*(offset/4.)**2) * (np.abs(offset)<=10)
        w[0] = 0.
        weight[rows] += w
        total[:,rows] += w[None]*proposal[:,:,None]
    target = total/np.maximum(1e-10,weight)
    return target, np.minimum(weight,1.), used


def march(field, start, target, weights):
    """Propagate one 2D surface per mode. No reference depths ahead of the band."""
    surfaces = np.zeros((len(MODES),SIDE,SIDE),dtype=np.float32)
    surfaces[:,:BAND] = start
    across = np.arange(SIDE)
    for row in range(BAND,SIDE):
        current = surfaces[:,row-1]
        i = np.minimum(current.astype(int),510)
        f = current-i
        v = field[row-1]
        future = current + (1-f)*v[across,i]+f*v[across,i+1]
        future[1:] += .18*weights[row]*np.clip(target[:,row]-future[1:],-6,6)
        surfaces[:,row] = np.clip(gaussian_filter1d(future, 1., axis=1),0,511)
    return surfaces


def score(heights, target, others, visible, axis):
    delta = abs(heights - target)
    nearest = np.full_like(delta, np.inf)
    for competitor in others:
        np.minimum(nearest, abs(heights-competitor), out=nearest)
    wrong = visible & (nearest <= 7) & (nearest+2 <= delta)
    w = wrong if axis=="z" else wrong.transpose(0,2,1)
    errors = delta if axis=="z" else delta.transpose(0,2,1)
    sustained = np.lib.stride_tricks.sliding_window_view(w,8,axis=1).all(-1).any(1)
    measures = {}
    for mode, bad, run, e in zip(MODES, wrong, sustained, errors):
        test = e[BAND:]
        measures[mode] = dict(wrong=int(bad.sum()), sustained=int(run.sum()),
                              mae=round(float(test.mean(dtype=float)),6),
                              near=int((test<=6.).sum()), end=round(float(e[-1].mean()),6))
    return measures, wrong


def export_map(out, name, winding, z0, x0, axis, origin, tile, target, comp, visible,
               heights, wrong, cues):
    rr, cc = np.ogrid[:SIDE,:SIDE]
    y = np.minimum(heights.astype(int),510)
    u = heights-y
    flat = np.rint((1-u)*tile[rr,y,cc]+u*tile[rr,y+1,cc]).astype("u1")
    dest = out / f"{name}_w{winding:03d}_z{z0:03d}_x{x0:03d}_{axis}.npz"
    with tempfile.NamedTemporaryFile(dir=out,delete=False) as f:
        np.savez_compressed(f,cube=name,winding=winding,z0=z0,x0=x0,axis=axis,
                            origin_zyx=origin,modes=MODES,target=target,heights=heights,
                            competitor=np.where(np.isfinite(comp),comp,np.nan),
                            flat=flat,visible=visible,wrong=wrong,cues=cues)
    Path(f.name).rename(dest)


def run(name, gt, cache, mesh_dir, out, nml_dir, save_maps, wide=False):
    from center_inputs import prepare
    values, labels, origin, digest = mesh(mesh_dir/(name+".npz"))
    cube, seeds, options = prepare(name,gt,cache,nml_dir)
    if not np.array_equal(seeds.origin_zyx,origin):
        raise ValueError("mesh offset mismatch")
    ct = load_ct(cache,name)
    rows, counts = [], Counter()
    for z0 in TILES:
        for x0 in TILES:
            jobs = list(tasks(values,labels,z0,x0,counts))
            if not jobs:
                continue
            tile = ct[z0:z0+SIDE,:,x0:x0+SIDE]
            for axis, field in (wide_fields if wide else fields)(tile):
                pieces = list(traces(options,z0,x0,axis))
                for winding, direction, target, visible, comp, others in jobs:
                    if direction != axis:
                        continue
                    band = (target if axis=="z" else target.T)[:BAND].copy()
                    goals, weight, used = guidance(band,pieces)
                    heights = march(field,band,goals,weight)
                    cues = np.where(weight>0,goals[1],np.nan).astype("f4")
                    if axis=="x":
                        heights, cues = heights.transpose(0,2,1), cues.T
                    if not used and np.any(heights != heights[0]):
                        raise ValueError("unexpected effect without coverage")
                    measures, wrong = score(heights,target,others,visible,axis)
                    if save_maps:
                        export_map(out,name,winding,z0,x0,axis,origin,tile,target,comp,
                                   visible,heights,wrong,cues)
                    rows.append(dict(winding=winding,z0=z0,x0=x0,axis=axis,eligible=len(pieces),
                                     used=used,placements=int((weight>0).sum()),
                                     visible=int(visible.sum()),metrics=measures))
                del field
                print(name,z0,x0,axis,len(rows),flush=True)
            del jobs
    doc = dict(cube=name,mesh_sha256=digest,attempts=dict(counts),paths=len(options),tasks=rows)
    if wide:
        doc["estimator"] = "wide"
    with (out/(name+".json")).open("x") as f:
        json.dump(doc,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("gt","cache","mesh_dir","out"):
        p.add_argument(key,type=Path)
    p.add_argument("--nml-dir",type=Path)
    p.add_argument("--wide", action="store_true", help="post hoc broad tensor follow-up")
    p.add_argument("--save-maps",action="store_true")
    p.add_argument("--jobs",type=int,choices=(1,2),default=1)
    a = p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(max_workers=a.jobs) as workers:
        jobs = [workers.submit(run,n,a.gt,a.cache,a.mesh_dir,a.out,a.nml_dir,a.save_maps,a.wide)
                for n in CUBES]
        for job in jobs:
            job.result()
