"""Predict using only 40 TIFXYZ directories. No annotation-reading code here."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import zipfile
import numpy as np
from compare import compare,read,digest

PITCH=2.399
ROOT='PHerc1451_20_paired_patches/'


def load(z,i):
    files={}
    def surface(folder,step):
        def get(name):
            key=ROOT+f'place_{i:02d}/'+folder+'/'+name
            if name not in ('x.tif','y.tif','z.tif','meta.json') or z.getinfo(key).file_size>16000000:
                raise ValueError('unexpected input')
            data=z.read(key)
            files[key]=sha256(data).hexdigest()
            return data if name.endswith('json') else BytesIO(data)
        q,m=read(get)
        if str(m['volume'])!='20260319101107' or not np.allclose(m['scale'],[1/step]*2):
            raise ValueError('unexpected scan or scale')
        return q
    a=surface('spiral_fit_repair',20)
    b=surface('voluta',64)
    return a,b,sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()


def predict(archive,out):
    out.mkdir()
    rows=[]
    with zipfile.ZipFile(archive) as z:
        for i in range(1,21):
            a,b,h=load(z,i)
            row=dict(pair=i,input_sha256=h)
            arrays={}
            for arm,x,y,s in [('dense',a,b,20),('coarse',b,a,64)]:
                m,u,p=compare(x,y,PITCH,s*PITCH)
                arrays[arm]=m
                arrays[arm+'_uv']=u
                row[arm]=dict(gap=digest(m),uv=digest(u),
                    picks=sha256(json.dumps(p).encode()).hexdigest(),count=len(p))
                arrays[arm+'_points']=np.array(p,int).reshape(-1,2)
            np.savez_compressed(out/f'{i:02d}.npz',**arrays)
            rows.append(row)
            print('locked',i,flush=True)
    (out/'predictions.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('out',type=Path)
    predict(**vars(p.parse_args()))
