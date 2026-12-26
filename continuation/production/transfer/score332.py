"""Compare registered VC3D and smooth fits on all 53 PHerc. 332 windows."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

import numpy as np
from scipy.ndimage import label
import tifffile

from prepare332 import FRAME, PITCH, SCALE, SPACING, check_inputs, digest, layout, references, save, upstream


def read_surface(folder, p):
    meta = json.loads((folder/'meta.json').read_bytes())
    scale = meta.get('scale', [])
    if (meta.get('format') != 'tifxyz' or np.shape(scale) != (2,)
            or not np.allclose(scale,[SCALE]*2,rtol=1e-5,atol=0)
            or str(meta.get('volume','20251211183505')) != '20251211183505'
            or meta.get('level',2) != 2):
        raise ValueError('wrong surface registration '+str(folder))
    q = np.stack([tifffile.imread(folder/(a+'.tif')) for a in 'xyz'], axis=-1)
    k,s = layout()
    if (q.dtype != np.float32 or q.shape != k.shape+(3,) or not np.isfinite(q).all()
            or not (q[k|s] > 0).all() or not (q[~(k|s)] == -1).all()
            or not np.array_equal(p[:,:40], q[FRAME][:,:40])):
        raise ValueError('incomplete prediction or moved seed '+str(folder))
    return q[FRAME].astype(float)


def area_weights(p):
    target = p[:,40:].astype(float)
    a,b,c,d = target[:-1,:-1],target[1:,:-1],target[1:,1:],target[:-1,1:]
    weights = (np.linalg.norm(np.cross(b-a,c-a), axis=-1)
               + np.linalg.norm(np.cross(c-a,d-a), axis=-1)) * ((PITCH/1000)**2/2)
    if weights.shape != (39,39) or not np.isfinite(weights).all() or not (weights>0).all():
        raise ValueError('degenerate reference quads')
    return weights


def area(weights, bad):
    good = ~(bad[:-1,:-1] | bad[1:,:-1] | bad[1:,1:] | bad[:-1,1:])
    regions,_ = label(good)
    edge = np.unique(regions[:,0])
    linked = np.isin(regions,edge[edge>0])
    return round(float(weights[linked].sum()),9)


def truth(p):
    import torch
    from surfnet.infer.surface import normals
    valid = np.ones((40,80),bool)
    target = valid.copy()
    target[:,:40] = False
    n = normals(torch.tensor(p,dtype=torch.float64),torch.tensor(valid),None).numpy()
    if not np.allclose(np.linalg.norm(n,axis=-1),1,rtol=1e-6):
        raise ValueError('invalid reference normals')
    return p.astype(float),n,valid,target,area_weights(p)


def measure(ref,q):
    from surfnet.eval.score import summary
    from surfnet.eval.score_gpu import score_surface
    p,n,v,s,weights = ref
    if q is None:  # Failure charge. Ignore a wholly substituted bridge.
        covered = np.zeros((40,40),bool)
        far = covered.copy()
        score = 0.0
        sha = ''
    else:
        result = score_surface(p,n,v,v,s,q,v,device='cpu',max_points=1,chunk=200)
        score = round(100*summary(result,s,SPACING)['score'],2)
        covered = result['covered'][s].reshape(40,40)
        depth = np.abs(result['error'][s]).reshape(40,40)
        if not np.isfinite(depth[covered]).all():
            raise ValueError('nonfinite depth')
        far = covered & (depth >= SPACING/2)
        sha = digest(q)
    bad = (~covered) | far
    count = int(bad.sum())
    row = dict(score=score,bad=count,uncovered=int((~covered).sum()),distant=int(far.sum()),
               error_pct=round(count/16,4),failed=int(count>160),
               connected_mm2=area(weights,bad),total_mm2=round(float(weights.sum()),9),
               xyz_sha256=sha)
    return row,np.where(covered,far.astype('u1'),2).astype('u1')


def load_pair(path,p):
    run = path/'run'
    check_inputs(run,p)
    rep = json.loads((run/'report.json').read_bytes())
    coverage = float(rep['covered'])
    if rep['known_cells'] != 1600 or rep['solve_cells'] != 1600 or not 0 <= coverage <= 1:
        raise ValueError('invalid GrowPatch report')
    edited = path/'smooth/surface.tifxyz'
    refusal = path/'refused.txt'
    if rep['growpatch_failed'] or coverage == 0:
        if edited.exists() or refusal.exists():
            raise ValueError('unexpected edit of failed run')
        return 'gp_failed',coverage,None,None,0.0
    base = read_surface(run/'surface',p)
    if refusal.exists():
        if edited.exists() or not refusal.read_text().strip():
            raise ValueError('ambiguous refusal')
        return 'refused',coverage,base,base,0.0
    smooth = read_surface(edited,p)
    maximum = float(np.linalg.norm(smooth-base,axis=-1).max())
    if maximum>2:
        raise ValueError('displacement exceeds two voxels')
    return 'ok',coverage,base,smooth,round(maximum,9)


def paired(parent, info, p):
    name = info['case']
    status,coverage,base,edit,max_vox = load_pair(parent/name,p)
    ref = truth(p)
    before,b = measure(ref,base)
    after,a = measure(ref,edit) if status == 'ok' else (before,b)
    fixed = int(((b!=0)&(a==0)).sum())
    damaged = int(((a!=0)&(b==0)).sum())
    if fixed-damaged != before['bad']-after['bad']:
        raise ValueError('inconsistent transitions')
    header = dict(case=name,cohort=info['cohort'],status=status,coverage=coverage)
    row = dict(**header,g_score=before['score'],smooth_score=after['score'],
               g_bad=before['bad'],smooth_bad=after['bad'],fixed=fixed,damaged=damaged,
               g_failed=before['failed'],smooth_failed=after['failed'],
               g_connected_mm2=before['connected_mm2'],smooth_connected_mm2=after['connected_mm2'],
               delta_mm2=round(after['connected_mm2']-before['connected_mm2'],9),
               max_vox=max_vox)
    metrics = [dict(**header,method=method,**values)
               for method,values in [('growpatch',before),('smooth',after)]]
    return row,metrics,np.stack([b,a])


def summarize(cohort, rows):
    size = len(rows)
    ids = [r['case'] for r in rows]
    if not size or len(set(ids)) != size:
        raise ValueError('empty or duplicated cohort')
    def total(key):
        return sum(r[key] for r in rows)
    result = dict(cohort=cohort,cases=size,targets=1600*size,
                  gp_failed=sum(r['status']=='gp_failed' for r in rows),
                  refused=sum(r['status']=='refused' for r in rows))
    for prefix in ('g_','smooth_'):
        result[prefix+'score'] = round(mean(r[prefix+'score'] for r in rows),6)
        result[prefix+'bad'] = total(prefix+'bad')
        result[prefix+'error_pct'] = round(total(prefix+'bad')/(16*size),6)
        result[prefix+'failed'] = total(prefix+'failed')
        result[prefix+'failure_pct'] = round(total(prefix+'failed')*100/size,6)
        result[prefix+'connected_mm2'] = round(total(prefix+'connected_mm2'),9)
    result.update(fixed=total('fixed'),damaged=total('damaged'),delta_mm2=round(total('delta_mm2'),9),
                  area_up=sum(r['delta_mm2']>0 for r in rows),
                  area_down=sum(r['delta_mm2']<0 for r in rows),
                  area_equal=sum(r['delta_mm2']==0 for r in rows),
                  rescued=sum(r['g_failed']>r['smooth_failed'] for r in rows),
                  newly_failed=sum(r['g_failed']<r['smooth_failed'] for r in rows))
    return result


def score(work, up, inputs, out):
    upstream(up)
    import torch
    torch.set_num_threads(1)
    cases = list(references(work))
    with (inputs/'cases.csv').open(newline='') as f:
        if [r for r,_ in cases] != list(csv.DictReader(f)):
            raise ValueError('case list changed')
    if out.exists():
        raise FileExistsError(out)
    pairs,counts,labels = [],[],{}
    for info,p in cases:
        row,data,maps = paired(inputs,info,p)
        pairs.append(row)
        counts.extend(data)
        labels[info['case']] = maps
    groups = ['atlas4500','atlas5500','atlas','graph']
    summary = [summarize(g,[r for r in pairs if r['cohort'].startswith(g)]) for g in groups]
    if [r['cases'] for r in summary] != [5,5,10,43]:
        raise ValueError('unexpected group counts')
    out.mkdir()
    save(out/'paired.csv',pairs)
    save(out/'counts.csv',counts)
    save(out/'summary.csv',summary)
    # Per case two 40 x 40 masks ordered G, smooth. 0 pass, 1 distant, 2 uncovered.
    np.savez_compressed(out/'masks.npz',**labels)
    for row in summary:
        print(row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('work','up','inputs','out'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    score(args.work,args.up,args.inputs,args.out)
