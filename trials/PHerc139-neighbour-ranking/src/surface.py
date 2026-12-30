"""Reproduce the distance fields. Inputs are pinned to their original Git blobs."""
import argparse,ctypes as ct,concurrent.futures as cf,hashlib,json,csv,time
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
MANIFEST=json.loads((HERE/'pins.json').read_text())
PITCH=9.362
def checked(cache,name):
    path=cache/name
    m=MANIFEST['blobs'][name]
    data=path.read_bytes()
    if len(data)!=m['size'] or hashlib.sha1(b'blob %d\x00'%len(data)+data).hexdigest()!=m['sha']:
        raise ValueError('Source changed: '+name)
    return path
def rows(cache):
    with checked(cache,'by_lot.csv').open() as file:
        return [dict(row=r,turn_id=int(rec['turn'][1:]),**rec)
                for r,rec in enumerate(csv.DictReader(file),1) if rec['in_this_version']=='yes']
def grid(cache,t):
    site=f'turns/PHerc0139_t{t:03}/'
    m=json.loads(checked(cache,site+'meta.json').read_text())
    if m['turn']!=t or m['volume']!='20250728140407' or m['voxel_um']!=PITCH:raise ValueError(site)
    def tif(f):
        with Image.open(checked(cache,site+f+'.tif')) as a:return np.array(a)
    xyz=np.ascontiguousarray(np.stack([tif(i) for i in 'xyz'],axis=2),dtype='f4')
    marks=tif('mark')
    if (not np.isfinite(xyz).all() or not np.array_equal((xyz>=0).all(-1),marks!=0)
        or not np.all(xyz[marks==0]==-1) or np.any(marks>4)):raise ValueError('Malformed '+site)
    return xyz,marks
def near(xyz,valid,q,radius=500/PITCH):
    fun=ct.CDLL(str(HERE/'triangles.so')).measure
    arr=np.ctypeslib.ndpointer
    fun.argtypes=[arr('float32',ndim=3,flags='C_CONTIGUOUS'),arr('uint8',ndim=2,flags='C_CONTIGUOUS'),
                 ct.c_int,ct.c_int,arr('float32',ndim=2,flags='C_CONTIGUOUS'),ct.c_int,ct.c_double,
                 arr('float64',ndim=1,flags='C_CONTIGUOUS')]
    fun.restype=ct.c_int
    if xyz.shape!=valid.shape+(3,) or q.shape!=(len(q),3):raise ValueError('shape')
    out=np.empty(len(q),'f8')
    if fun(np.ascontiguousarray(xyz,'f4'),np.ascontiguousarray(valid,'u1'),*valid.shape,
           np.ascontiguousarray(q,'f4'),len(q),radius,out):raise ValueError('failed proximity query')
    return out
def field(cache,work,t):
    start=time.time()
    x,m=grid(cache,t)
    q=x[m>0]
    gaps=[]
    for n in (t-1,t+1):
        y,ym=grid(cache,n)
        z=np.full(m.shape,np.inf)
        z[m>0]=near(y,ym>0,q)*PITCH
        gaps.append(z)
    np.savez(work/f'{t:03}.npz',inner=gaps[0],outer=gaps[1])
    print(t,len(q),round(time.time()-start,2),'seconds',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cache',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('--jobs',type=int,default=3)
    a=p.parse_args()
    a.work.mkdir(exist_ok=True,parents=True)
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda t:field(a.cache,a.work,t),sorted(set(r['turn_id'] for r in rows(a.cache)))))
