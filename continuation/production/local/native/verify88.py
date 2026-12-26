"""Verify native M7 edits on all 88 successfully grown windows."""
import json,csv
from pathlib import Path
from hashlib import sha256
import numpy as np
import tifffile
from argparse import ArgumentParser
cli=ArgumentParser(description='Check the native confirmation outputs and M7 bytes used.')
cli.add_argument('run',type=Path)
n=cli.parse_args().run
if not __debug__:
    raise RuntimeError('verification requires Python assertions')
rows=list(csv.DictReader((n/'runs.csv').open()))
assert len(rows)==len({r['case'] for r in rows})==88

pins=json.loads(Path(__file__).with_name('m7-88.json').read_bytes())
keys=set()
for r in rows:
 name=r['case']
 d=n/'edits'/name
 a=json.loads((d/'audit.json').read_bytes())
 assert a['candidate_sha256']==a['smooth_sha256'] and not a['ct']
 assert a['m7']['.zarray']=='450766c925acf44f3cff22ba4cd65b93347ffc2fafd780a6bac723bb45aa2388'
 for k,h in a['m7'].items():
  if k!='.zarray':
   assert h==pins[k] and k not in ('28/9/3','33/6/16')
   keys.add(k)
 old=n/name/'run/growpatch'
 def geom(p):return np.stack([tifffile.imread(p/(c+'.tif')) for c in 'xyz'],-1)
 q=geom(old)
 a2=geom(d/'candidate')
 g=tifffile.imread(old/'generations.tif')
 assert (old/'generations.tif').read_bytes()==(d/'candidate/generations.tif').read_bytes()
 assert (a2[g<=1]==q[g<=1]).all()
 assert ((a2>=0)==(q>=0)).all()
 assert np.linalg.norm(a2.astype(float)-q,axis=2).max()<=2
 assert sha256(a2.tobytes()).hexdigest()==a['candidate_sha256']
print('verified 88 native patches and',len(keys),'M7 keys')
