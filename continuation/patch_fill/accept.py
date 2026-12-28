"""Copy a reviewed 7x7 proposal into a new, plain full-size TIFXYZ surface."""
import argparse
import json
import math
from pathlib import Path
import uuid

import numpy as np
import tifffile

from propose import candidate, grow_io, INSIDE

PLAIN = {'meta.json', 'x.tif', 'y.tif', 'z.tif'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def plain(path, scan, level, pitch):
    require(not path.is_symlink() and path.is_dir() and
            {f.name for f in path.iterdir()} == PLAIN,
            'requires a plain four-file TIFXYZ without sidecars or extra channels')
    return grow_io.read(path, volume=scan, level=level, pitch_um=pitch)


def apply_review(mesh, review, out, reviewed_in_ct=False):
    """Only an explicitly reviewed, unchanged proposal may be copied."""
    require(reviewed_in_ct is True, 'explicit CT review required')
    mesh, review, out = map(Path, (mesh, review, out))
    require(not out.is_symlink() and not out.exists(), 'output exists')
    require(not any(out.resolve().is_relative_to(d.resolve()) for d in (mesh,review)),
            'output must be outside source and review')
    log = review/'review.json'
    require(not log.is_symlink() and log.is_file(), 'review receipt missing')
    rec = json.loads(log.read_text(), object_pairs_hook=grow_io._object)
    json.dumps(rec, allow_nan=False)
    scan, level, pitch = rec['scan'], rec['level'], rec['um_per_voxel']
    require(isinstance(scan,str) and scan.strip() and type(level) is int and level>=0
            and type(pitch) in (float,int) and math.isfinite(pitch) and pitch>0,
            'invalid scan metadata')
    native = {'20230205180739':7.91, '20251217075048':2.399}.get(scan)
    require(native is None or (level==0 and np.isclose(pitch,native,rtol=1e-5,atol=0)),
            'inconsistent native scan frame')
    require(rec.get('omitted_channels')==[], 'protected or omitted channels')
    src = plain(mesh,scan,level,pitch)
    require(rec.get('source_files_sha256')==src.files and src.sha256==rec['source_xyz_sha256'],
            'input changed or missing source file hashes. Regenerate and review')
    patch = plain(review/'candidate.tifxyz',scan,level,pitch)
    require(patch.scale==src.scale and patch.xyz.shape==(11,11,3) and
            patch.sha256==rec['candidate_xyz_sha256'], 'candidate changed')
    require(patch.meta.get('volume_id')==scan and patch.meta.get('level')==level
            and patch.meta.get('pitch_um')==pitch, 'candidate frame mismatch')
    r,c = rec['source_center_rc']
    require(type(r) is int and type(c) is int and 5<=r<src.xyz.shape[0]-5
            and 5<=c<src.xyz.shape[1]-5 and rec['source_top_left_rc']==[r-5,c-5],
            'invalid region')
    tile = src.xyz[r-5:r+6,c-5:c+6]
    gaps_only=rec.get('gaps_only',False)
    require(type(gaps_only) is bool, 'invalid repair mode')
    require((0 if gaps_only else int(src.valid[r-3:r+4,c-3:c+4].sum()))==rec['valid_interior_replaced'],
            'incorrect replacement count')
    proposed,_ = candidate(tile,pitch,rec['guide_xyz'],gaps_only)
    require(np.array_equal(proposed,patch.xyz) and
            np.array_equal(proposed[~INSIDE],tile[~INSIDE]), 'proposal replay mismatch')

    xyz = src.xyz.copy()
    xyz[r-3:r+4,c-3:c+4] = proposed[2:9,2:9]
    if gaps_only:
        # All points outside the patch are unchanged by construction.
        kept=(tile>=0).all(-1)
        require(np.array_equal(tile[kept],proposed[kept]), 'existing vertex changed')
    valid = src.valid.copy()
    valid[r-3:r+4,c-3:c+4] = True
    active = xyz[valid]
    meta = dict(src.meta)
    for key in ('area','area_cm','area_cm2','area_mm2','area_px2','area_vx2',
                'area_voxels','bbox_transformed'):
        meta.pop(key,None)
    meta.update(uuid=str(uuid.uuid4()), volume_id=scan, level=level, pitch_um=pitch,
                bbox=[active.min(0).tolist(),active.max(0).tolist()])
    # Exclusive directory creation and metadata last. Remove only files created here on failure.
    out.mkdir(parents=True,exist_ok=False)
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
            json.dump(meta,f,indent=2,allow_nan=False)
            f.write('\n')
        check = plain(out,scan,level,pitch)
        require(np.array_equal(check.xyz,xyz) and np.array_equal(check.valid,valid)
                and check.sha256==grow_io.digest(xyz) and check.meta==meta, 'full readback failed')
        require(plain(mesh,scan,level,pitch).files==src.files, 'source changed during copy')
        require(plain(review/'candidate.tifxyz',scan,level,pitch).files==patch.files,
                'candidate changed during copy')
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        out.rmdir()
        raise
    return dict(source_xyz_sha256=src.sha256,candidate_xyz_sha256=patch.sha256,
                output_xyz_sha256=check.sha256,output_uuid=meta['uuid'],
                center_rc=[r,c],num_changed=int((xyz!=src.xyz).any(-1).sum()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('mesh','review','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--reviewed-in-ct',action='store_true',required=True,
                   help='I checked the proposal and both fixed rings against CT')
    print(json.dumps(apply_review(**vars(p.parse_args())),indent=2))
