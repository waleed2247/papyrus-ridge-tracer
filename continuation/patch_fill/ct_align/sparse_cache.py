"""Fetch CT into a dedicated study cache, including verified sparse Zarr blocks.

Only 1667 level 2 uses this fallback. It requires matching Zarr v2 metadata,
an exact S3 NoSuchKey and a matching complete directory list without that key.
Transport errors or missing metadata never count as sparse data.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import time
from pathlib import Path
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import numpy as np
import requests
from refine import ct, DEPTH, frame, weights, complete
from predict_new import inputs


def get(url,**opts):
    for wait in (0,2,4,8,12,20):
        if wait:time.sleep(wait)
        try:
            r=requests.get(url,timeout=(10,60),**opts)
            if r.status_code==404:return r
            r.raise_for_status()
            return r
        except requests.RequestException:
            if wait==20:raise


def ensure(cache,key,*,review_context=False):
    folder=ct._folder('1667',cache)
    name='_'.join(map(str,key))
    url=ct.URL['1667']+'/'.join(map(str,key))
    parts=urlsplit(url)
    object_name=parts.path.lstrip('/')
    if (folder/(name+'.u8')).exists():
        return ct._chunk('1667',folder,key)
    response=get(url)
    if response.status_code!=404:
        response.raise_for_status()
        raw=response.content
        if len(raw)!=ct.SIDE**3:raise ValueError('invalid CT chunk')
    else:
        err=ET.fromstring(response.content)
        if err.findtext('Code')!='NoSuchKey' or err.findtext('Key')!=object_name:
            raise ValueError('unverified missing key')
        prefix=object_name.rsplit('/',1)[0]+'/'
        listing=get('https://'+parts.netloc+'/',params={'list-type':2,'prefix':prefix})
        listing.raise_for_status()
        doc=ET.fromstring(listing.content)
        keys=[k.text for k in doc.findall('.//{*}Key')]
        if (doc.findtext('{*}Prefix')!=prefix or doc.findtext('{*}IsTruncated')!='false'
                or doc.findtext('{*}KeyCount')!=str(len(keys)) or object_name in keys):
            raise ValueError('sparse key could not be confirmed')
        if not keys:
            # A wider review image can extend beyond the masked scroll.
            # Inference still requires a nonempty listing at this level.
            if not review_context:raise ValueError('missing directory in inference')
            parent=prefix.rsplit('/',2)[0]+'/'
            req=get('https://'+parts.netloc+'/',params={'list-type':2,'prefix':parent,'delimiter':'/'})
            req.raise_for_status()
            top=ET.fromstring(req.content)
            siblings=[k.text for k in top.findall('{*}CommonPrefixes/{*}Prefix')]
            if (top.findtext('{*}Prefix')!=parent or top.findtext('{*}IsTruncated')!='false'
                    or not siblings or prefix in siblings or not all(s.startswith(parent) for s in siblings)):
                raise ValueError('missing directory could not be verified')
        info=json.loads((folder/'zarray.json').read_text())
        if (info['zarr_format']!=2 or info['dtype']!='|u1' or info['fill_value']!=0
                or info['chunks']!=[128]*3 or info['compressor'] is not None):
            raise ValueError('unsupported fill convention')
        raw=bytes(ct.SIDE**3)
        ct._atomic(folder/(name+'.sparse'),(object_name+'\n').encode())
        print('sparse',name,flush=True)
    ct._atomic(folder/(name+'.u8'),raw)
    ct._atomic(folder/(name+'.sha256'),(sha256(raw).hexdigest()+'\n').encode())
    return folder/(name+'.u8')


def profile_keys(masked):
    q=complete(masked[None],weights(False))[0]
    n,a,b=frame(q)
    u=np.stack([0*a,36*a,-36*a,36*b,-36*b],axis=-2)
    loc=q[:,:,None,None,:]+(DEPTH[None,None,:,None,None]*n[:,:,None,None,:]
                             +u[:,:,None,:,:])/ct.PITCH_UM['1667']
    pts=(loc.reshape(-1,3)[:,::-1]+.5)/4-.5
    keys=set()
    for xyz in [pts,pts+1]:
        keys.update(map(tuple,np.unique((xyz//128).astype(int),axis=0)))
    # Include trilinear neighbours even on the edge of two chunks at once.
    low=pts.astype(int)
    for pt in low[((low%128==127).sum(-1)>=2)]:
        for d in np.ndindex(2,2,2):keys.add(tuple((pt+d)//128))
    return keys


def prepare(run,cache):
    a,rows=inputs(run)
    ct._meta('1667',ct._folder('1667',cache))
    keys=set()
    for i,t in enumerate(a):
        if rows[i]['scroll']=='1667':keys.update(profile_keys(t))
    print('profile keys',len(keys),flush=True)
    with ThreadPoolExecutor(max_workers=10) as pool:
        for i,_ in enumerate(pool.map(lambda key:ensure(cache,key),sorted(keys)),1):
            if i%50==0:print('cached',i,flush=True)


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
