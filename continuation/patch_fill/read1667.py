"""Read the interior PHerc. 1667 t2 mesh, preserving native XYZ, UV and holes."""
from pathlib import Path
import hashlib
import json
import numpy as np
import tifffile

PITCH_UM = 2.399
SCAN = '20251217075048'
SHAPE_ZYX = (37076,15229,15229)
REGION = np.s_[128:500,6000:8500]
DIGESTS = {'meta.json':'2f955ad652a5842b14fdff8fa482390f6cc35007eb9b331ba908cbf54d1a3b89',
           'x.tif':'33637aa5d42f903180e226ed2de8a14383b84301cadd6e35551974de1cbf884c',
           'y.tif':'158ad3d48a81b73d505bcbe8492de311e2778aaa4df5ac7ca51d1f06333c0498',
           'z.tif':'3a178dd374672690045707efcd778ace4753e548dbd88f98bcad1d520adacad8'}

def read(folder=Path(__file__).resolve().parent, region=REGION):
    folder = Path(folder)
    for name,digest in DIGESTS.items():
        with (folder/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest() != digest:
                raise ValueError(f'Wrong PHerc1667 mesh or version for {name}')
    data = np.stack([tifffile.imread(folder/(key+'.tif'))[region] for key in 'xyz'], -1)
    if data.dtype != np.float32 or data.ndim != 3:
        raise ValueError('Unexpected coordinate buffer')
    valid = (data>=0).all(-1) & (data < np.array(SHAPE_ZYX[::-1])-1).all(-1)
    return data,valid

if __name__=='__main__':
    data,good=read()
    assert good.all() and good.shape == (372,2500)
    print('Interior grid in native x,y,z at 2.399 um',data.shape)
    for axis in [0,1]:
        edges=np.linalg.norm(np.diff(data.astype(float), axis=axis),axis=-1)
        print('step in um (axis',axis,')',np.percentile(edges*PITCH_UM,[0,5,50,95,100]),'zero',sum((edges==0).ravel()))
    p=data.astype(float)
    a,b,c,d=p[:-1,:-1],p[:-1,1:],p[1:,1:],p[1:,:-1]
    area=sum(np.linalg.norm(np.cross(i,j),axis=-1).sum() for i,j in [(b-a,c-a),(c-a,d-a)])*.5*(PITCH_UM/1e4)**2
    print('triangle area cm^2',area)
