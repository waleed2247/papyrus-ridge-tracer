"""Independent reference checks of the compiled geometry and both rankings."""
import argparse, csv, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from surface import grid,near,PITCH,rows
from rank import score,cumsum_count
from reference_distance import distances

def load(f):
    with f.open() as stream:return list(csv.DictReader(stream))

def check_draws(replay):
    for r in load(replay/'primary.csv')+load(replay/'followup.csv'):
        if r['status']!='ranked':continue
        assert (int(r['ge4000'])+1)/4001==float(r['draw7'])
        assert (float(r['draw7'])<=.11)==(r['top11']=='True')

def compare(cache,work,replay):
    check_draws(replay)
    stats={'windows':0,'point_queries':0,'missing':0,'max_error_um':0.,'max_score_error_um':0.}
    main=load(replay/'primary.csv')
    assert len(main)==28
    v=load(replay/'vertex.csv')
    for a,b in zip(main,v,strict=True):
        assert (a['record'],a['r'],a['c'])==(b['record'],b['row'],b['column'])
    for t in sorted(set(int(r['turn']) for r in main+load(replay/'followup.csv'))):
        x,m=grid(cache,t)
        checks=[r for name in ['primary','known','followup'] for r in load(replay/(name+'.csv')) if int(r['turn'])==t]
        ii,jj=grid(cache,t-1),grid(cache,t+1)
        with np.load(work/f'{t:03}.npz') as f:
            inner=f['inner'];outer=f['outer']
        good=(m>0)&np.isfinite(inner)&np.isfinite(outer)
        with np.errstate(invalid='ignore'):
            e=np.abs(np.diff(inner-outer,axis=1))
        e[~np.isfinite(e)]=-np.inf
        eligible=np.flatnonzero(np.isfinite(score(m>0,e,7)))
        yy,xx=np.unravel_index(eligible,m.shape)
        # Independent brute-force maximum of the 35 left edges for all eligible centres.
        values=np.full(len(xx),-np.inf)
        for dy in range(-2,3):
            for dx in range(-3,4):
                np.maximum(values,e[yy+dy,xx+dx],out=values)
        assigned=score(m>0,e,7)
        assert np.array_equal(values,assigned.flat[eligible])
        refs=np.random.default_rng([20261230,t]).integers(len(values),size=4000)
        stats['centres']=stats.get('centres',0)+len(eligible)
        a,b=map(int,np.unravel_index(eligible[refs[0]],m.shape))
        checks.append(dict(r=a,c=b,dataset='random',record='example',status='ranked'))
        for r in checks:
            a,b=int(r['r']),int(r['c'])
            sl=np.s_[a-2:a+3,b-3:b+5]
            valid=m[sl]>0
            q=x[sl][valid]
            ref=[]
            for (y,mark),d in [(ii,inner),(jj,outer)]:
                got=distances(q,y,mark>0,mark>0,radius=500/PITCH)[0]*PITCH
                expected=d[sl][valid]
                np.testing.assert_allclose(got,expected,rtol=0,atol=1.e-6)
                keep=np.isfinite(got)
                stats['missing']+=int((~keep).sum())
                stats['point_queries']+=len(q)
                stats['max_error_um']=max(stats['max_error_um'],float(np.abs(got[keep]-expected[keep]).max(initial=0)))
                z=np.full(valid.shape,np.nan)
                z[valid]=np.where(keep,got,np.nan)
                ref.append(z)
            changes=np.abs(np.diff(ref[0]-ref[1],axis=1))
            stats['windows']+=1
            if r['dataset']=='random':
                assert abs(np.nanmax(changes)-values[refs[0]])<1e-6
                continue
            for k in [6,7]:
                observed=changes[:,:k]
                assert np.isfinite(observed).sum()==int(r[f'pairs{k}'])
                if not np.isfinite(observed).any():continue
                err=abs(float(r[f'score{k}_um'])-np.nanmax(observed))
                assert err<1e-6
                stats['max_score_error_um']=max(stats['max_score_error_um'],float(err))
            if r['status']=='ranked':
                s=float(r['score7_um'])
                assert np.mean(values>=s)==float(r['population7'])
                assert np.count_nonzero(values[refs]>=s)==int(r['ge4000'])
            if r['dataset']=='main' and r['record']=='19':
                loc=np.array([int(r[i]) for i in 'xyz'],float)
                y,mark=jj
                dd=distances(np.vstack([loc,x[a,b],q]),y,mark>0,mark>0,radius=5000/PITCH)[0]*PITCH
                stats['dropout_outer_from_pin_um']=float(dd[0])
                stats['dropout_outer_from_centre_um']=float(dd[1])
                stats['dropout_nearest_outer_um']=float(dd[2:].min())
    return stats

def fixtures():
    rng=np.random.default_rng(171)
    for k in (6,7):
        e=rng.uniform(0,2,(23,29))
        e[rng.uniform(size=e.shape)>.5]=-np.inf
        v=rng.uniform(size=(23,30))>.2
        s=score(v,e,k)
        for a,b in np.ndindex(v.shape):
            ok=v[a,b] and 2<=a<len(v)-2 and 3<=b<v.shape[1]+3-k
            assert s[a,b]==(e[a-2:a+3,b-3:b-3+k].max() if ok else -np.inf)
    for _ in range(10):
        m=rng.random((19,17))>.2
        x=rng.uniform(1,150,size=m.shape+(3,)).astype('f4')
        x[4:7]=x[3]
        q=rng.uniform(0,150,size=(93,3)).astype('f4')
        np.testing.assert_allclose(near(x,m,q,35),distances(q,x,m,m,radius=35)[0],atol=1e-7)
    m=np.ones((2,2),bool);z=np.zeros((2,2,3),dtype='f4')
    z[:,:,0]=[[0,1],[0,1]];z[:,:,1]=[[0,0],[1,1]]
    q=np.array([[.5,.5,5],[.5,.5,5.001]],dtype='f4')
    assert np.array_equal(near(z,m,q,5),[5,np.inf])
    assert np.isinf(near(z,~m,q,5)).all()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['cache','work','replay']:p.add_argument(k,type=Path)
    a=p.parse_args()
    fixtures()
    print(json.dumps(compare(a.cache,a.work,a.replay),indent=2))
