"""Level-zero unsigned-byte CT, trilinear in native XYZ. Read-only, optional sparse replay."""
from pathlib import Path
from hashlib import sha256
import time,threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests
from boundary import coordinates,PITCH
from exposure.audit import SHAPE
from reg814.transform import coarse_to_mid
from boundary import RIM,masked
BASE='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0814/volumes/'
VOLUME=['20250804134230-9.362um-1.2m-113keV-masked','20260309142202-2.399um-0.2m-78keV-masked']
HEAD=['acad9dbc41bf7c9b5b983cdfd802308691e427ebb1a1a675561df717d50332a0','7816e2e2956976d576bc252b995fda7982f8e2987666aea98108f66b296822d2']
local=threading.local()
def digest(b):return sha256(b).hexdigest()
def fetch(n,key):
    url=BASE+VOLUME[n]+'.zarr/0/'+key
    if not hasattr(local,'http'):local.http=requests.Session()
    for attempt in range(4):
        try:
            r=local.http.get(url,timeout=(12,45))
            if r.status_code==404 and key!='.zarray':return None
            r.raise_for_status()
            if key=='.zarray':
                if digest(r.content)!=HEAD[n]:raise ValueError('Volume header mismatch')
            elif len(r.content)!=128**3:raise ValueError('Chunk length mismatch')
            return r.content
        except (requests.RequestException,ValueError):
            if attempt==3:raise
            time.sleep(1+attempt)
def positions(tile,n):
    a=masked(tile)
    if n==1:a[RIM]=coarse_to_mid(a[RIM])
    return coordinates(a,n)

def gather(xyz,n):
    # Pack XYZ with z most significant. Gather only corners used by linear interpolation.
    p=xyz.reshape(-1,3)
    if not np.isfinite(p).all() or (p<0).any() or (p>=SHAPE[n]-1).any():
        raise ValueError('Out-of-bounds CT request')
    q=np.floor(p).astype('int64')
    def encode(a):return a@np.array([1,2**16,2**32],dtype='int64')
    code=np.unique(np.concatenate([encode(q+t) for t in np.ndindex(2,2,2)]))
    return code

def download(n,code,workers=10,disallow=()):
    fetch(n,'.zarray')
    a=(code[:,None]>>np.array([32,16,0]))&65535
    b=a//128
    idx=b@np.array([1024**2,1024,1]);sort=np.argsort(idx,kind='stable')
    jobs=[]
    for group in np.split(sort,np.flatnonzero(np.diff(idx[sort]))+1):
        key='/'.join(map(str,b[group[0]]))
        if f'{n}/'+key in disallow:raise ValueError('Historical block requested')
        jobs.append((key,group))
    vals=np.zeros(len(code),dtype=np.uint8)
    def one(job):
        key,group=job
        blob=fetch(n,key)
        if blob is None:return key,'absent'
        vals[group]=np.frombuffer(blob,'u1').reshape(128,128,128)[tuple((a[group]%128).T)]
        return key,digest(blob)
    with ThreadPoolExecutor(workers) as pool:receipt=dict(pool.map(one,jobs))
    return vals,receipt

def sample(xyz,code,vals):
    pt=xyz.reshape(-1,3)
    q=np.floor(pt).astype('int64');w=pt-q
    out=np.zeros(len(q))
    for corner in np.ndindex(2,2,2):
        key=(q+corner)@np.array([1,2**16,2**32],'int64')
        ix=np.searchsorted(code,key)
        if (ix>=len(code)).any() or not np.array_equal(code[ix],key):raise ValueError('Missing sample')
        u=vals[ix]
        wt=np.prod(np.where(corner,w,1-w),axis=1)
        out+=u*wt
        out[(wt>0)&(u==0)]=np.nan
    return out.reshape(xyz.shape[:-1])
