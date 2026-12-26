"""Apply the pinned OneSheet clean kit's PHerc0332 field and cutter routines.

Each patches/ID/{x,y,z}.tif is a 10 by 20 sampled grid in scan 20251211183505
level-2 voxels (9.596 um). Columns 0..9 are the known strip. Missing sampled
positions are (-1,-1,-1). A border of three invalid vertices on each side
restores the gradient boundary condition from the PHerc0139 experiment.
"""
import argparse
from contextlib import chdir
import csv
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

KIT = '7248bc3f66b118582e000ba22760084a9781eb51f692218da9b7ec3cb27effcc'
SCAN = 'PHerc0332'


def toolkit(archive, tmp):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != KIT:
        raise ValueError('Expected OneSheet v0.19.0 onesheet-clean.zip')
    with ZipFile(archive) as z:
        z.extractall(tmp)
    folder = Path(tmp) / 'onesheet-clean'
    sys.path.insert(0, str(folder))
    import clean_mesh as kit
    import piece_io
    import slip_field
    for module in (kit,piece_io,slip_field):
        if Path(module.__file__).resolve().parent != folder:
            raise ValueError('Unexpected kit module')
    return kit, piece_io


def grids(piece_io, root, border):
    out = {}
    for patch in sorted(p.parent for p in root.glob('*/x.tif')):
        # These grids have already been sampled. No downsampling or registration.
        xyz = piece_io.coordinates(patch, (patch/'mask.tif').exists(), strict=True)
        valid = np.isfinite(xyz).all(-1)
        if (xyz.shape != (10,20,3) or not valid[:,:10].all()
                or (xyz[valid] <= 0).any()):
            raise ValueError('Unexpected PHerc0332 patch '+patch.name)
        if border:
            xyz = np.pad(xyz, ((3,3),(3,3),(0,0)), constant_values=np.nan)
        out[patch.name] = xyz
    if not out:
        raise ValueError('No sampled TIFF grids')
    return out


def classify(kit, name, xyz, normals, sheets, border):
    n = 3 if border else 0
    valid = np.isfinite(xyz).all(-1)
    seed = valid & (np.arange(xyz.shape[1]) < 10+n)
    growth = valid & ~seed
    trusted = kit.trusted(xyz, normals) & np.isfinite(sheets)
    eligible = kit.quad_mask(kit.footprint(xyz))
    refusal = 2*int(trusted.sum()) < int(valid.sum()) or not eligible.any()
    kept = None if refusal else kit.quad_mask(kit.clean(xyz, normals, sheets))
    if kept is not None and (kept & ~eligible).any():
        raise ValueError('Retention outside footprint')
    digest = hashlib.sha256()
    for arr in (xyz, normals, sheets):
        digest.update(np.ascontiguousarray(np.nan_to_num(arr, nan=-1e6)).tobytes())
    out = dict(patch=name,vertices=int(valid.sum()),trusted=int(trusted.sum()),
               refused=int(refusal),border=n,fields_sha256=digest.hexdigest())
    a = eligible & kit.quad_mask(seed)
    b = eligible & kit.quad_mask(growth)
    for region, mask in [('full',eligible), ('seed',a), ('mixed',eligible & ~(a|b)), ('growth',b)]:
        total = int(mask.sum())
        count = None if refusal else int((mask & kept).sum())
        status = ('refused' if refusal and region=='full' else
                  'unknown' if refusal or not total else
                  'flag' if 5*count < 4*total else 'pass')
        out[region+'_quads'] = total
        out[region+'_kept'] = '' if refusal else count
        out[region+'_decision'] = status
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('patches', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('--cache', type=Path, required=True)
    cli.add_argument('--kit', type=Path, default=Path(__file__).with_name('onesheet-clean.zip'))
    cli.add_argument('--invalid-border', action='store_true')
    args = cli.parse_args()
    if args.out.exists():
        cli.error('Choose a new output file')
    args.cache.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        kit, piece_io = toolkit(args.kit, tmp)
        patches = grids(piece_io, args.patches, args.invalid_border)
        with chdir(args.cache):
            rows = [classify(kit, *row, args.invalid_border)
                    for row in kit.lasagna(patches, SCAN)]
    if list(patches)!=[r['patch'] for r in rows]:
        raise ValueError('Unexpected patch identity')
    with args.out.open('x',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('Wrote',len(rows),'rows to',args.out)


if __name__=='__main__':
    main()
