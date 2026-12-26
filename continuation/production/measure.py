"""Use the original CPU evaluator and count connected area on the same targets."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.ndimage import label

from continuous import CASES
from generate_cases import check_source, digest, metadata


def area(grid,passed):
    if grid.shape!=(320,320,3) or passed.shape!=(320,320):
        raise ValueError('wrong target shape')
    a,b,c,d=grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:]
    area=(np.linalg.norm(np.cross(b-a,c-a),axis=-1)+
          np.linalg.norm(np.cross(c-a,d-a),axis=-1))*(.009362**2/2)
    good=passed[:-1,:-1]&passed[1:,:-1]&passed[1:,1:]&passed[:-1,1:]
    islands,_=label(good)
    start=np.unique(islands[:,0])
    linked=np.isin(islands,start[start>0])
    return [round(float(x),6) for x in (area.sum(),area[good].sum(),area[linked].sum())]


def measure(job):
    from surfnet.eval.score import summary
    from surfnet.eval.score_gpu import score_surface
    method,name,src,case,pin,info,out,chunk=job
    with np.load(case/'arrays.npz',allow_pickle=False) as f:
        if digest(f)!=pin or json.loads((case/'case.json').read_text())!=info['case']:
            raise ValueError('wrong inputs')
        p,n,v,k,s=[f[key] for key in ('P','N','V','K','S')]
    with np.load(src,allow_pickle=False) as f:
        q,w=f['Q'],f['VQ']
    if (q.shape!=p.shape or w.shape!=v.shape or w.dtype!=bool or not w[k].all()
        or (w&~(k|s)).any() or not np.array_equal(q[k],p[k]) or not np.isfinite(q[w]).all()
        or not np.allclose(np.linalg.norm(n[s],axis=-1),1.,atol=1e-6)):
        raise ValueError('invalid geometry or moved seed')
    spacing=info['case']['spacing_vox']
    result=score_surface(p.astype(float),n.astype(float),v,k|s,s,q.astype(float),w,
                         device='cpu',chunk=chunk,max_points=1)
    stats=summary(result,s,spacing)
    covered=result['covered'][s]
    dist=np.abs(result['error'][s])
    if not np.isfinite(dist[covered]).all() or len(dist)!=102400:
        raise ValueError('incomplete score')
    good=covered&(dist<spacing/2)
    bad=~good.reshape(320,320)
    total,agree,connected=area(p[s].reshape(320,320,3).astype(float),~bad)
    cuts=[0,40,80,160,240,320]
    bands={f'errors_{a}_{b}':int(bad[:,a:b].sum()) for a,b in zip(cuts,cuts[1:])}
    reported=info['methods']['G']
    rec=dict(case=name,method=method,score=round(100*stats['score'],2),
             wrong_pct=round(100*stats['wrong_sheet'],2),failed=int(bad.mean()>.10),
             bad=int(bad.sum()),uncovered=int((~covered).sum()),distant=int((covered&~good).sum()),
             valid_nodes=int(w[s].sum()),total_mm2=total,passing_mm2=agree,connected_mm2=connected,
             published_G_score=round(100*reported['score'],2),
             published_G_wrong_pct=round(100*reported['wrong_sheet'],2),**bands,
             xyz_sha256=hashlib.sha256(q[w].astype('<f4').tobytes()).hexdigest())
    np.savez_compressed(out/(name+'.npz'),bad=bad,covered=covered.reshape(320,320),
                        error=result['error'][s].reshape(320,320))
    print(method,name,rec['score'],rec['bad'],rec['connected_mm2'],flush=True)
    return rec


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('up','cases','predictions','out'):
        cli.add_argument(key,type=Path)
    cli.add_argument('method',choices=('pilot','wide','transport','expanded','growpatch','snap','smooth'))
    cli.add_argument('--jobs',type=int,default=1)
    cli.add_argument('--chunk',type=int,default=200)
    cli.add_argument('--second',action='store_true')
    a=cli.parse_args()
    up=a.up.resolve()
    pins=check_source(up)
    sys.path.insert(0,str(up))
    import torch
    torch.set_num_threads(1)
    rows=metadata(up)
    direct=a.method in ('growpatch','snap','smooth')
    if a.second and not direct:
        cli.error('second applies only to direct comparisons')
    names=([CASES[2]] if a.second else CASES[:1]) if direct else CASES
    jobs=[(a.method,name,a.predictions/(name+'.npz'),a.cases/name,
           pins['cases'][name],rows[name],a.out,a.chunk) for name in names]
    a.out.mkdir()
    with ThreadPoolExecutor(a.jobs) as ex:
        table=list(ex.map(measure,jobs))
    with (a.out/'scores.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)


if __name__=='__main__':
    main()
