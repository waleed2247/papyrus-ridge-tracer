"""Independent optional GDAL round-trip test, reading a block of Z planes at a time."""
import sys
from pathlib import Path
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
prediction=Path(sys.argv[1])
ds=gdal.OpenEx(sys.argv[2],gdal.OF_MULTIDIM_RASTER)
labels=np.load(prediction/'labels.npy',allow_pickle=False,mmap_mode='r')
flag = 'added' if (prediction/'added.npz').exists() else 'unresolved'
with np.load(prediction/(flag+'.npz'),allow_pickle=False) as f:
    unresolved=np.unpackbits(f['packed'])[:labels.size].reshape(labels.shape)
for key,ref in [('labels',labels),(flag,unresolved)]:
    array=ds.GetRootGroup().OpenMDArray(key)
    depth,y,x=ref.shape
    if tuple(a.GetSize() for a in array.GetDimensions())!=ref.shape:raise ValueError(key)
    for i in range(0,depth,16):
        piece=ref[i:i+16]
        buf=array.Read([i,0,0],[len(piece),y,x])
        if buf is None or not np.array_equal(np.frombuffer(buf,dtype=ref.dtype).reshape(piece.shape),piece):
            raise ValueError(f'mismatch in {key} at z={i}')
    print(key,ref.size,'values verified')
