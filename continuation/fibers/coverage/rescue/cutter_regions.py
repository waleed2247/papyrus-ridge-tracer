"""Partition decisions from the full cutter run by the four corners of each quad."""
import argparse
from contextlib import chdir
import csv
import hashlib
from pathlib import Path
import tempfile

import numpy as np

import cutter
from onesheet_check import tif_grid

HERE = Path(__file__).resolve().parent


def split(kit, record, xyz, normals, sheets, known, target):
    # Run the original full mesh through the original cutter before masking.
    seen = np.isfinite(xyz).all(-1)
    trusted = kit.trusted(xyz, normals) & np.isfinite(sheets)
    eligible = kit.quad_mask(kit.footprint(xyz))
    if 2 * trusted.sum() < seen.sum() or not eligible.any():
        raise ValueError('Unexpected refusal in the 52 short fits')
    kept = kit.quad_mask(kit.clean(xyz, normals, sheets))
    fields = hashlib.sha256()
    for a in (xyz, normals, sheets):
        fields.update(np.ascontiguousarray(np.nan_to_num(a, nan=-1e6)).tobytes())
    if (fields.hexdigest() != record['fields_sha256'] or seen.sum() != int(record['vertices'])
            or trusted.sum() != int(record['trusted']) or kept.sum() != int(record['kept'])
            or eligible.sum() != int(record['quads']) or (kept & ~eligible).any()):
        raise ValueError('Cutter replay mismatch')

    if ((known & target).any() or (seen & ~(known | target)).any()
            or (known & ~seen).any() or known.dtype != bool or target.dtype != bool):
        raise ValueError('Inconsistent approved or target mask')
    seed = eligible & kit.quad_mask(known)
    inside = eligible & kit.quad_mask(target)
    touch = eligible & ~kit.quad_mask(~target)
    if not np.array_equal(eligible & ~seed, touch):
        raise ValueError('Incomplete partition')
    mixed = touch & ~inside
    result = {k:record[k] for k in ['case','mode','selected']}
    for key, area in [('all',eligible),('seed',seed),('mixed',mixed),
                      ('target',inside),('touch',touch)]:
        n, k = int(area.sum()), int((kept & area).sum())
        result[key+'_quads'] = n
        result[key+'_kept'] = k
        result[key+'_decision'] = ('flag' if 5*k < 4*n else 'pass') if n else 'unknown'
    if result['all_decision'] != record['decision']:
        raise ValueError('Cutter decision mismatch')
    return result


def run(kit_zip, cases, original_pred, stress, work, out):
    with (HERE/'cutter.csv').open() as f:
        table = list(csv.DictReader(f))
    names = sorted({r['case'] for r in table})
    if (len(names)!=13 or len(table)!=52 or len({(r['case'],r['mode']) for r in table})!=52
            or any(Path(k).name != k for k in names)):
        raise ValueError('Expected 13 cases and 52 fits')
    # Require the same cache as cutter.py, including the same ordered input samples.
    cutter.check_samples(work)
    rows = []
    with tempfile.TemporaryDirectory(dir=work) as tmp, chdir(work):
        root = Path(tmp)
        dest = root/'inputs'
        selected = cutter.combine(original_pred, stress, dest, names)
        kit = cutter.load_kit(kit_zip, root)
        own, grids = {}, {}
        for p in sorted(dest.glob('*.npz')):
            path = root/p.stem
            tif_grid(p, path)
            name, points = kit.mesh(str(path), 'PHerc0139', own)
            grids[name] = points
        pts = np.vstack([q[np.isfinite(q).all(-1)] for q in grids.values()])
        indices = np.rint(pts[:, ::-1]/4).astype(np.int32)
        if hashlib.sha256(indices).hexdigest() != cutter.INDEX:
            raise ValueError('Different field sampling coordinates')
        values = {k:(p,n,s) for k,p,n,s in kit.lasagna(grids, 'PHerc0139')}
        for r in table:
            name, mode = r['case'], r['mode']
            if int(r['selected']) != int(selected[name] == mode):
                raise ValueError('Changed pilot selection')
            with np.load(cases/name/'arrays.npz',allow_pickle=False) as trial:
                known, target = trial['K'][::4,::4], trial['S'][::4,::4]
            row = split(kit, r, *values[mode+'_'+name], known, target)
            if selected[name] == mode and row != split(
                    kit, r, *values['original_'+name], known, target):
                raise ValueError('Original and selected retention differ')
            rows.append(row)
    with out.open('x',newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('kit_zip','cases','original_pred','stress','work','out'):
        cli.add_argument(key,type=Path)
    run(**{k:v.resolve() for k,v in vars(cli.parse_args()).items()})
