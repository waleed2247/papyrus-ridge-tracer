"""Temporary CLI integration checks. No CT signoff or participant data is recorded."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import tifffile

from accept import PLAIN, apply_review
from check import hashes, load, read_xyz, require
from evaluate import receipt
from propose import run

HERE=Path(__file__).resolve().parent


def main(root,tiles,tmp):
    require(receipt(tiles)==json.loads((HERE/'lock.json').read_text()),'wrong benchmark')
    rec=json.loads((tiles/'results.json').read_text())['paris']['0']['examples']['typical']
    r,c=int(rec['row'])+5,int(rec['column'])+5
    mesh=tmp/'source.tifxyz'
    mesh.mkdir()
    for name in PLAIN:
        shutil.copyfile(root/'meshgp'/rec['segment']/name,mesh/name)
    orig=read_xyz(mesh)
    meta=json.loads((mesh/'meta.json').read_text())
    source=hashes(mesh)
    review,out=tmp/'review',tmp/'copy.tifxyz'
    run(mesh,review,[r,c],'20230205180739',0,7.91,True,replace=True)
    before=hashes(review)

    def refuse(why,sign=True,dest=out):
        try:
            apply_review(mesh,review,dest,sign)
        except ValueError as e:
            require(why in str(e), str(e))
            return
        raise AssertionError('expected refusal '+why)

    cmd=[sys.executable,'-B',str(HERE/'accept.py'),str(mesh),str(review),str(out)]
    denied=subprocess.run(cmd,capture_output=True,text=True)
    require(denied.returncode!=0 and '--reviewed-in-ct' in denied.stderr,'signoff required')
    refuse('explicit CT',False)
    meta_file=mesh/'meta.json'
    original=meta_file.read_bytes()
    meta_file.write_bytes(original+b' ')
    refuse('input changed')
    meta_file.write_bytes(original)
    tifffile.imwrite(mesh/'mask.tif',np.zeros(orig.shape[:2],dtype='u1'),metadata=None)
    refuse('four-file')
    (mesh/'mask.tif').unlink()
    path=mesh/'x.tif'
    raw=path.read_bytes()
    altered=orig[...,0].copy()
    altered[r,c]+=1
    tifffile.imwrite(path,altered,metadata=None)
    refuse('input changed')
    path.write_bytes(raw)
    receipt_file=review/'review.json'
    raw=receipt_file.read_bytes()
    log=json.loads(raw)
    log['source_top_left_rc'][0]+=1
    receipt_file.write_text(json.dumps(log))
    refuse('invalid region')
    log['source_top_left_rc'][0]-=1
    log['candidate_xyz_sha256']='0'*64
    receipt_file.write_text(json.dumps(log))
    refuse('candidate changed')
    log=json.loads(raw)
    log['guide_xyz']=orig[r,c].tolist()
    receipt_file.write_text(json.dumps(log))
    refuse('proposal replay mismatch')
    receipt_file.write_bytes(raw)
    require(not out.exists(),'refused run created output')
    passed=subprocess.run(cmd+['--reviewed-in-ct'],capture_output=True,text=True)
    require(passed.returncode==0,passed.stderr)
    output=json.loads(passed.stdout)
    expected=orig.copy()
    expected[r-3:r+4,c-3:c+4]=load(tiles,'paris-ridge-0')[rec['id']]
    require(np.array_equal(read_xyz(out),expected),'full export or untouched cells changed')
    updated=json.loads((out/'meta.json').read_text())
    active=expected[(expected>=0).all(-1)]
    require(updated['bbox']==[active.min(0).tolist(),active.max(0).tolist()]
            and updated['uuid']==output['output_uuid']!=meta.get('uuid')
            and updated['scale']==meta['scale'],'output metadata mismatch')
    done=hashes(out)
    refuse('output exists')
    require(hashes(out)==done and hashes(mesh)==source and hashes(review)==before,
            'source, proposal or existing output modified')
    print('Full Paris replacement verified. Refusal and no-overwrite checks passed.')

    # Repeat with a genuine missing sentinel and an exact centre supplied only for the test.
    for axis in 'xyz':
        t=mesh/(axis+'.tif')
        a=tifffile.imread(t)
        a[r-3:r+4,c-3:c+4]=-1
        tifffile.imwrite(t,a,metadata=None)
    source=hashes(mesh)
    guide=orig[r,c].tolist()
    review,out=tmp/'guided',tmp/'guided.tifxyz'
    run(mesh,review,[r,c],'20230205180739',0,7.91,True,guide=guide)
    second=apply_review(mesh,review,out,True)
    expected[r-3:r+4,c-3:c+4]=load(tiles,'paris-ridge-1')[rec['id']]
    require(np.array_equal(read_xyz(out),expected) and hashes(mesh)==source and
            second['num_changed']==49 and second['output_uuid']!=output['output_uuid'],
            'guided hole fill failed')
    print('All 49 missing positions restored with the fixed guide. Remaining vertices unchanged.')


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('python test_accept.py WORKSPACE WORKSPACE/tiles')
    with TemporaryDirectory() as folder:
        main(Path(sys.argv[1]),Path(sys.argv[2]),Path(folder))
