"""One-command replay of the local CLI against the two S5 diagnostic cubes."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0,str(Path.cwd()/'review'))
from center_inputs import ROOT, INDEX, HASHES, verify, parse_nml
from evaluate import matches, reference, load_fiber_target
from fetch_ct import load_ct
from reproduce import digest


def main(gt, ct_dir):
    with (ROOT/'scores/axis_windows.csv').open(newline='') as stream:
        all_rows = list(csv.DictReader(stream))
    for name in ('s5_13497_01497_02497_256','s5_16997_03997_04497_256'):
        source = gt/'data'/('fibers_'+name)
        for f,sha in INDEX[name]['inputs'].items():
            verify(source/f,sha)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ct = folder/'ct.npy'
            np.save(ct,load_ct(ct_dir,name),allow_pickle=False)
            for method in ('native','three'):
                out = folder/method
                subprocess.run([sys.executable,'-B',str(ROOT/'review/local_windows.py'),
                    str(source/'mask.npz'),str(ct),str(out),'--name',name,
                    '--dataset','local-frame-check','--voxel-um','7.91','--confirm-aligned',
                    '--detector',method,'--count','50'],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
                doc = json.loads((out/'centers.json').read_text())
                paths = parse_nml(out/'windows.nml',origin_zyx=tuple(doc['origin_zyx']))
                for f,key in [(out/'windows.nml','nml_sha256'),(out/'full.nml','source_nml_sha256'),
                              (source/'mask.npz','mask_sha256'),(ct,'ct_sha256'),
                              (ROOT/'review/profiles.json','model_sha256')]:
                    verify(f,doc[key])
                if method=='native':
                    verify(out/'full.nml',HASHES[name])
                skeleton,mask,_ = load_fiber_target(source)
                tree,ids = reference(skeleton,mask.shape)
                if len(paths.fibers)!=len(doc['paths']):
                    raise ValueError('Missing centerline')
                scored = []
                for f,r in zip(paths.fibers,doc['paths']):
                    p = np.asarray(r['proposed_zyx'])
                    if (f.id!=r['seed'] or not np.array_equal(f.coords,r['original_zyx'])
                            or not np.array_equal(f.coords,np.rint(p)) or f.node_ids.tolist()!=r['node_ids']
                            or np.linalg.norm(p[-1]-p[0])<50):
                        raise ValueError('Path did not round-trip')
                    scored.append(matches(tree,ids,replace(f,coords=p)))
                selected = [r for r in all_rows if r['cube']==name and r['detector']==method and r['method']=='scan']
                if len(selected)!=3:
                    raise ValueError('Missing benchmark rows')
                for row in selected:
                    n=int(row['n'])
                    if ((row['budget']=='fifty' and n!=len(scored)) or any(
                            sum(u[f'both90_at{r}'] for u in scored[:n])!=int(row[f'hits{r}']) for r in (2,4))):
                        raise ValueError('Score mismatch')
                strips = folder/('strips-'+method)
                subprocess.run([sys.executable,'-B',str(ROOT/'strips/local.py'),str(out/'centers.json'),
                                str(ct),str(strips)],check=True,cwd=ROOT,stdout=subprocess.DEVNULL)
                report = json.loads((strips/'index.json').read_text())
                if (len(report['trials'])!=2*len(scored) or report['nml_sha256']!=doc['nml_sha256']
                        or report['centers_sha256']!=digest(out/'centers.json')):
                    raise ValueError('Strip provenance mismatch')
                print(name,method,len(scored),sum(q['both90_at2'] for q in scored),
                      'fitted',sum('file' in q for q in report['trials']),flush=True)
                import shutil
                shutil.rmtree(strips)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gt',type=Path)
    parser.add_argument('ct',type=Path)
    a=parser.parse_args()
    main(a.gt.resolve(),a.ct.resolve())
