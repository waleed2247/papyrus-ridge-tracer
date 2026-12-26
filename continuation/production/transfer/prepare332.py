"""Verify the fixed PHerc. 332 inventory and export known-only GrowPatch inputs."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image

PITCH = 9.596
SCALE = PITCH / 47.46
SPACING = 13 * 9.4 / PITCH
FRAME = np.s_[52:92, 12:92]
GROUPS = (
    ('a45', 'atlas4500', 5, '24996113fbbff6b78844633d756730e69058802997b96c6bff671fce77aa5fbb'),
    ('a55', 'atlas5500', 5, '22e54f4e96e7e64e5659d76ab807a8a81e5a881a8130f4ff803eccd6676e6417'),
    ('f', 'graph', 43, 'ee4be7d1dd365df6682222d337e10c161110ce00f8a6e05b1728146df525719d'),
)
# RectoLocalScrollSolvers 54435f432b755469c4214105037507f667dd18f9
UPSTREAM = {
    'benchmark/bench.py': 'c91c7d4a238d4d6612160505fdef26acf7bb00c5fc1e26f2669648c293faabb3',
    'surfnet/common/geometry.py': '7fde8771971ce93805a5aed8a0508361a777614988fccb4171f3f64e32aed8b4',
    'surfnet/common/tifxyz.py': 'bc2ff5ad3c2a764f62e8b0ee7128fa85e17206cc8003a88ff44497ca3b868105',
    'surfnet/data/sheet.py': '7b1d4d66979318f781acb0e0270fd6ee6ba74f00b8faeace04938c4b1fc0978e',
    'surfnet/eval/cases.py': '69fe0cdbe59f87e152905eacf99525d87df0928fa622a915e73a4dbf1ff2c620',
    'surfnet/eval/score.py': '3388d0aeac629eec5de8d3b016098dd27cb80b52b9239f44451fe7da1eac6996',
    'surfnet/eval/score_gpu.py': '3b591ede28e8f90425043536fed080bb1c55e4533b569c3fee172e4e23972177',
    'surfnet/infer/grow.py': '0c857fc1da404cda0bf2cda5d9d93611850d2849e3ef566a41ee3b667253596a',
    'surfnet/infer/surface.py': 'dbd5cd77801c4186ed9c10ed21918bafa163820bad4be2615f45e385aac42f50',
}


def upstream(path):
    path = path.resolve()
    for name, expected in UPSTREAM.items():
        if sha256((path/name).read_bytes()).hexdigest() != expected:
            raise ValueError('changed upstream file '+name)
    sys.path[:0] = [str(path), str(path/'benchmark')]
    import bench
    if Path(bench.__file__).resolve() != path/'benchmark/bench.py':
        raise ValueError('unexpected benchmark import')
    return bench


def digest(p):
    return sha256(p.astype('<f4').tobytes()).hexdigest()


def save(path, records):
    with path.open('x', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def references(work):
    known = np.tile(np.arange(80) < 40, (40, 1))
    sources = set()
    for folder, cohort, size, expected in GROUPS:
        path = work/folder/'manifest.csv'
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('wrong inventory '+folder)
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        if len(rows) != size:
            raise ValueError('wrong group size')
        for row in rows:
            name, source = row['case'], row['source']
            if source in sources:
                raise ValueError('repeated source '+source)
            sources.add(source)
            with np.load(work/folder/name/'arrays.npz', allow_pickle=False) as a:
                p = a['P']
                for key, want in [('K', known), ('S', ~known), ('V', np.ones_like(known))]:
                    if a[key].dtype != bool or not np.array_equal(a[key], want):
                        raise ValueError('invalid mask '+name)
            if (p.shape != (40, 80, 3) or p.dtype != np.dtype('<f4')
                    or not np.isfinite(p).all() or not (p > 0).all()
                    or digest(p) != row['digest']):
                raise ValueError('changed reference '+name)
            seed_hash = digest(p[:, :40])
            if row.get('start_sha256', seed_hash) != seed_hash:
                raise ValueError('changed seed '+name)
            yield dict(case=name, group_id=row.get('group',''), source=source, cohort=cohort,
                       folder=folder, reference_sha256=row['digest'], seed_sha256=seed_hash), p


def layout():
    from surfnet.eval.cases import extent, layout as masks
    case = dict(size=40, known=40, kind='extend', layout='side')
    k, s = masks(extent(case), case, np.random.default_rng(0))
    if (k.shape != (144,144) or k.sum() != 1600 or s.sum() != 1600
            or not k[FRAME][:,:40].all() or not s[FRAME][:,40:].all()):
        raise ValueError('unexpected side extension geometry')
    return k, s


def check_inputs(run, p):
    from surfnet.common import tifxyz
    k, s = layout()
    q, valid, meta = tifxyz.read(run/'sheet')
    if (not np.array_equal(valid,k) or not np.array_equal(q[k], p[:,:40].reshape(-1,3))
            or not (q[~k] == -1).all() or meta['scale'] != [SCALE]*2):
        raise ValueError('invalid or unmasked seed')
    for file, want in [('known.png',k), ('area.png',s)]:
        with Image.open(run/file) as im:
            if not np.array_equal(np.asarray(im), want.astype('u1')*255):
                raise ValueError('changed mask '+file)


def prepare(work, up, dest):
    bench = upstream(up)
    k, s = layout()
    dest.mkdir()
    rows = []
    for row, p in references(work):
        path = dest/row['case']
        path.mkdir()
        seed = np.full(k.shape+(3,), -1, dtype='<f4')
        seed[k] = p[:, :40].reshape(-1,3)
        np.savez_compressed(path/'arrays.npz', P=seed, V=k, K=k, S=s)
        bench.user_inputs(path, {'pitch_um':PITCH}, path/'run')
        check_inputs(path/'run', p)
        rows.append(row)
    if len(rows) != 53:
        raise ValueError('incomplete data')
    save(dest/'cases.csv', rows)
    print('Verified and prepared', len(rows), 'known-only inputs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('work','up','dest'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    prepare(args.work, args.up, args.dest)
