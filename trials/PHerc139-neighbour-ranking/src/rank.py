"""Rank the target across draws and the full population. No classifier is fitted."""
from collections import defaultdict,Counter
from scipy.ndimage import maximum_filter1d
from scipy.spatial import cKDTree
from surface import Path,np,PITCH,hashlib,grid,rows,cf,csv,json,argparse
from acquire import extra

def loc(x,m,r):
    if 'rc' in r:return *r['rc'],None
    pin=np.array([float(r[a]) for a in 'xyz'])
    d=x-pin
    d=np.einsum('ijk,ijk->ij',d,d)
    d[m==0]=np.inf
    a,b=np.unravel_index(d.argmin(),m.shape)
    return int(a),int(b),float(np.sqrt(d[a,b])*PITCH)

def score(good,edges,k):
    # A window over edge origins extends k-4 columns to the right of centre.
    b=maximum_filter1d(edges,5,axis=0,mode='constant',cval=-np.inf)
    b=maximum_filter1d(b,k,axis=1,mode='constant',cval=-np.inf)
    s=np.full(good.shape,-np.inf)
    s[2:-2,3:3+b.shape[1]-k+1]=b[2:-2,3:3+b.shape[1]-k+1]
    s[~good]=-np.inf
    return s

def cumsum_count(e):
    z=np.pad(np.isfinite(e).astype('i4'),((1,0),(1,0))).cumsum(0,dtype='i4').cumsum(1,dtype='i4')
    return z[5:,7:]+z[:-5,:-7]-z[5:,:-7]-z[:-5,7:]

def run_turn(cache,work,t,group):
    x,m=grid(cache,t)
    with np.load(work/f'{t:03}.npz') as z:
        with np.errstate(invalid='ignore'):
            g=z['inner']-z['outer']
            change=np.diff(g,axis=1)
    edge=np.where(np.isfinite(change),abs(change),-np.inf)
    results=[]
    for r in group:
        a,b,d=loc(x,m,r)
        results.append(dict(dataset=r['dataset'],record=r['row'],window=r.get('window',''),turn=t,
             z=r.get('z',''),y=r.get('y',''),x=r.get('x',''),r=a,c=b,pin_um=d,
             kind=r.get('kind',''),marked=r.get('marked',''),look3=r.get('look_3',''),look4=r.get('look_4',''),
             n_defect_looks=sum(r[k] in ('jump','fold cut short') for k in ['look_3','look_4']) if r['dataset']=='search' else ''))
    for k in (7,6):
        s=score(m>0,edge,k)
        eligible=np.flatnonzero(np.isfinite(s))
        picks=np.random.default_rng([20261230,t]).choice(eligible,4000,replace=True)
        draw=s.ravel()[picks];pool=s.ravel()[eligible]
        if k==7:
            y,c=np.unravel_index(eligible,m.shape)
            counts=cumsum_count(edge)[y-2,c-3]
            bins=np.digitize(counts,[18,35])
            needle=cKDTree(x[m>=2])
            flags=np.isfinite(needle.query(x[y,c],distance_upper_bound=np.nextafter(150/PITCH,np.inf))[0])
        for rec in results:
            a,b=rec['r'],rec['c']
            crop=edge[a-2:a+3,b-3:b-3+k]
            v=s[a,b]
            n=int(np.isfinite(crop).sum())
            rec[f'pairs{k}']=n
            if rec['pin_um'] is not None and rec['pin_um']>150:
                rec['status']='unmatched_pin';continue
            if crop.shape!=(5,k) or not np.isfinite(v):
                if k==7:rec['status']='no_supported_pair'
                continue
            if crop.max()!=v:raise RuntimeError('window mismatch')
            ge=int((draw>=v).sum())
            tail=(ge+1)/4001
            rec[f'score{k}_um']=float(v)
            rec[f'draw{k}']=tail
            rec[f'population{k}']=float((pool>=v).mean())
            rec[f'eligible{k}']=len(pool)
            if k==6:continue
            index=np.searchsorted(eligible,a*m.shape[1]+b)
            if counts[index]!=n or eligible[index]!=a*m.shape[1]+b:raise RuntimeError('wrong alignment')
            u,w=np.unravel_index(crop.argmax(),crop.shape)
            rec.update(status='ranked',peak_row=int(a-2+u),peak_column=int(b-3+w),ge4000=ge,top11=tail<=.11,
                       mark_near_center=bool(flags[index]),same_turn_mark_fraction=float(flags.mean()),
                       picks_sha256=hashlib.sha256(picks.astype('<i8').tobytes()).hexdigest())
            f=flags==flags[index];l=bins==bins[index]
            for key,mask in [('marks',f),('coverage',l),('joint',f&l)]:
                rec['eligible_'+key]=int(mask.sum())
                rec['tail_'+key]=float((pool[mask]>=v).mean())
            rec['edge_bins']=['1-17','18-34','35'][bins[index]]
    return results

def save(items,path):
    cols=list(dict.fromkeys(k for row in items for k in row))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols)
        w.writeheader();w.writerows(items)

def summarize(grp,field='draw7'):
    vals=[r[field] for r in grp if field in r]
    return dict(n=len(vals),median=float(np.median(vals)) if vals else None,
                top={str(k):sum(v<=k/100 for v in vals) for k in (1,5,10,11,20)})

def bootstrap_draws(rows):
    # Draw counts from joint same-turn tail intervals (including tied scores).
    # These multinomials are equivalent to resampling centres with replacement.
    hits=np.zeros(1000,int)
    for t in sorted(set(r['turn'] for r in rows)):
        p=np.sort([r['population7'] for r in rows if r['turn']==t])
        rng=np.random.default_rng([20261230,t,1000])
        counts=rng.multinomial(4000,np.diff(np.r_[0,p,1]),size=len(hits))
        hits+=(((1+counts.cumsum(1)[:,:-1])/4001)<=.11).sum(1)
    return {str(int(k)):int(v) for k,v in sorted(Counter(hits).items())}

def main():
    p=argparse.ArgumentParser()
    for name in ['cache','work','out']:p.add_argument(name,type=Path)
    p.add_argument('--primary-only',action='store_true')
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    groups=defaultdict(list)
    for r in rows(a.cache):groups[r['turn_id']].append(dict(r,dataset='main'))
    if not a.primary_only:
        for r in extra(a.cache):groups[r['turn_id']].append(dict(r,dataset='search'))
    for title,rc in [('C',(86,504)),('P78T64-left',(395,219)),('P78T64-right',(395,220))]:
        groups[64].append(dict(row=title,rc=rc,dataset='known'))
    with cf.ThreadPoolExecutor(3) as threads:
        allrows=[r for result in threads.map(lambda t:run_turn(a.cache,a.work,t,groups[t]),sorted(groups)) for r in result]
    mainrows=sorted((r for r in allrows if r['dataset']=='main'),key=lambda r:r['record'])
    more=sorted((r for r in allrows if r['dataset']=='search'),key=lambda r:r['record'])
    save(mainrows,a.out/'primary.csv')
    save([r for r in allrows if r['dataset']=='known'],a.out/'known.csv')
    if more:save(more,a.out/'followup.csv')
    kept=[r for r in mainrows if r['status']=='ranked']
    d={k:summarize(mainrows,k) for k in ['draw7','population7','draw6','population6','tail_marks','tail_coverage','tail_joint']}
    for field in ['marked','kind','mark_near_center']:
        for v in set(r[field] for r in kept):d[field+'_'+str(v)]=summarize([r for r in kept if r[field]==v])
    d['without_t064']=summarize([r for r in kept if r['turn']!=64])
    d['repeat_counts']=bootstrap_draws(kept)
    windows=sorted(set(r['window'] for r in kept))
    rates=[np.mean([r['top11'] for r in kept if r['window']==w]) for w in windows]
    d.update(turns=len(set(r['turn'] for r in kept)),windows=len(windows),equal_window_share=float(np.mean(rates)),
             windows_hit=int(np.count_nonzero(rates)),all_centres=sum({r['turn']:r['eligible7'] for r in kept}.values()),
             omitted=[r['record'] for r in mainrows if r['status']!='ranked'])
    if more:
        d['followup']={str(i):summarize([r for r in more if r['n_defect_looks']==i]) for i in range(3)}
    (a.out/'summary.json').write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
    print(json.dumps(d))
if __name__=='__main__':main()
