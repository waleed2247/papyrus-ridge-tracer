"""Repeat the three-axis local window CLI on all three 512³ S5 cubes."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from center_inputs import ROOT, INDEX, verify, parse_nml
from evaluate import matches, reference, load_fiber_target
from fetch_ct import load_ct
from reproduce import digest


def assess(gt, ct_dir, name):
    source = gt/'data'/('fibers_'+name)
    for key in ('mask.npz','meta.json'):
        verify(source/key,INDEX[name]['inputs'][key])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        ct, out = folder/'ct.npy', folder/'three'
        np.save(ct,load_ct(ct_dir,name),allow_pickle=False)
        subprocess.run([sys.executable,'-B',str(ROOT/'review/local_windows.py'),
                        str(source/'mask.npz'),str(ct),str(out),'--name',name,
                        '--dataset','local-frame-check','--voxel-um','7.91','--confirm-aligned',
                        '--detector','three','--count','50'],cwd=ROOT,check=True,
                       stdout=subprocess.DEVNULL)
        doc = json.loads((out/'centers.json').read_text())
        paths = parse_nml(out/'windows.nml',origin_zyx=tuple(doc['origin_zyx']))
        for path,key in [(out/'windows.nml','nml_sha256'),(out/'full.nml','source_nml_sha256'),
                         (source/'mask.npz','mask_sha256'),(ct,'ct_sha256'),
                         (ROOT/'review/profiles.json','model_sha256')]:
            verify(path,doc[key])
        if len(paths.fibers)!=50 or len(doc['paths'])!=50:
            raise ValueError('Did not get 50 suggestions')
        verify(source/'skeleton.npz',INDEX[name]['inputs']['skeleton.npz'])
        skeleton, mask, _ = load_fiber_target(source)
        tree,ids = reference(skeleton,mask.shape)
        scores, spans = [], []
        for f,r in zip(paths.fibers,doc['paths']):
            p = np.asarray(r['proposed_zyx'])
            if (f.id!=r['seed'] or not np.array_equal(f.coords,r['original_zyx'])
                    or not np.array_equal(f.coords,np.rint(p)) or f.node_ids.tolist()!=r['node_ids']
                    or np.linalg.norm(p[-1]-p[0])<50):
                raise ValueError('Unverified centerline')
            scores.append(matches(tree,ids,replace(f,coords=p)))
            spans.append(float(np.linalg.norm(f.coords[-1]-f.coords[0])))
        for n in (10,50):
            yield dict(cube=name,n=n,hits2=sum(x['both90_at2'] for x in scores[:n]),
                       hits4=sum(x['both90_at4'] for x in scores[:n]), span=round(sum(spans[:n]),4),
                       strict_span=round(sum(v for v,r in zip(spans[:n], scores[:n]) if r['both90_at2']),4),
                       exported_sha256=digest(out/'windows.nml'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('gt','ct','output'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    cubes=sorted(n for n in INDEX if n.startswith('s5_') and n.endswith('_512'))
    if len(cubes)!=3:
        raise ValueError('Missing S5 cases')
    with a.output.open('x',newline='') as stream:
        for i,name in enumerate(cubes):
            rows=list(assess(a.gt,a.ct,name))
            if i==0:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            print(name,'complete',flush=True)
