"""Loopback workflow tests with synthetic surfaces and a stub CT viewer. No real approval."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread, Lock
from unittest.mock import patch
from zipfile import ZipFile
import io
import json
import requests
import numpy as np
import tifffile
import studio
from accept import plain


def test_flow():
    with TemporaryDirectory() as tmp, studio.ThreadingHTTPServer(('127.0.0.1',0),studio.Studio) as s:
        s.root=Path(tmp)
        s.mesh,s.review=s.root/'mesh',s.root/'review'
        s.url='http://127.0.0.1:'+str(s.server_port)
        s.token='test-only'
        s.lock=Lock()
        s.mesh_id=s.ticket=None
        thread=Thread(target=s.serve_forever,daemon=True)
        thread.start()
        try:
            exercise(s)
        finally:
            s.shutdown()
            thread.join()


def exercise(s):
    headers={'Origin':s.url,'X-Studio':s.token}
    y,x=np.indices((17,17))
    grid=np.stack([500+20*x,500+20*y,500+x+y],axis=2).astype('f4')
    grid[7:9,8]=-1
    parts=[json.dumps(dict(format='tifxyz',scale=[.05,.05],type='seg')).encode()]
    for plane in grid.transpose(2,0,1):
        f=io.BytesIO()
        tifffile.imwrite(f,plane,metadata=None)
        parts.append(f.getvalue())
    assert requests.post(s.url+'/load',timeout=5).status_code==403
    h=dict(headers,**{'X-Scan':'paris','X-Sizes':','.join(str(len(p)) for p in parts)})
    a=requests.post(s.url+'/load',headers=h,data=b''.join(parts),timeout=10).json()
    assert len(a['sites'])==1 and a['sites'][0]['missing']==2
    d=dict(mesh=a['mesh'],r=8,c=8,mode='gap',rim=False)
    def post(endpoint,code=200):
        r=requests.post(s.url+'/'+endpoint,headers=headers,json=d,timeout=10)
        assert r.status_code==code,r.text[:140]
        return r
    post('propose',400)
    d['rim']=True
    proposal=post('propose').json()
    assert proposal['changed']==2
    d.update(ticket=proposal['ticket'],reviewed=True)
    post('export',400)
    with patch.object(studio,'preview',lambda a,b,c:(b/'preview.html').write_text('test only')):
        assert post('ct').json()['html']=='test only'
    d['reviewed']=False
    post('export',400)
    d['reviewed']=True
    with ZipFile(io.BytesIO(post('export').content)) as z:
        assert z.testzip() is None and json.loads(z.read('copy.json'))['num_changed']==2
        z.extractall(s.root/'copy')
    out=plain(s.root/'copy/reviewed.tifxyz','20230205180739',0,7.91)
    kept=grid[...,0]>=0
    assert np.array_equal(out.xyz[kept],grid[kept]) and out.valid.all()
    assert np.array_equal(plain(s.mesh,'20230205180739',0,7.91).xyz,grid)
    post('inspect')
    post('export',400)
    d['mode']='replace'
    assert post('propose').json()['changed']>=2


if __name__=='__main__':
    test_flow()
    print('Synthetic Studio checks passed')
