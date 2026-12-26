"""Stage bounded PHerc. 332 M7 data from approved strips. No growth or scoring.

Run from the transfer directory with an existing PHerc. 332 workspace.
M7 .zarr/0 uses CT level 2 XYZ at 9.596 um. The complete S3 store has more
scales. The local Zarr exposes only level 0 and the declared spatial windows.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import urlopen
import hashlib
import json
import sys
import time
import xml.etree.ElementTree as ET

import numcodecs
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from fetch_support import keys
from edge import approved

SHAPE = (8398, 3941, 3941)
PREFIX = ('PHerc0332/representations/predictions/surfaces/'
          '20251211183505-surface-20260413222639-surface-m7-L2-th0.2.zarr/')
BASE = 'https://vesuvius-challenge-open-data.s3.amazonaws.com/'
META = {
    '.zgroup': '2383746e67b4bcc2762b3f100f06c3fa2d5f149ab5a8e5da5d33521464a01959',
    '.zattrs': '97e968dbbf11cc856dc57648aaaa9e6cade5e6575472dcfdeac7cfa50f546dd9',
    '0/.zarray': '450766c925acf44f3cff22ba4cd65b93347ffc2fafd780a6bac723bb45aa2388',
}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def footprint(work, atlas_only=False):
    groups = [('a45', 'atlas_4500', 5), ('a55', 'atlas_5500', 5)]
    if not atlas_only:
        groups.append(('f', 'fresh', 43))
    result = set()
    for group, name, count in groups:
        for i in range(count):
            band, k, s = approved(work/group/f'{name}_{i:03d}')
            if band.shape != (40, 40, 3) or k.shape != (40, 80) or not s[:, 40:].all():
                raise ValueError('unexpected approval geometry')
            # Only the last eight seed columns determine the forecast. Add a
            # full tile on every side, far beyond the +/- 5 voxel correction.
            end = band[:, -1]+(40./7)*(band[:, -1]-band[:, -8])
            zyx = np.vstack((band.reshape(-1, 3), end))[:, ::-1]
            lo = np.floor(zyx.min(0)/192).astype(int)-1
            hi = np.floor(zyx.max(0)/192).astype(int)+1
            if (lo < 0).any() or (hi*192 >= SHAPE).any():
                raise ValueError('forecast outside the scan')
            result.update('/'.join(map(str, a)) for a in product(
                *[range(x, y+1) for x, y in zip(lo, hi)]))
    if len(result) != (376 if atlas_only else 1089):
        raise ValueError('different set of approved strips')
    return result


def download(rel, expected):
    for i in range(6):
        try:
            with urlopen(BASE+PREFIX+rel, timeout=60) as r:
                if r.status != 200:
                    raise OSError('incomplete response')
                data = r.read(8_000_000)
            if digest(data) != expected:
                raise OSError('M7 digest differs for '+rel)
            return data
        except HTTPError as e:
            if e.code == 404:
                root = ET.fromstring(e.read(8192))
                if (expected is None and root.findtext('{*}Code') == 'NoSuchKey'
                        and root.findtext('{*}Key') == PREFIX+rel):
                    return None
                raise ValueError('unexpected missing M7 object '+rel) from e
            if e.code < 500 and e.code != 429 or i == 5:
                raise
        except OSError:
            if i == 5:
                raise
        time.sleep(2**i)


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)


def nonempty(raw):
    data = np.frombuffer(numcodecs.Blosc().decode(raw), dtype=np.uint8)
    return data.size == 192**3 and bool(data.any())


def validate_support(zarr_root, q, pins=None):
    """Verify every candidate interpolation tile, including boundary neighbors.

    Returns the SHA-256 pins for the superset of required tiles. All must
    exist and decode. Missing and all-zero tiles are never accepted here.
    """
    level = Path(zarr_root)/'0'
    if digest((level/'.zarray').read_bytes()) != META['0/.zarray']:
        raise ValueError('unexpected M7 metadata')
    if pins is None:
        pins = json.loads((HERE/'m7-332.json').read_bytes())
    support = {}
    for key in keys(q):
        data = (level/key).read_bytes()
        if digest(data) != pins.get(key) or not nonempty(data):
            raise ValueError('unsupported correction at tile '+key)
        support[key] = pins[key]
    return support


def stage(work, dest, atlas_only=False, jobs=6, offline=False):
    requested = footprint(work, atlas_only)
    pins = json.loads((HERE/'m7-332.json').read_bytes())
    if len(pins) != 1089 or not requested.issubset(pins):
        raise ValueError('incorrect M7 inventory')
    for key, sha in META.items():
        path = dest/key
        if key == '.zattrs':
            raw = (dest/'.zattrs.source').read_bytes() if (dest/'.zattrs.source').is_file() else None
        else:
            raw = path.read_bytes() if path.is_file() else None
        if raw is None and not offline:
            raw = download(key, sha)
        if raw is None or digest(raw) != sha:
            raise ValueError('missing or altered M7 metadata '+key)
        if key == '.zattrs':
            if not offline:
                write(dest/'.zattrs.source', raw)
            attrs = json.loads(raw)
            scale = attrs['multiscales'][0]
            scale['datasets'] = scale['datasets'][:1]
            raw = json.dumps(attrs, sort_keys=True).encode()
        if not path.is_file() and not offline:
            write(path, raw)
        if path.read_bytes() != raw:
            raise ValueError('unexpected local metadata '+key)

    # VC3D may probe the origin. Only that absent background tile is
    # allowed. Its missing status is recorded outside the tile namespace.
    origin = dest/'0/0/0/0'
    flag = dest/'.origin-absent'
    if not offline:
        if download('0/0/0/0', None) is not None:
            raise ValueError('unexpected occupied origin')
        write(flag, b'NoSuchKey\n')
    if origin.exists() or flag.read_bytes() != b'NoSuchKey\n':
        raise ValueError('unexpected origin status')

    def one(key):
        path = dest/'0'/key
        raw = path.read_bytes() if path.is_file() or offline else download('0/'+key, pins[key])
        if digest(raw) != pins[key] or not nonempty(raw):
            raise ValueError('missing, altered or empty M7 chunk '+key)
        if not path.is_file():
            write(path, raw)
        return len(raw)

    with ThreadPoolExecutor(jobs) as pool:
        total = sum(pool.map(one, sorted(requested)))
    print('Verified', len(requested), 'M7 chunks and', total, 'compressed bytes.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--atlas-only', action='store_true')
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    stage(args.work, args.dest, args.atlas_only, args.jobs, args.offline)
