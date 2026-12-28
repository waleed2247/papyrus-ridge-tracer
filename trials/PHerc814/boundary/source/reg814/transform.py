"""PHerc. 814 official scan transforms. Public level-0 native XYZ voxel coordinates.
coarse 20250804134230 (9.362 µm), mid 20260309142202 (2.399 µm),
fine 20260521123630 (1.129 µm). Output is not clipped to scan extent.
"""
from pathlib import Path
import json
from functools import lru_cache
import numpy as np
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parent
MC = '20260309142202-to-20250804134230-r2'
FM = '20260521123630-to-20260309142202-r1'


@lru_cache(maxsize=4)
def _data(name, reverse):
    doc = json.loads((ROOT/name/'fit/transform.json').read_text())
    m = np.vstack([doc['transformation_matrix'],[0.,0.,0.,1.]])
    tps = doc.get('deformation')
    if tps and tps['kernel'] != '-r':
        raise ValueError('Unsupported deformation')
    if reverse:
        m = np.linalg.inv(m)
        if tps:
            tps = tps['inverse']
    if tps:
        tps = tuple(np.asarray(tps[k],float) for k in
                    ('centre','scale','affine','control_points','weights'))
    return m, tps


def _map(points, name, reverse):
    m, tps = _data(name,reverse)
    x = np.asarray(points, dtype=np.float64)
    if x.ndim<1 or x.shape[-1]!=3 or not np.isfinite(x).all():
        raise ValueError('Expected finite native XYZ')
    p = x.reshape(-1,3)
    out = p @ m[:3,:3].T + m[:3,3]
    if tps:
        centre, scale, affine, controls, weights = tps
        for i in range(0,len(p),2048):
            q = p[i:i+2048]
            out[i:i+2048] += affine[0] + ((q-centre)/scale) @ affine[1:] - (cdist(q,controls)/scale) @ weights
    return out.reshape(x.shape)


def coarse_to_mid(x): return _map(x, MC, True)
def mid_to_coarse(x): return _map(x, MC, False)
def mid_to_fine(x): return _map(x, FM, True)
def fine_to_mid(x): return _map(x, FM, False)
