"""Repeat the existing 13 short CT crops with all four pre-existing tensor settings."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def surfaces(root, cases, cache, pred, out):
    import edge
    pins = json.loads((root/'chunks.json').read_text())
    names = sorted(p.stem for p in pred.glob('*_extend_*.npz')
                   if len(edge.approved(cases/p.stem)[0]) <= 80)
    if len(names) != 13:
        raise ValueError('Expected all 13 cases of size 40 or 80')
    for mode in edge.MODES:
        (out/mode/'pred').mkdir(parents=True)
    for name in names:
        band, k, s = edge.approved(cases/name)
        ct, lo, factor = edge.volume(cache, band, pins)
        forward, _, normal = edge.frame(band)
        fields = edge.tensors(ct, forward, normal)
        args = fields, lo, factor, forward, normal
        pilot, ok = edge.march(band[:, :-8], 8, *args)
        err = np.linalg.norm(pilot[:, :, -1] - band[None, :, -1], axis=-1).mean(axis=1)
        if not ok.all():
            raise ValueError('Incomplete pilot')
        chosen = int(np.argmin(err))
        paths, valid = edge.march(band, len(band), *args)
        for index, mode in enumerate(edge.MODES):
            q = np.full((*k.shape, 3), -1., dtype='f4')
            v = k.copy()
            q[k] = band.reshape(-1, 3)
            q[s] = paths[index].reshape(-1, 3)
            v[s] = valid[index].ravel()
            q[~v] = -1.
            if index == chosen:
                with np.load(pred/(name+'.npz'), allow_pickle=False) as original:
                    if (not np.array_equal(q, original['Q']) or not np.array_equal(v, original['VQ'])
                            or str(original['mode']) != mode):
                        raise ValueError('Original run not reproduced at '+name)
            path = out/mode/'pred'/(name+'.npz')
            with path.open('xb') as f:
                np.savez_compressed(f, Q=q, VQ=v, selected=index==chosen)
        print('Generated four fits on', name, flush=True)
    return names


EXTRA = {
    '30_22_15':'5049ee81263ac45aff5de8a1c0f3252993d81b11b36f4201050318b5bd1a15c8',
    '45_34_26':'e33bc0ae601c0309a1ea9d736a70aec6a38e59c84dfdf682d14200b40dc3e2b6',
}


def fiber_field(root, cache, offline, pins=EXTRA):
    from coverage_field import Field
    from fetch_coverage import fetch
    files = json.loads((root/'fibers'/'fiber_pins.json').read_text())['files']
    prefix = files['meta3']['key'].removesuffix('.zarray')
    field = Field(cache)
    field.reg.audit()
    for key, pin in pins.items():
        fetch(cache/'presence'/key, prefix+key.replace('_','/'), pin, offline)
    field.hashes.update(pins)
    return field


def maps(root, cases, cache, out, names, offline):
    import edge
    import measure
    from cards import card
    field = fiber_field(root, cache, offline)
    rows = []
    for mode in edge.MODES:
        for name in names:
            base = out/mode
            measure.run(cases, base/'pred', name, base/'maps', field)
            path = base/'maps'/(name+'.npz')
            rows.append(dict(mode=mode, **card(path)))
    return rows


def evaluate(cases, pred, case, pin):
    """Apply the same pinned scorer and mask as wrong_cells.py to one new fit."""
    from generate_cases import digest
    from surfnet.eval.score import summary
    from surfnet.eval.score_gpu import score_surface
    from wrong_cells import mask

    name = case['name']
    folder = cases/name
    if json.loads((folder/'case.json').read_text()) != case:
        raise ValueError('Metadata mismatch '+name)
    with np.load(folder/'arrays.npz', allow_pickle=False) as a:
        if digest(a) != pin:
            raise ValueError('Case hash mismatch '+name)
        p, v, n, k, s = (a[key] for key in ('P','V','N','K','S'))
    with np.load(pred/(name+'.npz'), allow_pickle=False) as a:
        q, valid = a['Q'], a['VQ']
        selected = int(a['selected'].item())
    if (not valid[k].all() or (valid & ~(k | s)).any() or not np.array_equal(q[k],p[k])
            or not np.isfinite(q[valid]).all()):
        raise ValueError('Changed seed or invalid fit '+name)
    result = score_surface(p.astype(float), n.astype(float), v, k|s, s,
                           q.astype(float), valid, device='cpu', chunk=200, max_points=1)
    score = summary(result, s, case['spacing_vox'])
    bad = mask(result, s, case['spacing_vox'])
    fraction = round(1-(bad.size-int(bad.sum()))/bad.size, 4)
    if fraction != score['wrong_sheet']:
        raise ValueError('Inconsistent target mask '+name)
    return dict(selected=selected, wrong=int(bad.sum()), failed=int(fraction > .1),
                wrong_pct=round(100*fraction, 2), score=round(100*score['score'], 2),
                mask_sha256=hashlib.sha256(bad.tobytes()).hexdigest())


def verify_selected(root, rows):
    cover = root/'fibers'/'coverage'
    def read(filename):
        with (cover/filename).open() as f:
            return {r['case']:r for r in csv.DictReader(f)}

    original = read('coverage.csv')
    labels = read('wrong_cells.csv')
    selected = [r for r in rows if r['selected']]
    if (len(rows) != 52 or len(selected) != 13 or len({r['case'] for r in selected}) != 13
            or len({r['geometry_sha256'] for r in selected}) != 11):
        raise ValueError('Check the 13 pilot selections')
    for row in selected:
        name = row['case']
        if (any(str(row[k]) != v for k, v in original[name].items())
                or any(str(row[k]) != labels[name][k] for k in ('mask_sha256','wrong_pct','score'))):
            raise ValueError('Published control mismatch '+name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('upstream','cases','ct','pred','fiber','out'):
        parser.add_argument(k, type=Path)
    parser.add_argument('--offline', action='store_true', help='Require both additional field keys locally')
    a = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(root), str(root/'fibers'/'coverage'), str(a.upstream)]
    from cards import save
    import torch
    from wrong_cells import expected
    torch.set_num_threads(1)
    a.out.mkdir(parents=True, exist_ok=False)
    names = surfaces(root, a.cases, a.ct, a.pred, a.out)
    rows = maps(root, a.cases, a.fiber, a.out, names, a.offline)
    # Only after all maps exist, add reference-based scores.
    cases = expected(root, a.upstream)
    for row in rows:
        case, _, pin = cases[row['case']]
        row.update(evaluate(a.cases, a.out/row['mode']/'pred', case, pin))
    verify_selected(root, rows)
    save(rows, a.out/'stress_fits.csv')


if __name__ == '__main__':
    main()
