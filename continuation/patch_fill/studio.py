"""Single-user, loopback-only TIFXYZ review. Run python studio.py and stop with Ctrl+C."""
import argparse
import json
import secrets
import shutil
import webbrowser
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from accept import apply_review, plain, require
from ct_sample import SCAN, PITCH_UM
from gaps import inventory, known_edges
from preview import preview
from propose import run, candidate
from hashlib import sha256

HERE = Path(__file__).resolve().parent
FILES = ('meta.json','x.tif','y.tif','z.tif')
LIMIT = 256 * 1024**2


class Studio(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def send(self, data, kind='application/json', status=200):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return 'http://'+self.headers.get('Host','') == self.server.url

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path not in ('/', '/real-gap.html'):
            return self.send_error(404)
        path = HERE / ('studio.html' if self.path=='/' else 'real-gap.html')
        self.send(path.read_bytes().replace(b'__SESSION__',self.server.token.encode()),'text/html; charset=utf-8')

    def do_POST(self):
        with self.server.lock:
            self.post()

    def post(self):
        s=self.server
        if not (self.allowed() and self.headers.get('Origin')==s.url and
                self.headers.get('X-Studio')==s.token):
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            require(0<size<=LIMIT,'Upload limit is 256 MiB')
            if self.path=='/load':
                value=self.load(size)
            elif self.path=='/demo':
                require(size<2048,'Invalid request')
                self.rfile.read(size)
                tile=np.array(json.loads((HERE/'paris-window.json').read_text()),dtype='f4')
                patch,edges=candidate(tile,7.91,gaps_only=True)
                require(sha256(patch.astype('<f4').tobytes()).hexdigest()==
                        '16591c627abf41a90b64af500ae390c46a7d9ba306fbd92a1de615c2fc4db2d2',
                        'Example does not match the recorded CT preview')
                s.mesh_id=s.ticket=None
                value=dict(input=tile.tolist(),output=patch.tolist(),edges=edges)
            else:
                require(size<2048,'Invalid request')
                data=json.loads(self.rfile.read(size))
                require(s.mesh_id and data['mesh']==s.mesh_id,'Mesh changed. Reopen the folder.')
                value=self.action(data)
            if isinstance(value,bytes):
                return self.send(value,'application/zip')
            self.send(json.dumps(value,allow_nan=False).encode())
        except Exception as exc:
            self.send(json.dumps({'error':str(exc) or 'Request failed'}).encode(),status=400)

    def load(self,size):
        s=self.server
        sizes=list(map(int,self.headers['X-Sizes'].split(',')))
        require(len(sizes)==4 and min(sizes)>0 and sum(sizes)==size,'Incomplete folder')
        key=self.headers['X-Scan']
        require(key in SCAN,'Select the native scan')
        s.mesh_id=s.ticket=None
        s.src=None
        if s.mesh.exists():
            shutil.rmtree(s.mesh)
        s.mesh.mkdir()
        for name,n in zip(FILES,sizes):
            part=self.rfile.read(n)
            require(len(part)==n,'Incomplete upload')
            (s.mesh/name).write_bytes(part)
        s.scan,s.pitch=SCAN[key],PITCH_UM[key]
        s.src=plain(s.mesh,s.scan,0,s.pitch)
        items=list(inventory(s.src.valid))
        sites=[v for v in items if v['status']=='candidate']
        s.mesh_id=secrets.token_hex(16)
        return dict(mesh=s.mesh_id,shape=s.src.valid.shape,total=len(items),sites=sites)

    def action(self,d):
        s=self.server
        if self.path in ('/inspect','/propose'):
            s.ticket=None
            r,c=d['r'],d['c']
            rows,cols=s.src.valid.shape
            require(type(r)==type(c)==int and 5<=r<rows-5 and 5<=c<cols-5,
                    'Select a centre at least five vertices from each edge.')
            tile=s.src.xyz[r-5:r+6,c-5:c+6]
            if self.path=='/inspect':
                lo,hi=known_edges(tile,s.pitch)
                require(np.isfinite(lo+hi),'No intact edges in this window')
                return dict(points=tile.tolist(),edges=[lo,hi])
            require(d['mode'] in ('gap','replace'),'Unknown mode')
            if s.review.exists():
                shutil.rmtree(s.review)
            rec=run(s.mesh,s.review,[r,c],s.scan,0,s.pitch,d.get('rim') is True,
                    replace=d['mode']=='replace',gaps_only=d['mode']=='gap')
            patch=plain(s.review/'candidate.tifxyz',s.scan,0,s.pitch)
            s.ticket=secrets.token_hex(16)
            return dict(ticket=s.ticket,points=patch.xyz.tolist(),edges=rec['edge_um_min_median_max'],
                        changed=int((tile!=patch.xyz).any(-1).sum()))
        require(s.ticket and d['ticket']==s.ticket,'Proposal changed. Inspect again.')
        page=s.review/'preview.html'
        if self.path=='/ct':
            if not page.exists():
                preview(s.mesh,s.review,s.root/'cache')
            return dict(html=page.read_text(encoding='utf-8'))
        require(self.path=='/export' and d.get('reviewed') is True,'Explicit CT review required')
        require(page.is_file(),'Load the CT comparison first')
        with TemporaryDirectory(dir=s.root) as tmp:
            dest=Path(tmp)/'reviewed.tifxyz'
            receipt=apply_review(s.mesh,s.review,dest,reviewed_in_ct=True)
            path=Path(tmp)/'repair.zip'
            with ZipFile(path,'w') as z:
                for name in FILES:
                    z.write(dest/name,'reviewed.tifxyz/'+name)
                z.write(s.review/'review.json','proposal.json')
                z.writestr('copy.json',json.dumps(receipt,indent=2))
            return path.read_bytes()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1',0),Studio) as s:
        s.lock=threading.Lock()
        s.url='http://127.0.0.1:'+str(s.server_port)
        s.root=Path(tmp)
        s.mesh,s.review=s.root/'mesh',s.root/'review'
        s.token=secrets.token_hex(32)
        s.mesh_id=s.ticket=None
        print(s.url,flush=True)
        if not args.no_browser:
            webbrowser.open(s.url)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()
