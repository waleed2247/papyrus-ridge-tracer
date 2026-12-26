"""Replay the PHerc. 332 comparison with a distinct prediction and scoring stage."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'fibers/coverage/rescue/external'
sys.path[:0] = [str(ROOT), str(EXT)]
import edge
import candidate
from predict332 import digest, save, CELL
from measure332 import references, SPACING

GROUPS = [
    ('g', '_graph', '_graph', 'graph5500'),
    ('a45', '45', '4500', 'atlas4500'),
    ('a55', '55', '5500', 'atlas5500'),
    ('n', '_next', '_next', 'next5500'),
    ('l', '_lower', '_lower', 'next4500'),
]
WIDER = {'graph_5500_022', 'next_4500_011'}
METHODS = ('pilot', 'wide', 'uncoupled', 'joint')


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def inventory(work):
    for group, suffix, pin, manifest in GROUPS:
        cases = work / group
        if (cases / 'manifest.csv').read_bytes() != (EXT / (manifest + '.csv')).read_bytes():
            raise ValueError('case manifest mismatch')
        records = rows(EXT / ('pilot' + pin + '.csv'))
        if [r['patch'] for r in records] != [r['case'] for r in rows(cases/'manifest.csv')]:
            raise ValueError('case list mismatch')
        yield group, suffix, pin, records


def predict_one(args):
    work, out, group, record, pins = args
    name = record['patch']
    b, k, s = edge.approved(work / group / name)
    if (k.shape != (40,80) or not k[:, :40].all() or not s[:,40:].all()
            or digest(b.astype('<f4').tobytes()) != record['start_sha256']):
        raise ValueError('invalid starting band')
    original = edge.bounds

    def wider(band, level):
        lo, hi = original(band, level)
        return lo-32, hi+32

    try:
        if name in WIDER:
            edge.bounds = wider
        ct, lo, factor = edge.volume(work / 'ct', b, pins)
    finally:
        edge.bounds = original
    edge.CELL = CELL
    f, _, n = edge.frame(b)
    t = edge.tensors(ct, f, n)
    pilot, valid = edge.march(b[:, :-8], 8, t, lo, factor, f, n)
    errors = np.linalg.norm(pilot[:, :, -1]-b[None, :, -1], axis=-1).mean(axis=1)
    errors[~valid.all(axis=(1,2))] = np.inf
    offers, valid = edge.march(b, 40, t, lo, factor, f, n)
    choice = int(np.argmin(errors))
    if not np.isfinite(errors[choice]) or not valid[choice].all():
        raise ValueError('incomplete pilot')
    # A crop exit is a refusal. Preserve the exact old pilot in that case.
    pilot_surface = offers[choice]
    item = dict(group=group, patch=name, wide_refused=int(not valid[3].all()))
    extensions = [pilot_surface, pilot_surface if item['wide_refused'] else offers[3]]
    for method in ('uncoupled', 'joint'):
        try:
            extensions.append(candidate.solve(b, ct, lo, factor, couple=method == 'joint'))
            item[method+'_refused'] = 0
        except ValueError as e:
            if str(e) not in ('growth outside CT tensor crop', 'no CT gradient support'):
                raise
            extensions.append(pilot_surface)
            item[method+'_refused'] = 1
            print(name, method, str(e), flush=True)
    meshes = {}
    for mode, extension in zip(METHODS, extensions, strict=True):
        q = np.concatenate([b, extension], axis=1).astype('<f4')
        if q.shape != (40,80,3) or not np.isfinite(q).all() or (q < 0).any():
            raise ValueError('incomplete prediction')
        item[mode] = digest(q.tobytes())
        if mode == 'pilot' and digest(q.tobytes()+np.ones_like(k).tobytes()) != record['prediction_sha256']:
            raise ValueError('pilot mismatch ' + name)
        meshes[mode] = q
    np.savez(out / (name+'.npz'), **meshes)
    return item


def predict(work, out, jobs):
    out.mkdir()
    tasks = []
    for group, _, pin, records in inventory(work):
        pins = json.loads((EXT/('ct'+pin+'.json')).read_bytes())
        if digest((work/'ct/1_.zarray').read_bytes()) != pins['1_.zarray']:
            raise ValueError('CT metadata mismatch')
        tasks.extend((work, out, group, r, pins) for r in records)
    if len(tasks) != 98:
        raise ValueError('incomplete benchmark')
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        predictions = []
        for r in pool.map(predict_one, tasks):
            predictions.append(r)
            print(r['patch'], flush=True)
    save(out / 'predictions.csv', predictions)


def score(work, out):
    import torch
    torch.set_num_threads(1)
    expected = json.loads((ROOT/'benchmark_pins.json').read_bytes())['files']
    for path in ('surfnet/common/geometry.py','surfnet/eval/score_gpu.py',
                 'surfnet/infer/surface.py','benchmark/bench.py'):
        if digest((work/'solver'/path).read_bytes()) != expected[path]:
            raise ValueError('changed upstream code')
    sys.path.insert(0, str(work/'solver'))
    from surfnet.eval.score_gpu import score_surface
    from surfnet.infer.surface import normals
    manifest = rows(out/'predictions.csv')
    results = []
    for group, suffix, _, records in inventory(work):
        old = {r['patch']: r for r in rows(EXT / ('scores'+suffix+'.csv'))}
        for record, (name, p, v, s) in zip(records, references(work/group), strict=True):
            pin = manifest[len(results)]
            if name != record['patch'] or pin['patch'] != name or pin['group'] != group:
                raise ValueError('inventory mismatch')
            n = normals(torch.tensor(p, dtype=torch.float64), torch.tensor(v), None).numpy()
            if not np.allclose(np.linalg.norm(n, axis=-1), 1):
                raise ValueError('invalid normals')
            data = dict(group=group, patch=name)
            for mode in METHODS[1:]:
                key = mode+'_refused'
                if pin[key] not in ('0', '1') or (pin[key]=='1' and pin[mode]!=pin['pilot']):
                    raise ValueError('invalid refusal')
                data[key] = int(pin[key])
            with np.load(out/(name+'.npz'), allow_pickle=False) as src:
                for mode in METHODS:
                    q = src[mode]
                    if (q.shape != p.shape or digest(q.tobytes()) != pin[mode]
                            or not np.array_equal(q[:, :40], p[:, :40])):
                        raise ValueError('geometry mismatch')
                    z = score_surface(p.astype(float), n, v, v, s, q.astype(float), v,
                                      device='cpu', chunk=200, max_points=1)
                    err, covered = np.abs(z['error'][s]), z['covered'][s]
                    if len(err)!=1600 or not np.isfinite(err[covered]).all():
                        raise ValueError('invalid score')
                    miss = int((~covered).sum())
                    far = int((covered & (err >= SPACING/2)).sum())
                    for key, num in [('uncovered',miss), ('distant',far), ('wrong',miss+far),
                                     ('failed',int(miss+far>160))]:
                        if mode == 'pilot' and int(old[name][key]) != num:
                            raise ValueError('baseline score mismatch')
                        data[mode+'_'+key] = num
            results.append(data)
        print(group, len(results), flush=True)
    if len(results) != len(manifest) or len(results) != 98:
        raise ValueError('incomplete scores')
    save(out/'results.csv', results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['predict','score'])
    parser.add_argument('work', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    a = parser.parse_args()
    if a.action == 'predict':
        predict(a.work.resolve(), a.out.resolve(), a.jobs)
    else:
        score(a.work.resolve(), a.out.resolve())
