"""CPU trilinear sampling of two public CT volumes by native (x, y, z).

1667 uses the unsigned S3 uint8 Zarr at 4x linear downsampling. Coordinates
follow the block-centre convention (native + 0.5) / factor - 0.5.
Paris GP uses the archived Scroll1A standardized uint8 Zarr at native scale.
Its shape and voxel size match PHercParis4.volpkg/volumes/20230205180739/meta.json.
Install numpy, scipy, requests and imagecodecs (Blosc support for Paris).
The cache is dedicated to this sampler. Missing or altered chunks raise errors.
"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import tempfile
import threading
import time

import numpy as np
from scipy.ndimage import map_coordinates
import requests

PITCH_UM = {'1667': 2.399, 'paris': 7.91}
LEVEL = {'1667': 2, 'paris': 0}
SCAN = {'1667': '20251217075048', 'paris': '20230205180739'}
SAMPLE_UM = {s: PITCH_UM[s] * 2**LEVEL[s] for s in LEVEL}
SHAPE_ZYX = {'1667': (9269, 3808, 3808), 'paris': (14376, 7888, 8096)}
URL = {
    '1667': ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
             'PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr/2/'),
    'paris': ('https://dl.ash2txt.org/full-scrolls/Scroll1/PHercParis4.volpkg/'
              'volumes_zarr_standardized/54keV_7.91um_Scroll1A.zarr/0/'),
}
ZARRAY_SHA = {
    '1667': '37782a922a3437843e0e5db9223725b6ad45dbb044d0cf059c9a02a5ef809fac',
    'paris': 'a92c81a79db04256db5a1cb8f76e93888981c2c3900e95dc3128feee30a0eee0',
}
SIDE = 128
_local = threading.local()


def _folder(scroll, cache):
    return Path(cache) / (SCAN[scroll] + '-L' + str(LEVEL[scroll]))


def _get(url):
    if not hasattr(_local, 'http'):
        _local.http = requests.Session()
    for attempt in range(4):
        try:
            r = _local.http.get(url, timeout=(10, 50))
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def _atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        tmp = Path(f.name)
    tmp.replace(path)


def _meta(scroll, folder):
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / 'zarray.json'
    data = f.read_bytes() if f.exists() else _get(URL[scroll]+'.zarray')
    if sha256(data).hexdigest() != ZARRAY_SHA[scroll]:
        raise ValueError('Unexpected volume metadata for ' + scroll)
    if not f.exists():
        _atomic(f, data)


def _chunk(scroll, folder, key):
    name = '_'.join(map(str, key))
    f = folder / (name+'.u8')
    h = folder / (name+'.sha256')
    if not (f.exists() and h.exists()):
        raw = _get(URL[scroll]+name.replace('_', '/'))
        if scroll == 'paris':
            from imagecodecs import blosc_decode
            if len(raw) < 16 or int.from_bytes(raw[4:8], 'little') != SIDE**3:
                raise ValueError('Unexpected Blosc chunk ' + name)
            raw = blosc_decode(raw)
        if len(raw) != SIDE**3:
            raise ValueError('Invalid CT sample count in ' + name)
        _atomic(f, raw)
        _atomic(h, (sha256(raw).hexdigest()+'\n').encode('ascii'))
    return f


def manifest(scroll, cache):
    """Map all cached chunk coordinates to SHA-256 of their uncompressed uint8 bytes."""
    folder = _folder(scroll, cache)
    return {p.stem.replace('_', '/'): p.read_text().strip()
            for p in sorted(folder.glob('*.sha256'))}


def sample(scroll, xyz, cache):
    """Return float32 CT intensities in input order with the XYZ dimension removed.

    Inputs must be inside the sampled volume, with all neighbours available.
    Sparse planes gather only the 128-cubes needed for interpolation. Peak image
    memory excludes a dense enclosing 3-D box even for oblique views.
    """
    if scroll not in LEVEL:
        raise ValueError("scroll must be '1667' or 'paris'")
    points = np.asarray(xyz)
    if points.ndim < 1 or points.shape[-1] != 3:
        raise ValueError('Expected (..., 3) native XYZ points')
    out = np.empty(points.shape[:-1], dtype=np.float32)
    if out.size == 0:
        return out
    flat = points.reshape(-1, 3)
    folder = _folder(scroll, cache)
    shape = np.asarray(SHAPE_ZYX[scroll], dtype=np.int64)

    @lru_cache(maxsize=24)
    def load(key):
        path = _chunk(scroll, folder, key)
        raw = path.read_bytes()
        if len(raw) != SIDE**3 or sha256(raw).hexdigest() != path.with_suffix('.sha256').read_text().strip():
            raise ValueError('CT chunk failed checksum ' + str(path))
        return np.frombuffer(raw, np.uint8).reshape((SIDE,)*3)

    for start in range(0, len(flat), 1000000):
        q = flat[start:start+1000000, ::-1].astype(np.float64)
        if LEVEL[scroll]:
            q = (q + .5) / 2**LEVEL[scroll] - .5
        if not np.isfinite(q).all() or (q < 0).any() or (q > shape-1).any():
            raise ValueError('Points outside sampled scan or not finite')
        if start == 0:
            _meta(scroll, folder)
        lower = q.astype(np.int64)//SIDE
        chunks = (shape+SIDE-1)//SIDE
        codes = np.ravel_multi_index(lower.T, chunks)
        order = np.argsort(codes, kind='stable')
        keys, first = np.unique(codes[order], return_index=True)
        needed = set()
        groups = []
        for idx in np.split(order, first[1:]):
            base = lower[idx[0]]
            rel = q[idx] - SIDE*base
            edge = rel > SIDE-1
            offsets = {}
            for diff in product(*[(0,1) if x else (0,) for x in edge.any(axis=0)]):
                axes = np.flatnonzero(diff)
                if len(axes) > 1 and not edge[:,axes].all(axis=1).any():
                    continue
                key = tuple(base + diff)
                needed.add(key)
                offsets[diff] = key
            groups.append((idx, base, offsets))
        with ThreadPoolExecutor(max_workers=10) as pool:
            list(pool.map(lambda k: _chunk(scroll, folder, k), sorted(needed)))
        box = np.empty((SIDE+1,)*3, dtype=np.uint8)
        for idx, base, offsets in groups:
            box.fill(0)
            for diff, key in offsets.items():
                dst = tuple(SIDE if d else slice(SIDE) for d in diff)
                src = tuple(0 if d else slice(None) for d in diff)
                box[dst] = load(key)[src]
            out.reshape(-1)[start+idx] = map_coordinates(
                box, (q[idx]-SIDE*base).T, order=1, output=np.float32,
                mode='nearest', prefilter=False)
    return out
