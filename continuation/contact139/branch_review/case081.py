"""Reconstruct the out-of-plane offset in OneSheet case 081. Diagnostic only."""
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.distance import cdist
from transfer import check,digest,s,branch
import catalog

FIBRE = 'lt_20260903T061642538_000048.json'
FIBRE_SHA = 'f07e3dc06080e9dd5abfdc1e625056ff98c527dfbbd26696fc02df2c7a3f2e79'
REG_SHA = '07879b588bd883d45722d11a1d7fabd291938eef9e7a96da45adba8e6d749db2'
CT_SHA = '1574c667578b6604be310240a91e677fa576a063c83eb53e4d4e100839ebd1fe'


def registered(x, path):
    check(digest(path) == REG_SHA, 'wrong registration')
    meta = json.loads(path.read_text())
    tr = np.array(meta['transformation_matrix'])
    d = meta['deformation']
    check(d['kernel']=='-r','wrong deformation')
    a = np.array(d['affine'])
    u = (x-d['centre'])/d['scale']
    return (x@tr[:,:3].T+tr[:,3]+a[0]+u@a[1:]
            -(cdist(x, d['control_points'])/d['scale'])@d['weights'])


def diagnose(root):
    pts = dict(s.rows(root/'hundred.csv'))['081']
    p = (2*pts[0]+.5)[::-1]
    check(digest(root/FIBRE)==FIBRE_SHA,'wrong fibre')
    xyz = np.array(json.loads((root/FIBRE).read_text())['line_points'])
    arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(xyz,axis=0),axis=1))]
    interp = lambda u: np.stack([np.interp(u,arc,v) for v in xyz.T],axis=-1)
    # Replay draw100's every-four-native-voxel lattice. Identify the sample by
    # the fibre point 110 coarse voxels earlier rounding to the supplied P.
    grid = np.arange(0,arc[-1],4.)
    delta = 110*9.362/2.399
    hits = grid[np.all(interp(grid-delta).round(1)==p,axis=1)]
    check(len(hits)==1,'ambiguous fibre sample')
    end = hits[0]
    sample = interp(end)
    coarse = registered(sample[None], root/'r2.json')[0]
    file = root/'PHerc0139_all_places.csv'
    check(digest(file)==catalog.PINS['0139'],'wrong catalogue')
    with file.open() as f:
        marks = {r['mark']:np.array([float(r[k+'_9um']) for k in 'xyz'])
                 for r in csv.DictReader(f) if r['place']=='1753'}
    a,b = [marks[m] for m in branch.NAMES]
    n = (a-b)/np.linalg.norm(a-b)
    across = [abs((coarse-m)@n)*9.362 for m in (a,b)]
    flat = np.linalg.norm(coarse-b-((coarse-b)@n)*n)*9.362
    check(across[1]<=3*9.362 and across[0]>=7*9.362 and flat<=24*9.362,'key mismatch')
    o,basis,uv=s.frame(pts)
    def offset(u):
        return (((interp(u)[...,::-1]-.5)/2-o)@basis.T-s.ZERO)*s.PITCH
    distance = np.linspace(0,110*9.362,2001)
    xyz_rel = offset(end-delta+distance/2.399)
    outer = max(branch.OFFSETS)*s.PITCH
    slab = s.ZERO[2]*s.PITCH
    # The slab boundary is the last sampled plane centre, before smoothing.
    def first(limit):
        return float(distance[np.flatnonzero(abs(xyz_rel[:,2])>limit)[0]])
    stats = dict(fibre_sample_xyz=sample.tolist(), registered_axis_um=across,
                 registered_in_plane_um=flat, sample_out_of_plane_um=float(xyz_rel[-1,2]),
                 outer_walk_um=outer, slab_half_width_um=slab, first_past_walks_um=first(outer),
                 first_past_slab_um=first(slab))
    return stats, distance, xyz_rel


if __name__=='__main__':
    print(json.dumps(diagnose(Path(sys.argv[1]))[0],indent=2))
