"""Prepare the 80 PHerc0139 comparison cases without the optional thin-plate predictor.

The upstream configs draw 240 growth cases and several perturbations using a single RNG
per config. Replay all draws, then emit the subset whose scores were published.
"""
from pathlib import Path
import argparse
import json
import hashlib
import sys
import urllib.request

import numpy as np
import yaml


def check_source(root):
    pins = json.loads(Path(__file__).with_name('benchmark_pins.json').read_text())
    for path,expected in pins['files'].items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest() != expected:
            raise ValueError(f'upstream SHA-256 mismatch for {path}')
    return pins


def metadata(root):
    docs = root / 'docs/results'
    rows = {v['case']['name']:v for v in map(json.loads, (docs/'scores.jsonl').read_text().splitlines())}
    ids = [l.split()[1] for l in (docs/'subset80.txt').read_text().splitlines() if l and not l.startswith('#')]
    if len(rows) != 80 or set(rows) != set(ids):
        raise ValueError('unexpected case list')
    return rows


def digest(data):
    h = hashlib.sha256()
    for key in ('P','V','K','S'):
        h.update(np.ascontiguousarray(data[key]).tobytes())
    return h.hexdigest()


def prepare_mesh(root, mesh, pins, offline):
    configs = yaml.safe_load((root/'benchmark/cases.yaml').read_text())
    base = 'https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
    for sf in configs['surfaces']:
        path = 'w'+str(int(sf['name'][-3:]))
        for filename in ('x.tif','y.tif','z.tif','meta.json'):
            key = path+'/'+filename
            dst = mesh/key
            if not dst.exists() and not offline:
                with urllib.request.urlopen(base + sf['mesh'] + '/' + filename,timeout=90) as f:
                    data = f.read(2_000_000)
                if hashlib.sha256(data).hexdigest() != pins['mesh'][key]:
                    raise ValueError(f'download mismatch for {key}')
                dst.parent.mkdir(exist_ok=True,parents=True)
                with dst.open('xb') as out:
                    out.write(data)
            if hashlib.sha256(dst.read_bytes()).hexdigest() != pins['mesh'][key]:
                raise ValueError(f'mesh mismatch for {key}')


def verify(root, out, pins):
    rows = metadata(root)
    for name, row in rows.items():
        d = out/name
        if json.loads((d/'case.json').read_text()) != row['case']:
            raise ValueError(f'metadata mismatch for {name}')
        with np.load(d/'arrays.npz',allow_pickle=False) as data:
            if digest(data) != pins['cases'][name]:
                raise ValueError(f'grid or mask mismatch for {name}')
            N = data['N']
            if N.shape != data['P'].shape or not np.isfinite(N).all() or not np.allclose(np.linalg.norm(N,axis=-1),1,atol=1e-6):
                raise ValueError(f'invalid normals for {name}')
    count = sum(row['case']['kind']=='extend' for row in rows.values())
    print(f'Verified {len(rows)} cases including {count} extensions.')


def generate(root, mesh, out, pins):
    sys.path[:0] = [str(root), str(root/'benchmark')]
    import bench
    import torch
    rows = metadata(root)
    configs = [yaml.safe_load((root/'benchmark'/key).read_text()) for key in ('cases.yaml','cases_ctx64.yaml')]
    rngs = [np.random.default_rng(cfg['seed']) for cfg in configs]
    examples = {json.loads(p.read_text())['name']:p.parent for p in (root/'examples').glob('*/case.json')}
    out.mkdir(exist_ok=True, parents=True)
    found = {}
    for k, sf in enumerate(configs[0]['surfaces']):
        label = sf['name']
        P0, V0, _ = bench.tifxyz.read(mesh/('w'+str(int(label[-3:]))))
        P, V, _, _ = bench._to_model_grid(P0, V0, {}, bench.CELL_UM / sf['pitch_um'])
        N = bench.normals(bench.as_t(P,'cpu',torch.float64), bench.as_t(V,'cpu',torch.bool),None).numpy()
        print(label, V.shape, flush=True)
        for cfg,rng in zip(configs,rngs):
            surface = cfg['surfaces'][k]
            if label != surface['name']:
                raise ValueError('config winding mismatch')
            count = cfg['locations'][surface['set']]
            big = max(map(bench.extent,cfg['cases']))
            centres = surface.get('centres') or [[r+big//2,c+big//2] for r,c in bench.place_blocks(V,big,count,rng)]
            if centres != configs[1]['surfaces'][k]['centres']:
                raise ValueError(f'Unexpected centers {centres} {label}')
            for i,spec in enumerate(cfg['cases']):
                n = bench.extent(spec)
                for j,(r,c) in enumerate(bench.place_windows(V,n,count,centres,rng)):
                    cut = np.s_[r:r+n,c:c+n]
                    K,S = bench.layout(n,spec,rng)
                    K &= V[cut]
                    S &= V[cut]
                    if spec['kind'] == 'correct':
                        # Advance the same RNG through all discarded draft cases.
                        spacing = next(r['case']['spacing_vox'] for r in rows.values() if r['case']['surface']==label)
                        bench.draft_offsets(K,S,spec,spacing,rng)
                        continue
                    name = f"{label}__{i:02d}_{spec['kind']}_{spec['layout']}_k{spec['known']}_s{spec['size']}__L{j}"
                    if name not in rows:
                        continue
                    info = rows[name]['case']
                    if not (info['case'] == spec and info['origin'] == [r,c] and info['extent']==n and
                            info['known_cells']==K.sum() and info['target_cells']==S.sum()):
                        raise ValueError(f'case mismatch {name} {r,c} {K.sum()} {S.sum()} vs {info}')
                    arr = dict(P=P[cut].astype('f4'),V=V[cut],N=N[cut].astype('f4'),K=K,S=S)
                    if name in examples:
                        with np.load(examples[name]/'arrays.npz') as official:
                            for key,a in arr.items():
                                if key == 'N':
                                    np.testing.assert_allclose(a,official[key],atol=1e-7,rtol=0)
                                else:
                                    np.testing.assert_array_equal(a,official[key])
                            print('verified', name, flush=True)
                    if digest(arr) != pins['cases'][name]:
                        raise ValueError(f'generated grid or mask mismatch for {name}')
                    d = out / name
                    d.mkdir(exist_ok=True)
                    tmp = d/'arrays.new.npz'
                    np.savez_compressed(tmp, **arr)
                    tmp.replace(d/'arrays.npz')
                    (d/'case.json').write_text(json.dumps(info,indent=1))
                    found[name] = digest(arr)
        print('cases generated',len(found),flush=True)
        del P,N,V
    if set(found) != set(rows) or not set(examples) <= set(found):
        raise ValueError('missing cases')
    (out/'digests.json').write_text(json.dumps(found,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream',type=Path)
    p.add_argument('mesh',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--offline',action='store_true',help='verify a local mesh cache without downloading')
    p.add_argument('--verify-only',action='store_true',help='check generated cases without a mesh cache')
    args = p.parse_args()
    pins = check_source(args.upstream)
    if not args.verify_only:
        if args.out.exists():
            p.error('use a fresh case output directory or --verify-only')
        prepare_mesh(args.upstream,args.mesh,pins,args.offline)
        generate(args.upstream,args.mesh,args.out,pins)
    verify(args.upstream,args.out,pins)
