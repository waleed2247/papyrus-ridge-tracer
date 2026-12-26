"""Run Ekanem's pinned solver unchanged. Prepare every chart from real M7 bytes."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import itertools
import json
import tempfile
import time
import sys
import numpy as np
import numcodecs
from selective import HERE
from refine import masks,read

SCRIPTS = {'growbench_geometry.py':'b16d6332021efd3e434912edc9dfa8844cefd7f5ce4ef07c656bc68c702096da',
 'growbench_recover.py':'5e46ae2d11bb63724f0ad90f1b9cebb4f901925937e6a5a10c9c3d9ef513e9b8',
 'growbench_tiled_blend.py':'87360fc5c27a02fa4aa720fbbf72b4f09d6817a4f739e278af59ee885ae2148d'}


def upstream(folder):
    for file,digest in SCRIPTS.items():
        code=(folder/file).read_bytes().replace(b'\r\n',b'\n').rstrip()+b'\n'
        if sha256(code).hexdigest()!=digest:
            raise ValueError('use pinned version of '+file)
    sys.path.insert(0,str(folder.resolve()))
    import growbench_tiled_blend as tb
    for name in SCRIPTS:
        if Path(sys.modules[name[:-3]].__file__).resolve()!=(folder/name).resolve():
            raise ValueError('wrong solver import')
    return tb


def foreground(path,level,sites):
    header=(level/'.zarray').read_bytes()
    if sha256(header).hexdigest()!='bfa5674dd57fdfc8f1c1a19b48374797227ac7d27c899a0d4bdb7105c8cbe730':
        raise ValueError('wrong M7 header')
    seeds=np.floor([s['seed_xyz'][::-1] for s in sites]).astype(int)
    lo,hi=seeds.min(0)-112,seeds.max(0)+113
    # Only omitted bounding-box corners are zero. Every chart is entirely present.
    chunks=set()
    for s in seeds:
        chunks.update(itertools.product(*(range(a,b+1) for a,b in zip((s-112)//192,(s+112)//192))))
    vol=np.lib.format.open_memmap(path,mode='w+',dtype='uint8',shape=tuple(map(int,hi-lo)))
    hashes={'.zarray':sha256(header).hexdigest()}
    def box(a,b):
        return tuple(map(slice,a,b))
    for key in sorted(chunks):
        name='/'.join(map(str,key))
        raw=(level/name).read_bytes()
        hashes[name]=sha256(raw).hexdigest()
        data=np.frombuffer(numcodecs.Blosc().decode(raw),dtype='uint8').reshape((192,)*3)
        p=np.array(key)*192
        a,b=np.maximum(lo,p),np.minimum(hi,p+192)
        vol[box(a-lo,b-lo)]=data[box(a-p,b-p)]
    vol.flush()
    if vol.max()!=255:
        raise ValueError('verify complete-volume normalization')
    return lo[::-1].tolist(),hashes


def run(args):
    tb=upstream(args.scripts)
    folder=args.run
    _,_,k,full=masks(folder/'known.png',folder/'area.png',read(folder/'surface'))
    if k!=40 or full.shape!=(320,360,3):
        raise ValueError('expected a full registered run')
    q=full[152:168].astype(float)
    valid=np.ones(q.shape[:2],bool)
    sites,_,_=tb.tile_seeds(q,valid,32)
    if not sites:
        raise ValueError('no tile centres')
    if args.out.exists():
        raise FileExistsError(args.out)
    started=time.perf_counter()
    with tempfile.TemporaryDirectory(dir=args.temp) as d:
        file=Path(d)/'volume.npy'
        origin,hashes=foreground(file,args.level,sites)
        ready=time.perf_counter()
        print('prepared',len(sites),'sites',len(hashes)-1,'chunks',origin,flush=True)
        out,ok,_,report=tb.tiled_blend(q,valid,file,origin,spacing_vox=32,mode='shared',workers=1)
        end=time.perf_counter()
        del tb._VOLUME
    factor=report['upsample']
    if not ok.all() or not np.isfinite(out).all() or not (out>0).all() or report['tiles']!=len(sites):
        raise ValueError('incomplete mesh')
    stock,_=tb.upsample(q,valid,factor)
    edge=(k-1)*factor+1
    report.update(prep_s=round(ready-started,4),solve_s=round(end-ready,4),
                  checked_changes_restored=int((out[:,:edge]!=stock[:,:edge]).any(2).sum()),
                  input_sha256=sha256(q.astype('<f4').tobytes()).hexdigest())
    out[:,:edge]=stock[:,:edge]
    result=out.astype('<f4')
    report.update(output_sha256=sha256(result.tobytes()).hexdigest())
    args.out.mkdir()
    np.save(args.out/'blend.npy',result)
    (args.out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    (args.out/'support.json').write_text(json.dumps(hashes,indent=2,sort_keys=True)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    parser=ArgumentParser()
    for name in ['scripts','run','level','out']:
        parser.add_argument(name,type=Path)
    parser.add_argument('--temp',type=Path)
    run(parser.parse_args())
