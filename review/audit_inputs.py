"""Audit masks, registered CT profiles and annotation geometry for each public cube."""
import argparse
import csv
import json
from pathlib import Path
import resource

import numpy as np
from scipy.ndimage import map_coordinates

from audit_paths import INDEX, ROOT, group, verify, load_ct, load_fiber_target, REVIEW


def clipped_edges(a, b, lo, hi):
    # Parametric slab intersection. Endpoints and vector are in local ZYX.
    vec = b - a
    fixed = vec == 0
    divisor = np.where(fixed, 1., vec)
    t1, t2 = (lo - a) / divisor, (hi - a) / divisor
    inside = np.all(~fixed | ((a >= lo) & (a <= hi)), axis=1)
    start = np.maximum(0., np.max(np.where(fixed, -np.inf, np.minimum(t1, t2)), axis=1))
    stop = np.minimum(1., np.min(np.where(fixed, np.inf, np.maximum(t1, t2)), axis=1))
    length = np.linalg.norm(vec, axis=1) * np.maximum(0., stop-start) * inside
    return length, start, stop


def profiles(a, b, mask, ct, window, count=8192):
    # Equally spaced quantiles of the total interior edge length.
    weight, start, stop = clipped_edges(a, b, 6, mask.shape[0]-7)
    edges = np.cumsum(weight)
    split = (np.arange(count)+.5) * edges[-1] / count
    j = np.searchsorted(edges, split, side='right')
    t = stop[j] - ((edges[j]-split) / weight[j]) * (stop[j]-start[j])
    delta = b[j]-a[j]
    p = a[j] + delta*t[:, None]
    axis = delta / np.linalg.norm(delta, axis=1)[:, None]
    u = np.cross(axis, np.eye(3)[np.argmin(abs(axis), axis=1)])
    u /= np.linalg.norm(u, axis=1)[:,None]
    v = np.cross(axis, u)
    theta = np.arange(16)[:,None] * np.pi/8
    rays = u[:,None] * np.cos(theta) + v[:,None] * np.sin(theta)
    radii = np.array([1,2,3,4,6])[:, None, None]
    offset = rays[:, None] * radii
    grid = np.moveaxis(p[:,None,None] + offset, -1, 0)
    def lookup(vol, coords):
        return map_coordinates(vol, coords, output=np.float64, order=1, mode='nearest', prefilter=False)
    res = {}
    intensity = float(window[1]-window[0])
    for tag, volume in [('mask', mask.view('u1')), ('ct', ct)]:
        value = lookup(volume, p.T)
        ring = lookup(volume, grid)
        contrast = value-ring[:,-1].mean(1)
        if tag == 'ct':
            res['ct_center'] = value.mean()
            res['ct_contrast'] = contrast.mean() / intensity
            res['ct_positive'] = np.mean(contrast>0)
        else:
            res['mask_center'] = value.mean()
            res['mask2'] = ring[:,1].mean()
            res['mask4'] = ring[:,3].mean()
            res['mask6'] = ring[:,4].mean()
        weights = ring[:,:-1]
        if tag == 'ct':
            weights = np.maximum(0, weights-np.median(ring[:,-1], axis=1)[:,None,None])
        w = weights[:,:,:,None] * radii[:-1]
        center = (offset[:,:-1] * w).sum((1,2)) / np.maximum(1., w.sum((1,2)))
        on = mask[tuple(np.rint(p).astype(int).T)]
        err = np.linalg.norm(center, axis=1)
        res[tag+'_shift'] = np.median(err[on])
        res[tag+'_shift_gt2'] = np.mean(err[on] > 2)
        res[tag+'_bias'] = np.linalg.norm(center[on].mean(0))
        if tag == 'mask':
            mvec = center
        else:
            res['centroid_diff'] = np.median(np.linalg.norm(center[on]-mvec[on], axis=1))
    return res


def assess(name, gt_root, ct_root):
    cube = gt_root / 'data' / ('fibers_'+name)
    for f, sha in INDEX[name]['inputs'].items():
        verify(cube/f, sha)
    gt, mask, meta = load_fiber_target(cube)
    ct = load_ct(ct_root, name)
    side = mask.shape[0]
    window = np.percentile(ct[::4,::4,::4], [5,95])
    card = json.loads((ROOT / 'scores' / 'repair' / ('fibers_'+name+'.json')).read_text())
    base = card['floors']['floor_connected_components']
    row = dict(cube=name, cohort=group(name), side=side, fibers=len(gt.fibers),
               mask_rate=mask.mean(), coverage=base['coverage'], precision=base['precision'],
               cc_erl=base['erl'], ct5=window[0], ct95=window[1],
               seeds=REVIEW[name]['all_seeds']['n'])
    edges = np.concatenate([f.coords[f.edges] for f in gt.fibers if len(f.edges)])
    a,b = edges[:,0],edges[:,1]
    edge_ids = np.repeat(np.arange(len(gt.fibers)), [len(f.edges) for f in gt.fibers])
    pts = np.concatenate([f.coords for f in gt.fibers])
    outside = np.min(np.minimum(pts, side-1-pts), axis=1)<0
    node_ids = np.repeat(np.arange(len(gt.fibers)), [len(f.coords) for f in gt.fibers])
    censored = np.bincount(node_ids[outside], minlength=len(gt.fibers))>0
    clipped, start, stop = clipped_edges(a,b,0.,side-1)
    lengths = np.linalg.norm(b-a, axis=1)
    valid = clipped>0
    fiber_lengths = np.bincount(edge_ids, weights=clipped, minlength=len(gt.fibers))
    major = np.argmax(abs(b-a), axis=1)
    row.update(annot_density=1e6*clipped.sum()/mask.size,
               nodes_out=outside.mean(), fibers_out=censored.mean(),
               arc_out=1-clipped.sum()/lengths.sum(), median_edge=np.median(lengths[valid]),
               edge90=np.percentile(lengths[valid],90),
               median_fiber=np.median(fiber_lengths[fiber_lengths>0]),
               short_fiber=np.mean(fiber_lengths<50),
               z_weight=clipped[major==0].sum()/clipped.sum(),
               y_weight=clipped[major==1].sum()/clipped.sum(),
               x_weight=clipped[major==2].sum()/clipped.sum(),
               z_abs=np.average(abs(b[valid,0]-a[valid,0])/lengths[valid], weights=clipped[valid]),
               boundary=np.count_nonzero((start>0)|(stop<1))/len(a))
    row.update(profiles(a, b, mask, ct, window))
    return {k:round(float(v),6) if isinstance(v, (float,np.floating)) else v for k,v in row.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gt', type=Path)
    parser.add_argument('ct', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    with args.out.open('x', newline='') as output:
        for i,n in enumerate(sorted(INDEX)):
            row=assess(n,args.gt,args.ct)
            if i==0:
                writer=csv.DictWriter(output,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
            output.flush()
            print(n, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    main()
