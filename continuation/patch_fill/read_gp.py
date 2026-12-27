"""Load the ten public GP meshes in XYZ voxels of the native 20230205180739 scan."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

SITES="20230702185753 20230929220926 20231005123336 20231012184424 20231016151002 20231022170901 20231031143852 20231106155351 20231210121321 20231221180251".split()
ROOT=Path(__file__).resolve().parent

def load(segment,root=ROOT):
    folder=Path(root)/segment
    meta=json.loads((folder/'meta.json').read_text())
    if meta['format']!='tifxyz' or meta['type']!='seg' or meta['scale']!=[.05,.05]:
        raise ValueError('unexpected frame')
    arr=[]
    for axis in 'xyz':
        with Image.open(folder/(axis+'.tif')) as image:
            if image.mode!='F':
                raise ValueError('expected float32')
            arr.append(np.array(image))
    points=np.stack(arr,axis=-1)
    valid=np.all(np.isfinite(points)&(points>=0),axis=-1)
    vals=points[valid]
    bounds=np.array([vals.min(0),vals.max(0)])
    if not np.allclose(bounds,meta['bbox'],atol=.1,rtol=0):
        raise ValueError('wrong mesh or bounds')
    points[~valid]=np.nan
    return points

if __name__=='__main__':
    for s in SITES:
        a=load(s)
        row,col=np.where(np.isfinite(a[...,0]))
        print(s, a.shape[:2], len(row), 'z',np.round(np.nanpercentile(a[...,2],[1,99])),end=' ')
        for i in [0,1]:
            delta=np.diff(a,axis=i)
            d=np.linalg.norm(delta,axis=-1)
            print('step',i,np.round(np.nanpercentile(d,[5,50,95]),1), 'dz',np.round(np.nanmedian(delta[...,2]),1), end=' ')
        print()
