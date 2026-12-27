"""Integration checks on four old development regions. Never use study outcomes.

Run python check_cli.py WORKSPACE CACHE after the parent fetch.py WORKSPACE.
All writes except CT caching are to temporary copies. Review flags exercise
the software path only. No human judgment or timing result is asserted.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import tifffile

from operator_ct import SCAN, INSIDE, require, predict
from accept import PLAIN
from check import hashes, read_xyz

CLI = Path(__file__).with_name('operator_ct.py').resolve()


def invoke(*args, code=0, message=''):
    p = subprocess.run([sys.executable,'-B',str(CLI),*map(str,args)], capture_output=True,text=True)
    require(p.returncode==code and message in p.stderr, f'unexpected exit {p.returncode}: {p.stderr}')
    if code in (0,3):
        return json.loads(p.stdout)


def example(source, cache, tmp, scroll, good, bad):
    mesh = tmp/'source.tifxyz'
    mesh.mkdir()
    for name in PLAIN:
        shutil.copyfile(source/name,mesh/name)
    source_files = hashes(mesh)
    xyz = read_xyz(mesh)
    r,c = good
    tile = xyz[r-5:r+6,c-5:c+6].copy()
    base, aligned, info = predict(tile,scroll,cache)
    require(not info['flags'] and np.array_equal(tile[~INSIDE],aligned[~INSIDE]) and
            not np.array_equal(base,aligned), 'expected a changed development example with intact rim')
    review, blocked, out = tmp/'review', tmp/'blocked', tmp/'copy.tifxyz'
    create = ['propose',mesh,review,cache,'--scan',SCAN[scroll],'--center',*good]
    approve = ['accept',mesh,review,cache,out]
    sign = '--reviewed-in-ct'
    invoke(*create,'--replace',code=2,message='--checked-rim')
    invoke(*create,'--checked-rim',code=2,message='interior contains data')
    invoke(*create,'--checked-rim','--replace','--guide',1,2,3,code=2,message='unrecognized')
    require(not review.exists(), 'unexpected proposal')
    receipt = invoke(*create,'--checked-rim','--replace')
    require(receipt['status']=='REVIEW ONLY' and receipt['valid_interior_replaced']==49 and
            receipt['diagnostics']==info and np.array_equal(read_xyz(review/'candidate.tifxyz'),aligned),
            'wrong proposal')
    invoke(*create,'--checked-rim','--replace',code=2,message='output exists')
    invoke(*approve,code=2,message=sign)
    denied = invoke('propose',mesh,blocked,cache,'--scan',SCAN[scroll],'--center',*bad,
                    '--replace','--checked-rim',code=3,message='Refused')
    require(denied['status']=='REFUSED' and 'gap_on_inner_ring' in denied['diagnostics']['flags']
            and denied['weak_source'] and denied==json.loads((blocked/'review.json').read_text())
            and set(blocked.iterdir())=={blocked/'review.json'}, 'warning failed to block export')
    for point in denied['weak_source']:
        require(xyz[tuple(point['source_rc'])].tolist()==point['xyz'], 'wrong weak coordinate')
    invoke('accept',mesh,blocked,cache,out,sign,code=2,message='refused proposal')
    invoke('preview',mesh,review,cache)
    view = (review/'preview.html').read_text(encoding='utf-8')
    require('CT-aligned proposal' in view and 'data:image/png' in view, 'preview failed')
    invoke('preview',mesh,review,cache,code=2,message='output exists')
    before = hashes(review)
    meta = mesh/'meta.json'
    old = meta.read_bytes()
    meta.write_bytes(old+b' ')
    invoke(*approve,sign,code=2,message='changed')
    meta.write_bytes(old)
    flag = mesh/'mask.tif'
    tifffile.imwrite(flag, xyz[...,0]>=0, metadata=None)
    invoke(*approve,sign,code=2,message='four-file')
    flag.unlink()
    log = review/'review.json'
    old = log.read_bytes()
    edited = json.loads(old)
    edited['diagnostics']['weak_count']+=1
    log.write_text(json.dumps(edited))
    invoke(*approve,sign,code=2,message='changed')
    log.write_bytes(old)
    plane = review/'candidate.tifxyz'/'x.tif'
    old = plane.read_bytes()
    tifffile.imwrite(plane,tile[...,0],metadata=None)
    invoke(*approve,sign,code=2,message='changed')
    plane.write_bytes(old)
    require(not out.exists(), 'refusal wrote output')
    result = invoke(*approve,sign)
    expected = xyz.copy()
    expected[r-3:r+4,c-3:c+4] = aligned[2:9,2:9]
    meta = json.loads((out/'meta.json').read_text())
    require(np.array_equal(read_xyz(out),expected) and {f.name for f in out.iterdir()}==PLAIN and
            result['output_uuid']==meta['uuid']!=json.loads((mesh/'meta.json').read_text()).get('uuid'),
            'full-surface round trip failed')
    final = hashes(out)
    invoke(*approve,sign,code=2,message='output exists')
    require(hashes(mesh)==source_files and hashes(review)==before and hashes(out)==final,
            'input, proposal or existing full copy changed')
    # Withhold the same real development interior on a temporary copy.
    for key in 'xyz':
        plane = mesh/(key+'.tif')
        a = tifffile.imread(plane)
        a[r-3:r+4,c-3:c+4] = -1
        tifffile.imwrite(plane,a,metadata=None)
    empty = tmp/'hole'
    logged = invoke('propose',mesh,empty,cache,'--scan',SCAN[scroll],'--center',*good,'--checked-rim')
    require(logged['valid_interior_replaced']==0 and
            np.array_equal(read_xyz(empty/'candidate.tifxyz'),aligned), 'interior leaked into proposal')
    print(scroll, 'proposal, diagnostics, refusal, preview, replay and full copy passed', flush=True)


if __name__=='__main__':
    root, cache = map(Path,sys.argv[1:])
    for src, sc, good, bad in [(root/'meshgp/20231022170901','paris',(41,871),(217,1300)),
                               (root/'mesh1667','1667',(397,7996),(210,7534))]:
        with TemporaryDirectory() as directory:
            example(src,cache,Path(directory),sc,good,bad)
