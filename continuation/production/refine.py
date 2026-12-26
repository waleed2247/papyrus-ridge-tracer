"""Experimental normal update for registered PHerc. 139 and 332 GrowPatch strips."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import tifffile

from snap import samples,snap
from coherent import coherent
from fetch_support import keys,fetch,BASE

PITCH=9.362
SCALE=PITCH/47.46


SCANS={
    '139': ('20250728140407',0,PITCH,(20974,6621,6621),BASE),
    '332': ('20251211183505',2,9.596,(8398,3941,3941),
            'https://vesuvius-challenge-open-data.s3.amazonaws.com/'
            'PHerc0332/representations/predictions/surfaces/'
            '20251211183505-surface-20260413222639-surface-m7-L2-th0.2.zarr/0/'),
}


def read(folder,scan='139'):
    volume,level,pitch,_,_=SCANS[scan]
    meta=json.loads((folder/'meta.json').read_bytes())
    if (meta.get('format')!='tifxyz' or np.shape(meta.get('scale'))!=(2,)
            or not np.allclose(meta['scale'],[pitch/47.46]*2,rtol=1e-5,atol=0)):
        raise ValueError('expected grid spacing of 47.46 micrometers')
    if ('level' in meta and meta['level']!=level) or ('volume' in meta and
            str(meta['volume'])!=volume):
        raise ValueError('unexpected scan registration')
    q=np.stack([tifffile.imread(folder/(k+'.tif')) for k in 'xyz'],-1)
    if q.ndim!=3 or q.dtype!=np.float32 or not np.isfinite(q).all():
        raise ValueError('expected complete float32 coordinates')
    return q


def masks(known,area,q):
    k,s=(np.asarray(Image.open(f)) for f in (known,area))
    if (k.shape!=q.shape[:2] or s.shape!=k.shape or
            not np.isin(k,[0,1,255]).all() or not np.isin(s,[0,1,255]).all()):
        raise ValueError('invalid binary masks')
    k,s=k>0,s>0
    if not k.any() or not s.any() or np.any(k&s):
        raise ValueError('masks empty or overlapping')
    union=k|s
    if not np.array_equal((q>0).all(2),union) or not (q[~union]==-1).all():
        raise ValueError('surface and mask footprints differ')
    i,j=np.where(union)
    height,width=int(np.ptp(i))+1,int(np.ptp(j))+1
    if (union.sum()!=height*width or max(height,width)>512 or
            min(height,width)<16 or k.sum()%height):
        raise ValueError('expected a filled rectangle up to 512 x 512')
    cols=int(k.sum()//height)
    if cols<8 or not np.array_equal(k[union].reshape(height,width),
                                    np.tile(np.arange(width)<cols,(height,1))):
        raise ValueError('checked band must be on the left')
    return k,union,cols,q[union].reshape(height,width,3)


def main():
    p=ArgumentParser(description=__doc__)
    for name in ('surface','known','area','level','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--mode',choices=('smooth','snap'),required=True)
    p.add_argument('--pins',type=Path,help='require exact M7 manifest from fetch_support.py')
    p.add_argument('--download',action='store_true',help='fetch absent M7 chunks into the local level')
    p.add_argument('--scan',choices=SCANS,default='139')
    result=execute(p.parse_args())
    print(result['mode'],result['output_sha256'])


def execute(args):
    volume,level,pitch,shape,base=SCANS[args.scan]
    if args.out.exists():
        raise ValueError('use a fresh output path')
    q=read(args.surface,args.scan)
    k,foot,n,rect=masks(args.known,args.area,q)
    manifest=json.loads(args.pins.read_bytes()) if args.pins else None
    need=['.zarray']+keys(rect)
    if manifest is not None and (not manifest or set(manifest)!=set(need)):
        raise ValueError('M7 footprint does not match the supplied pins')
    def load(key):
        if not (args.level/key).is_file() and not args.download:
            raise ValueError('M7 tile unavailable '+key)
        return fetch(args.level,key,manifest,base=base)
    header,digest=load('.zarray')
    if json.loads((args.level/header).read_bytes()).get('shape')!=list(shape):
        raise ValueError('wrong M7 level for requested scan')
    pins={header:digest}
    if args.download:
        with ThreadPoolExecutor(6) as pool:
            pins.update(pool.map(load,need[1:]))
    else:
        pins.update(map(load,need[1:]))
    used={}
    mode=coherent if args.mode=='smooth' else snap
    proposed,bias=mode(rect,n,lambda xyz:samples(args.level,xyz,used,shape=shape))
    if not used.items()<=pins.items():
        raise ValueError('input data changed during the run')
    result=q.copy()
    result[foot]=proposed.reshape(-1,3)
    if not np.array_equal(q[k],result[k]):
        raise ValueError('changed approved vertices')
    folder=args.out/'surface.tifxyz'
    args.out.mkdir()
    folder.mkdir()
    for i,axis in enumerate('xyz'):
        tifffile.imwrite(folder/(axis+'.tif'),result[...,i],metadata=None)
    xyz=result[foot]
    meta=dict(format='tifxyz',type='seg',volume=volume,level=level,
              scale=[pitch/47.46]*2,bbox=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    if not np.array_equal(read(folder,args.scan),result):
        raise ValueError('TIFXYZ round trip failed')
    delta=np.linalg.norm((result.astype(float)-q)[foot],axis=1)
    sha=lambda z:hashlib.sha256(z[foot].astype('<f4').tobytes()).hexdigest()
    report=dict(volume=volume,level=level,pitch_um=pitch,mode=args.mode,seed_vertices=int(k.sum()),updated=int((delta>0).sum()),
                max_displacement_voxels=float(delta.max()),bias_voxels=bias,
                input_sha256=sha(q),output_sha256=sha(result),support=pins)
    (args.out/'audit.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report



if __name__=='__main__':
    main()
