"""Run both stages locally from one registered PHerc. 139 GrowPatch run."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time

from export import VOLUME, HERE, edge, read, masks, export
from apply import apply
from fetch_edges import retrieve, read_chunk


def stage(ct,band,online):
    original=json.loads((HERE.parents[1]/'chunks.json').read_bytes())
    for k,v in json.loads((HERE/'new-ct.json').read_bytes()).items():
        if original.setdefault(k,v)!=v:
            raise ValueError('inconsistent public CT pins')
    keys=['2_.zarray']+sorted('2_'+'_'.join(map(str,p)) for p in edge.cover(*edge.bounds(band,2)))
    if len(keys)>256:
        raise ValueError('check registration, requested CT crop exceeds 256 chunks')
    ct.mkdir(exist_ok=True,parents=True)
    def load(key):
        path=ct/key
        if key in original:
            retrieve(key,original[key],ct,not online)
        elif not path.exists() and online:
            # No known hash for a new location. Require all bytes from a
            # successful response. Never treat a missing chunk as background.
            for i in range(4):
                try:
                    data=read_chunk(key,None)
                    if len(data)!=128**3:
                        raise OSError('incomplete CT chunk')
                    break
                except OSError:
                    if i==3:
                        raise
                    time.sleep(2**i)
            with tempfile.NamedTemporaryFile(dir=ct,delete=False) as dest:
                dest.write(data)
            Path(dest.name).replace(path)
        value=sha256(path.read_bytes()).hexdigest()
        if key in original and value!=original[key]:
            raise ValueError('CT data changed while reading')
        return key,value
    with ThreadPoolExecutor(5) as pool:
        pins=dict(pool.map(load,keys))
    return pins,sorted(set(keys)-original.keys())


def execute(run,out,cache,download):
    if (out.exists() or out.is_symlink() or not out.parent.is_dir()
        or any(out.resolve().is_relative_to(p.resolve()) for p in (run,cache))
        or cache.resolve().is_relative_to(run.resolve()) or cache.resolve().is_relative_to(out.resolve())):
        raise ValueError('use a separate cache and a new output folder outside the input')
    _,_,n,q=masks(run/'known.png',run/'area.png',read(run/'surface'))
    if n!=40 or q.shape!=(320,360,3):
        raise ValueError('requires a 320 by 40 seed and 320 by 320 target')
    out.mkdir()
    level=cache/VOLUME/'m7/0'
    ct=cache/VOLUME/'ct'
    apply(run,out/'smooth','139',level,download)
    pins,unverified=stage(ct,q[:,:40].astype(float),download)
    (out/'ct-pins.json').write_text(json.dumps(pins,sort_keys=True,indent=2)+'\n')
    (out/'new-ct-keys.json').write_text(json.dumps(unverified,indent=2)+'\n')
    print(len(unverified),'new CT keys without an earlier published digest')
    return export(out/'smooth',run,ct,out/'candidate',out/'ct-pins.json')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('run','out','cache'):
        p.add_argument(key,type=Path)
    p.add_argument('--download',action='store_true',help='fetch missing public CT and M7 chunks')
    a=p.parse_args()
    r=execute(**vars(a))
    print(r['status'],r['proposal']['changed'],'changed growth vertices')
    print(r['output_sha256'])
    print('Compare the original, smooth and candidate surfaces on CT before accepting an edit.')
