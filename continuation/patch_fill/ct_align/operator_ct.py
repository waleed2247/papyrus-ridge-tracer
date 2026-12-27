"""Opt-in CT alignment for plain native surfaces. All paths use source-grid coordinates.

  python operator_ct.py propose MESH REVIEW CACHE --scan SCAN --center ROW COL --checked-rim [--replace]
  python operator_ct.py preview MESH REVIEW CACHE
  python operator_ct.py accept MESH REVIEW CACHE NEW.tifxyz --reviewed-in-ct

REVIEW must be new. A refusal creates only review.json and exits 3.
CACHE may download blocks of the corresponding public scan. Coordinates are zero-based.
The application cannot verify the scan identity when input metadata omits it.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from accept import plain, require
from ct_sample import SCAN, PITCH_UM, LEVEL
from gallery import pack
from panels import panels
from propose import emit, grow_io, INSIDE
from refine import predict

SCROLL = {v:k for k,v in SCAN.items()}


def separate(*paths):
    for i, path in enumerate(paths):
        for other in paths[:i]:
            a, b = path.resolve(), other.resolve()
            require(not (a.is_relative_to(b) or b.is_relative_to(a)),
                    'use separate folders for mesh, review, cache and output')


def unused(path):
    require(not path.exists() and not path.is_symlink(), 'output exists')


def plan(mesh, cache, scan, center, replace):
    scroll = SCROLL[scan]
    pitch = PITCH_UM[scroll]
    src = plain(mesh, scan, 0, pitch)
    # A swapped native scan can look plausible when old metadata lacks a volume ID.
    require(all(80 <= pitch/s <= 300 for s in src.scale), 'check scan or grid scale')
    r,c = center
    require(type(r) is int and type(c) is int and
            5 <= r < src.xyz.shape[0]-5 and 5 <= c < src.xyz.shape[1]-5,
            'invalid centre or insufficient surrounding grid')
    tile = src.xyz[r-5:r+6,c-5:c+6]
    filled = int(src.valid[r-3:r+4,c-3:c+4].sum())
    require(not filled or replace is True, 'interior contains data. Use --replace to redraw all 49 points')
    require((tile[~INSIDE] >= 0).all(), 'missing rim point')
    base, aligned, report = predict(tile, scroll, cache)
    require(all(np.array_equal(q[~INSIDE], tile[~INSIDE]) for q in (base, aligned)),
            'changed fixed rim')
    weak = [dict(source_rc=[r-5+i,c-5+j],xyz=tile[i,j].tolist()) for i,j in report['weak_rc']]
    rec = dict(method='ct-align-v1', scan=scan, level=0, um_per_voxel=pitch,
               ct_level=LEVEL[scroll], source_center_rc=[r,c], source_files_sha256=src.files,
               valid_interior_replaced=filled, replace=replace, checked_rim=True,
               weak_source=weak, diagnostics=report,
               baseline_xyz_sha256=grow_io.digest(base),
               aligned_xyz_sha256=grow_io.digest(aligned),
               status='REFUSED' if report['flags'] else 'REVIEW ONLY')
    # Refuse non-finite diagnostics even if the flags list happens to be empty.
    json.dumps(rec, allow_nan=False)
    return rec, src, aligned


def propose(mesh, review, cache, scan, center, checked_rim=False, replace=False):
    require(checked_rim is True, 'inspect both rings in CT first')
    separate(mesh, review, cache)
    unused(review)
    rec, src, aligned = plan(mesh, cache, scan, center, replace)
    review.mkdir(parents=True, exist_ok=False)
    if not rec['diagnostics']['flags']:
        emit(review, aligned, src.scale, scan, 0, rec['um_per_voxel'])
        patch = plain(review/'candidate.tifxyz', scan, 0, rec['um_per_voxel'])
        rec['candidate_files_sha256'] = patch.files
    with (review/'review.json').open('x', encoding='utf-8') as f:
        json.dump(rec, f, indent=2, allow_nan=False)
        f.write('\n')
    return rec


def replay(mesh, review, cache):
    separate(mesh, review, cache)
    log = review/'review.json'
    require(not review.is_symlink() and log.is_file() and not log.is_symlink(), 'missing receipt')
    rec = json.loads(log.read_text(encoding='utf-8'), object_pairs_hook=grow_io._object)
    require(rec['status']=='REVIEW ONLY' and not rec['diagnostics']['flags'], 'refused proposal')
    scan, center = rec['scan'], rec['source_center_rc']
    expected, src, aligned = plan(mesh, cache, scan, center, rec['replace'])
    require(not expected['diagnostics']['flags'], 'CT check failed on replay')
    patch = plain(review/'candidate.tifxyz', scan, 0, expected['um_per_voxel'])
    expected['candidate_files_sha256'] = patch.files
    require(rec==expected and patch.scale==src.scale and np.array_equal(aligned, patch.xyz),
            'source, candidate or diagnostics changed. Regenerate and review')
    return src, patch, rec


def preview(mesh, review, cache):
    path = review/'preview.html'
    unused(path)
    src, patch, rec = replay(mesh, review, cache)
    r,c = rec['source_center_rc']
    scroll = SCROLL[rec['scan']]
    # Same joins and shared scan window as the parent preview. No line in the middle XY panel.
    original = np.full((27,27,3), np.nan, dtype=np.float32)
    a,b = max(0,r-13), max(0,c-13)
    crop = src.xyz[a:r+14,b:c+14]
    i,j = a-r+13, b-c+13
    original[i:i+len(crop),j:j+crop.shape[1]] = crop
    original[(original<0).any(-1)] = np.nan
    proposed = original.copy()
    proposed[8:19,8:19] = patch.xyz
    raw = panels(scroll, [original,proposed], patch.xyz[5,5].astype(float), cache)
    raw['surf2'] = raw['surf1']
    raw['surf1'] = abs(np.nan_to_num(raw['surf2'])-np.nan_to_num(raw['surf0']))
    for j in range(3):
        raw[f'l2_{j}'] = raw[f'l1_{j}']
        raw[f'l1_{j}'] = np.empty((0,2,2))
    with TemporaryDirectory() as tmp:
        data = Path(tmp)/'ct.npz'
        np.savez(data, errors=np.array([]), **raw)
        case = pack(data, dict(row=r-5,column=c-5,segment='local'), scroll, 'local')
    template = (HERE.parent/'viewer.template.html').read_text(encoding='utf-8')
    html = template.replace('/*RECORDS*/[]', json.dumps([case],allow_nan=False,separators=(',',':')))
    with path.open('x',encoding='utf-8') as f:
        f.write(html.replace("'Papyrus Ridge'", "'CT-aligned proposal'"))
    return dict(preview=str(path), weak_source=rec['weak_source'])


def accept(mesh, review, cache, out, reviewed_in_ct=False):
    require(reviewed_in_ct is True, 'explicit CT review required')
    separate(mesh, review, cache, out)
    unused(out)
    src, patch, rec = replay(mesh, review, cache)
    scan, pitch = rec['scan'], rec['um_per_voxel']
    r,c = rec['source_center_rc']
    xyz = src.xyz.copy()
    xyz[r-3:r+4,c-3:c+4] = patch.xyz[2:9,2:9]
    active = xyz[(xyz>=0).all(axis=-1)]
    meta = dict(src.meta)
    for k in ('area','area_cm','area_cm2','area_mm2','area_px2','area_vx2','area_voxels','bbox_transformed'):
        meta.pop(k, None)
    meta.update(uuid=str(uuid4()), volume_id=scan, level=0, pitch_um=pitch,
                bbox=[active.min(0).tolist(),active.max(0).tolist()])
    out.mkdir(parents=True, exist_ok=False)
    created = []
    try:
        for i,axis in enumerate('xyz'):
            path = out/(axis+'.tif')
            with path.open('xb') as f:
                created.append(path)
                tifffile.imwrite(f, xyz[...,i], metadata=None)
        path = out/'meta.json'
        with path.open('x',encoding='utf-8') as f:
            created.append(path)
            json.dump(meta, f, indent=2, allow_nan=False)
            f.write('\n')
        full = plain(out,scan,0,pitch)
        require(full.meta==meta and np.array_equal(xyz,full.xyz), 'full copy readback failed')
        require(plain(mesh,scan,0,pitch).files==src.files and
                plain(patch.path,scan,0,pitch).files==patch.files, 'source or proposal changed during copy')
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        out.rmdir()
        raise
    return dict(center_rc=[r,c], changed=int((xyz!=src.xyz).any(-1).sum()),
                source_xyz_sha256=src.sha256, output_xyz_sha256=full.sha256,
                candidate_xyz_sha256=patch.sha256, output_uuid=meta['uuid'])


def main():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = p.add_subparsers(required=True)
    for function in (propose, preview, accept):
        q = commands.add_parser(function.__name__, allow_abbrev=False)
        q.set_defaults(run=function)
        for key in ('mesh','review','cache'):
            q.add_argument(key, type=Path)
        if function is propose:
            q.add_argument('--scan', required=True, choices=tuple(SCROLL))
            q.add_argument('--center', nargs=2, type=int, required=True, metavar=('ROW','COL'))
            q.add_argument('--checked-rim', action='store_true', required=True)
            q.add_argument('--replace', action='store_true')
        elif function is accept:
            q.add_argument('out', type=Path)
            q.add_argument('--reviewed-in-ct', action='store_true', required=True)
    args = vars(p.parse_args())
    action = args.pop('run')
    try:
        result = action(**args)
    except (ValueError, RuntimeError, KeyError, TypeError, OSError) as e:
        p.error(str(e))
    print(json.dumps(result, allow_nan=False, indent=2))
    if result.get('status')=='REFUSED':
        print('Refused. Inspect review.json and recheck the boundary in CT.', file=sys.stderr)
        return 3
    return 0


if __name__=='__main__':
    sys.exit(main())
