"""Cross sections of finite XYZ meshes against the historical CT review planes."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image


def contours(xyz, f, u, v):
    """Intersect a finite rectangular XYZ patch with f + x*u + y*v.

    Coordinates in the returned list are offsets in voxels from the plane
    centre. Keep full segments, including the parts outside the displayed crop.
    Cells use the archived top-right to bottom-left diagonal. Do not join
    isolated hits or extrapolate beyond the patch. Coplanar faces are areas,
    not unambiguous traces, so this function refuses them.
    """
    frame = np.asarray([f,u,v], dtype=np.float64)
    if frame.shape != (3,3) or not np.isfinite(frame).all():
        raise ValueError('Invalid section frame')
    f, u, v = frame
    if not np.allclose(frame[1:] @ frame[1:].T, np.eye(2), atol=1e-10, rtol=0):
        raise ValueError('Expected orthonormal in-plane axes')
    grid = np.asarray(xyz, dtype=np.float64)
    if (grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 2
            or not np.isfinite(grid).all() or (grid < 0).any()):
        raise ValueError('Expected a complete native XYZ grid')
    local = (grid - f) @ np.stack((u, v, np.cross(u, v))).T
    a,b,c,d = local[:-1,:-1], local[:-1,1:], local[1:,:-1], local[1:,1:]
    tri = np.stack((a,b,c,b,d,c),axis=-2).reshape(-1,3,3)
    z = tri[...,2]
    z[np.abs(z)<1e-9] = 0
    hit = (z.min(axis=1)<=0) & (z.max(axis=1)>=0)
    lines = {}
    for t in tri[hit]:
        h = t[:,2]
        points = list(t[h==0,:2])
        if len(points)==3:
            raise ValueError('Coplanar mesh face in section')
        for i,j in [(0,1),(1,2),(2,0)]:
            if (h[i] < 0 < h[j]) or (h[j] < 0 < h[i]):
                points.append(t[i,:2] + (t[j,:2]-t[i,:2]) * (h[i]/(h[i]-h[j])))
        if len(points)!=2:
            continue
        p,q = sorted(tuple(x) for x in points)
        if p!=q:
            lines[p+q] = None
    return np.array(list(lines),dtype=np.float64).reshape(-1,4)


def match(a,b):
    """Bijection of segments allowing reversal and three-decimal rounding."""
    a,b = np.asarray(a,dtype=float), np.asarray(b,dtype=float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=4:
        return float('inf')
    if not len(a):
        return 0.
    def error(x,y):
        return np.abs(x[:,None]-y[None]).max(axis=2)
    distance = np.minimum(error(a,b),error(a,b[:,[2,3,0,1]]))
    if len(np.unique(distance.argmin(axis=1))) != len(a):
        return float('inf')
    return float(distance.min(axis=1).max())


# The earlier offline viewer and all 18 native grids, in site-major order.
# Grid bytes are float32 little endian in C order, original / Ridge / bending.
ARCHIVE_SHA256 = 'b036e54e0d82c83fb7fce4f86e7e969c61e1527fa194eda1460ffcebe042699a'
GRIDS_SHA256 = '8c04881a26769c1d1e520e6dd85c10ef242b2b033c1602f283b98755cdacc776'


def check_image(image, expected):
    """Verify stored L-mode pixel centres in row-major order before showing a plane."""
    png = base64.b64decode(image, validate=True)
    with Image.open(io.BytesIO(png), formats=['PNG']) as im:
        if (im.mode!='L' or im.size!=(397,397) or im.n_frames!=1
                or hashlib.sha256(im.tobytes()).hexdigest()!=expected):
            raise ValueError('CT image mismatch')


def _checked_grids(records):
    if [d['site'] for d in records] != list(range(1,7)):
        raise ValueError('Expected six archived sites in order')
    digest = hashlib.sha256()
    grids = []
    for d in records:
        xyz = [d['original_xyz'], d['alternatives_xyz']['ridge'], d['alternatives_xyz']['bend']]
        a = np.asarray(xyz, dtype='<f4')
        if (a.shape!=(3,31,31,3) or not np.array_equal(a, xyz)
                or d['scan']!='20260102150214' or d['pitch_um']!=2.399 or d['stride']!=3
                or d['mode']!='review_only' or d['automatic_write'] is not False
                or d['decision']!='HOLD'):
            raise ValueError('Unexpected native replay record')
        digest.update(a.tobytes())
        grids.append(a)
    if digest.hexdigest()!=GRIDS_SHA256:
        raise ValueError('Native source or preview has changed')
    return grids


def build(archive, diagnostics):
    """Return six display bundles from the historical HTML and the native replay JSON.

    These are fixed archived examples. Largest move refers to the sampled
    Ridge proposal. The native Ridge and bending previews may peak elsewhere.
    The mark pair only describes the original and the sampled Ridge vertex.
    """
    raw = Path(archive).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError('Expected the original six-site HTML archive')
    payload = re.search(rb'<script id="payload" type="application/json">(.+?)</script>', raw)
    sites = json.loads(payload[1])
    records = json.loads(Path(diagnostics).read_text(encoding='utf-8'))
    grids = _checked_grids(records)
    result = []
    for site, d, (original,ridge,bend) in zip(sites,records,grids,strict=True):
        center = [site['r'], site['c']]
        if (site['index']!=d['site'] or site['w']!=d['turn'] or center!=d['center_rc']
                or d['origin_rc']!=[x-15 for x in center]
                or site['full']!=d['window_sha256'] or site['tile']!=d['sampled_sha256']
                or site['sha']!=d['metrics']['ridge']['sampled_sha256']):
            raise ValueError('Site identity mismatch')
        frames = []
        for plane in site['frames']:
            check_image(plane['image'],plane['sha256'])
            axes = plane['f'],plane['u'],plane['v']
            full = contours(original,*axes)
            for calculated, old in zip(
                    (full,contours(original[::3,::3],*axes),contours(ridge[::3,::3],*axes)),
                    plane['paths'],strict=True):
                if not match(calculated,old)<=0.0005001:
                    raise ValueError('Archived line segments disagree with the meshes')
            frame = {key:plane[key] for key in ('image','sha256','caption','f','u','v','valid')}
            frame.update(point=plane['key'],kind=plane['kind'].lower(),
                         paths=dict(original=full.round(6).tolist(),
                                    ridge=contours(ridge,*axes).round(6).tolist(),
                                    bend=contours(bend,*axes).round(6).tolist(),
                                    sampled=plane['paths'][2]))
            if frame['kind']=='vertical':
                frame['mark'] = plane['mark']
            frames.append(frame)
        result.append(dict(site=d['site'], center_rc=center,
                           sampled_peak_rc=site['peak_rc'], frames=frames))
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path,help='Original PHerc139-Six-Sites.html')
    parser.add_argument('diagnostics',type=Path,help='Native six-site diagnostics.json')
    parser.add_argument('output',type=Path,help='A new JSON file for the viewer')
    args = parser.parse_args()
    data = build(args.archive,args.diagnostics)
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(data,out,allow_nan=False,separators=(',',':'))
        out.write('\n')
    print('Verified',sum(len(s['frames']) for s in data),'CT sections at',len(data),'sites')
