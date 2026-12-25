"""Vectorized trilinear reads across 64-cubed Zarr tile borders."""
import itertools
import numpy as np
from scipy.ndimage import map_coordinates


class Sampler:
    """Collect the necessary tiles, including their positive-side neighbor planes."""
    def __init__(self,field,vertices):
        self.shape=np.array([3314,3314,9620])
        xyz=field.to_field(vertices)
        # The same conservative footprint as the download plan.
        lo=np.floor((xyz-11.5)/64).astype(int)
        hi=np.floor((xyz+11)/64).astype(int)
        keys=set()
        for choose in itertools.product([0,1],repeat=3):
            tile=np.where(choose,hi,lo)
            keys.update(np.unique(tile[:,0]+64*tile[:,1]+4096*tile[:,2]))
        self.lut=np.full((151,52,52),-1,np.int32)
        tiles=sorted((i//4096,i//64%64,i%64) for i in keys)
        arr=np.full((len(tiles),65,65,65),np.nan,'f4')
        for idx,(z,y,x) in enumerate(tiles):
            self.lut[z,y,x]=idx
            arr[idx,:64,:64,:64]=field._get(x,y,z)
        for dz,dy,dx in list(itertools.product([0,1],repeat=3))[1:]:
            a=tuple(64 if d else slice(0,64) for d in (dz,dy,dx))
            b=tuple(0 if d else slice(0,64) for d in (dz,dy,dx))
            for i,(z,y,x) in enumerate(tiles):
                j=self.lut[z+dz,y+dy,x+dx]
                if j>=0:
                    arr[(i,)+a]=arr[(j,)+b]
        self.arr=arr.reshape(-1,65,65)

    def sample_field(self,x):
        if not np.isfinite(x).all() or (x<0).any() or (x>=self.shape-1).any():
            raise ValueError('point outside grid')
        cell=x.astype('i4')//64
        k=self.lut[tuple(cell[:,::-1].T)]
        if (k<0).any():
            raise ValueError('point outside downloaded tiles')
        coords=(x-cell*64)[:,::-1].T.copy()
        coords[0]+=k*65
        values=map_coordinates(self.arr,coords,order=1,output=np.float64,cval=np.nan)
        if not np.isfinite(values).all():
            raise ValueError('missing interpolation neighbor')
        return values
