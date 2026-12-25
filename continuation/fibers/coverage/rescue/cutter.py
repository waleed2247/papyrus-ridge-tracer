"""Replay OneSheet v0.19.0 on the 13 short originals and all 52 CT fits."""
import argparse
from contextlib import chdir
import csv
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from edge import MODES
from onesheet_check import evaluate, load_kit

# Pin the ordered sample coordinates (the kit's cache key) and both raw sample
# arrays. Keep the scanner data and generated surfaces outside the repository.
INDEX = 'b08d05b529ff6f68fadddc31f118afb34f532432f429945fad6acd87d4f285d2'
SAMPLES = {
    'orientation': (2, 'a7ae5637d83ba3277babe0a012c57c52cb309c6e0fbb10ef35387ebbabb84fb8'),
    'density': (1, '02e21ed19f410a67237b722a0d65d007dac48f8643a4a4d32cbffcb7235acb2c'),
}


def check_samples(work):
    for kind, (channels, digest) in SAMPLES.items():
        path = work / 'data' / 'winding' / '0139' / kind / (INDEX + '.npy')
        a = np.load(path, allow_pickle=False)
        if (a.dtype != np.uint8 or a.shape != (23700, channels)
                or hashlib.sha256(a.tobytes()).hexdigest() != digest):
            raise ValueError('OneSheet sample mismatch for ' + kind)


def combine(original_pred, test, dest, names):
    dest.mkdir()
    selected = {}
    for name in names:
        base = original_pred / (name + '.npz')
        shutil.copyfile(base, dest / ('original_' + name + '.npz'))
        with np.load(base, allow_pickle=False) as original:
            selected[name] = str(original['mode'])
            if selected[name] not in MODES:
                raise ValueError('Unknown original mode')
            for mode in MODES:
                path = test / mode / 'pred' / (name + '.npz')
                chosen = selected[name] == mode
                with np.load(path, allow_pickle=False) as fit:
                    if fit['selected'].item() is not chosen:
                        raise ValueError('Changed pilot selection for ' + name)
                    if chosen and any(not np.array_equal(fit[k], original[k]) for k in ('Q', 'VQ')):
                        raise ValueError('Selected fit changed for ' + name)
                shutil.copyfile(path, dest / (mode + '_' + name + '.npz'))
    return selected


def run(kit_zip, original_pred, test, work, out_csv):
    with (ROOT / 'onesheet.csv').open() as f:
        ref = {r['case']: r for r in csv.DictReader(f) if int(r['size']) <= 80}
    if len(ref) != 13 or any(Path(k).name != k for k in ref):
        raise ValueError('Expected the 13 short cases')
    kit_zip, original_pred, test, work = (p.resolve() for p in (kit_zip, original_pred, test, work))
    work.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp, chdir(work):
        stage = Path(tmp)
        joined = stage / 'inputs'
        selected = combine(original_pred, test, joined, sorted(ref))
        names = sorted(p.stem for p in joined.glob('*.npz'))
        if len(names) != 65:
            raise ValueError('Expected 13 original predictions and 52 fits')
        cutter = load_kit(kit_zip, stage)
        records = list(evaluate(cutter, stage, names, joined))
        check_samples(work)
        if [r['case'] for r in records] != names:
            raise ValueError('Missing or reordered cutter results')
    results = {r.pop('case'): r for r in records}
    rows = []
    for name in sorted(ref):
        baseline = results['original_' + name]
        if any(str(value) != ref[name][key] for key, value in baseline.items()):
            raise ValueError('Published cutter result changed for ' + name)
        for mode in MODES:
            result = results[mode + '_' + name]
            chosen = int(selected[name] == mode)
            if chosen and result != baseline:
                raise ValueError('Selected result changed for ' + name)
            rows.append(dict(case=name, mode=mode, selected=chosen, **result))
    with out_csv.open('x', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('kit_zip', 'original_pred', 'test', 'work', 'out_csv'):
        p.add_argument(key, type=Path)
    run(**vars(p.parse_args()))
