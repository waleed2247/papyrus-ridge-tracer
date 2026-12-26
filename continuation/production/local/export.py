"""Propose a separate PHerc. 139 local repair from a smooth edit and offline CT."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ct_fits import forecasts, edge
from refine import masks, read, SCANS
from repair import proposal
from verify import inspect

VOLUME, LEVEL, PITCH, SHAPE, _ = SCANS['139']
CHECKS = ('new_folds','reversals','new_collapsed_edges','new_degenerate_faces',
          'touched_degenerate_faces','severe_strain')


def digest(grid):
    return sha256(grid.astype('<f4',copy=False).tobytes()).hexdigest()


def inputs(smooth, run):
    info = run/'report.json'
    if info.exists():
        report = json.loads(info.read_bytes())
        if report.get('growpatch_failed') or not 0 < float(report['covered']) <= 1:
            raise ValueError('failed or fully bridged GrowPatch input')
    raw = read(run/'surface')
    source = read(smooth/'surface.tifxyz')
    parts = (run/'known.png',run/'area.png')
    _, _, _, original = masks(*parts,raw)
    _, active, known, base = masks(*parts,source)
    if base.shape!=(320,360,3) or known!=40 or not np.array_equal(original[:,:40],base[:,:40]):
        raise ValueError('expected identical 320 by 40 seeds and 320 by 320 growth')
    data = (smooth/'audit.json').read_bytes()
    audit = json.loads(data)
    delta = np.linalg.norm(base.astype(float)-original,axis=-1)
    expected = dict(mode='smooth',volume=VOLUME,level=LEVEL,pitch_um=PITCH,seed_vertices=12800,
                    input_sha256=digest(original),output_sha256=digest(base),
                    updated=int((delta>0).sum()),max_displacement_voxels=float(delta.max()))
    if any(audit.get(k)!=v for k,v in expected.items()) or delta.max()>2:
        raise ValueError('smooth audit mismatch or change beyond two voxels')
    return source, active, base, expected['input_sha256'], sha256(data).hexdigest()


def support(band, cache, manifest):
    supplied = json.loads(manifest.read_bytes()) if manifest else None
    if manifest and not isinstance(supplied,dict):
        raise ValueError('expected CT digest object')
    pins = {}
    for pos in edge.cover(*edge.bounds(band,2)):
        key = '2_'+'_'.join(map(str,pos))
        file = cache/key
        if file.stat().st_size != 128**3:
            raise ValueError('incorrect CT chunk size '+key)
        actual = sha256(file.read_bytes()).hexdigest()
        if supplied is not None and supplied.get(key)!=actual:
            raise ValueError('missing or mismatched CT pin '+key)
        pins[key] = actual
    return pins


def export(smooth, run, cache, out, pins=None):
    if (out.exists() or out.is_symlink() or
            any(out.resolve().is_relative_to(p.resolve()) for p in (run,smooth,cache))):
        raise ValueError('choose a fresh output directory outside the inputs')
    if not cache.is_dir():
        raise ValueError('missing local CT cache')
    source, active, base, raw_sha, audit_sha = inputs(smooth,run)
    if (base >= np.asarray(SHAPE[::-1])).any():
        raise ValueError('coordinates outside scan')
    band = base[:,:40].astype(float)
    hashes = support(band,cache,pins)
    wide, transport = forecasts(band,cache,hashes)
    new, log = proposal(base,wide,transport)
    checked = inspect(base,new)
    if (any(checked[key] for key in CHECKS) or checked['changed']!=log['changed']
            or not np.array_equal(new[:,:40],band) or not np.array_equal(new[:,136:],base[:,136:])
            or not (new>0).all() or (new>=np.asarray(SHAPE[::-1])).any()):
        raise ValueError('unsafe proposal, no output written')
    status = 'review' if log['changed'] else ('refused' if log['guard_steps']<0 else 'unchanged')
    record = dict(volume=VOLUME,level=LEVEL,pitch_um=PITCH,mode='local',status=status,
                  seed_vertices=12800,growpatch_sha256=raw_sha,smooth_audit_sha256=audit_sha,
                  input_sha256=digest(base),output_sha256=digest(new),wide_sha256=digest(wide),
                  transport_sha256=digest(transport),ct_manifest_supplied=pins is not None,
                  ct_chunks=hashes,proposal=log,geometry=checked)
    padded = source.copy()
    padded[active] = new.reshape(-1,3)
    offset = np.linalg.norm(padded.astype(float)-source,axis=2).astype('<f4')
    xyz = padded[active]
    meta = dict(format='tifxyz',type='seg',volume=VOLUME,level=LEVEL,
                scale=[PITCH/47.46]*2,bbox=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    out.mkdir()
    folder = out/'surface.tifxyz'
    folder.mkdir()
    for i,axis in enumerate('xyz'):
        tifffile.imwrite(folder/(axis+'.tif'),padded[...,i],metadata=None)
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    tifffile.imwrite(out/'shift_vox.tif',offset,metadata=None)
    if (not np.array_equal(read(folder),padded)
            or not np.array_equal(tifffile.imread(out/'shift_vox.tif'),offset)):
        raise ValueError('output readback failed, discard incomplete directory')
    (out/'audit.json').write_text(json.dumps(record,allow_nan=False,indent=2,sort_keys=True)+'\n')
    return record


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('smooth',type=Path,help='prior smooth output from apply.py')
    parser.add_argument('run',type=Path,help='registered GrowPatch run with original surface and both masks')
    parser.add_argument('cache',type=Path,help='local PHerc. 139 CT chunk directory')
    parser.add_argument('out',type=Path,help='fresh output directory')
    parser.add_argument('--pins',type=Path,help='optional expected CT chunk SHA-256 manifest')
    result = export(**vars(parser.parse_args()))
    print(result['status'],result['proposal']['changed'],'changed growth vertices')
    print('Candidate SHA-256',result['output_sha256'])
    print('Inspect edited regions and boundaries in CT. No original surface was replaced.')
