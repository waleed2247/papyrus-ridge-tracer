"""Return a conservative sample mask for every GP mesh in native XYZ voxels.

The exclusion is symmetric. Reject points at or within 0.25 mm of any
other segment vertex. This is a guard against repeat sampling and also
excludes some distinct nearby sheets. It does not establish sheet identity.
"""
from pathlib import Path
import csv
import numpy as np
from scipy.spatial import cKDTree
from read_gp import load, ROOT, SITES

RADIUS_VOX = 250. / 7.91

def distinct(arrays, radius_vox=RADIUS_VOX):
    """One bool array per segment. Valid means finite XYZ and safely separated."""
    valid = [np.isfinite(a).all(axis=-1) & (a >= 0).all(axis=-1) for a in arrays]
    points = [a[m].astype(np.float64) for a, m in zip(arrays,valid)]
    keep = [np.ones(len(p),dtype=bool) for p in points]
    for j,ref in enumerate(points):
        if not len(ref):
            continue
        tree = cKDTree(ref)
        lo,hi = ref.min(axis=0)-radius_vox,ref.max(axis=0)+radius_vox
        for i,query in enumerate(points):
            if i==j:
                continue
            # Always index *all* valid vertices of the reference, including
            # points already excluded. Otherwise the opposite side survives.
            take = keep[i] & ((query >= lo) & (query <= hi)).all(axis=1)
            if take.any():
                d,_ = tree.query(query[take],distance_upper_bound=radius_vox+1e-8,workers=2)
                keep[i][take] = d > radius_vox
    masks = [v.copy() for v in valid]
    for mask,flags in zip(masks,keep):
        mask[mask] = flags
    return masks

def write_masks(folder, dest):
    dest=Path(dest)
    dest.mkdir(parents=True)
    folder=Path(folder)
    arrays=[load(s,folder) for s in SITES]
    masks=distinct(arrays)
    rows=[]
    for s,a,m in zip(SITES,arrays,masks):
        (dest/s).mkdir()
        np.save(dest/s/'keep.npy',m)
        n=int(np.isfinite(a).all(axis=-1).sum())
        rows.append([s,n,n-int(m.sum()),int(m.sum())])
    with (dest/'counts.csv').open('w') as f:
        table=csv.writer(f,lineterminator='\n')
        table.writerow(['segment','valid','excluded','retained'])
        table.writerows(rows)
    print('all', np.array([r[1:] for r in rows]).sum(axis=0))

if __name__=='__main__':
    import sys
    write_masks(*sys.argv[1:])
