"""Write the reviewable CT path, separate from any original mesh."""
import argparse
import json
from pathlib import Path
import numpy as np
import tifffile
from catalog import VOLUME,SCALE,PITCH
from trace import ribbon
from experiment import sha


def export(pred,lock,folder):
    manifest=json.loads(lock.read_bytes())['paths']
    folder.mkdir()
    for key,code in manifest.items():
        scroll,i=key.split('-')
        if scroll!='1451' or int(i)>20:
            continue
        q=np.load(pred/(key+'.npy'))
        if sha(q)!=code:
            raise ValueError('unlocked path')
        path=folder/key
        path.mkdir()
        band=ribbon(q,scroll)
        n=band.shape[1]
        line=q[2,(q[2]>=0).all(1)]
        np.savetxt(path/'center.csv',line,fmt='%.7f',delimiter=',',header='x,y,z',comments='')
        if n<2:
            continue
        out=path/'candidate.tifxyz'
        out.mkdir()
        scale=1/(2*SCALE[scroll])
        meta=dict(type='seg',format='tifxyz',uuid='route-'+key,name='route-'+key,
                  volume=VOLUME[scroll],level=0,scale=[scale,scale],
                  bbox=[band.min((0,1)).tolist(),band.max((0,1)).tolist()])
        (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
        for k,axis in enumerate('xyz'):
            f=out/(axis+'.tif')
            tifffile.imwrite(f,band[:,:,k],metadata=None)
            if not np.array_equal(tifffile.imread(f),band[:,:,k]):
                raise ValueError('TIFXYZ round trip')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('pred','lock','folder'):
        p.add_argument(key,type=Path)
    export(**vars(p.parse_args()))
