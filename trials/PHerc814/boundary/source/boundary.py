"""Read-only PHerc. 814 CT boundary diagnostics. No use of the central 7 x 7."""
import numpy as np
from scipy.ndimage import gaussian_filter1d

PITCH = (9.362, 2.399)
SCAN = ('20250804134230', '20260309142202')
DEPTH = (np.arange(-144,145,8), np.arange(-150,151,3))
R,C = np.indices((11,11))
RIM = np.maximum(abs(R-5),abs(C-5)) >= 4
RC = np.argwhere(RIM)
MARKS = (RC[:,0]==5)&np.isin(RC[:,1],[1,9])

def masked(tile):
    a=np.asarray(tile)
    if a.shape!=(11,11,3) or a.dtype.kind not in 'fiu':
        raise ValueError('Expected an 11 by 11 XYZ array')
    b=np.full(a.shape,-1.,dtype=float)
    b[RIM]=a[RIM]
    if not np.isfinite(b[RIM]).all() or (b[RIM]<0).any():
        raise ValueError('Boundary not fully measured')
    return b

def unit(x):
    norm=np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.isfinite(norm).all() or np.min(norm)<1.e-8:
        raise ValueError('Degenerate local frame')
    return x/norm

def frame(tile,n=0):
    g=masked(tile)
    def delta(i,j,di,dj):
        def at(a,b):
            return g[a,b] if 0<=a<11 and 0<=b<11 and RIM[a,b] else g[i,j]
        return at(i+di,j+dj)-at(i-di,j-dj)
    a,b=[unit(np.array([delta(i,j,*d) for i,j in RC])) for d in [(1,0),(0,1)]]
    z=unit(np.cross(a,b))
    if n==0:
        edges=[]
        for axis in [0,1]:
            ok=np.take(RIM,range(10),axis)&np.take(RIM,range(1,11),axis)
            edges.extend(np.linalg.norm(np.diff(g,axis=axis)[ok],axis=-1)*PITCH[0])
        low,med,high=np.percentile(edges,[0,50,100])
        if not 130<=med<=200 or low<.5*med or high>1.5*med:
            raise ValueError('Rim spacing outside the Ridge working range')
        m=np.zeros_like(g);m[RIM]=z
        for ax in [0,1]:
            pair=np.take(m,range(10),ax)*np.take(m,range(1,11),ax)
            ok=np.take(RIM,range(10),ax)&np.take(RIM,range(1,11),ax)
            if (pair.sum(-1)[ok]<=0).any():raise ValueError('Rim orientation reversal')
    return a,b,z

def coordinates(tile,n=0):
    g=masked(tile)
    a,b,z=frame(g,n)
    offset=np.stack([np.zeros_like(a),a,-a,b,-b],axis=1)*(36 if n==0 else 12)
    return g[RIM][:,None,None,:]+(z[:,None,None,:]*DEPTH[n][None,:,None,None]
        +offset[:,None,:,:])/PITCH[n]

def longest(flags):
    a=np.zeros((11,11),bool);a[RIM]=flags
    side=np.r_[a[1,1:10],a[2:9,9],a[9,9:0:-1],a[8:1:-1,1]]
    run=best=0
    for v in np.tile(side,2):
        run=run+1 if v else 0
        best=max(best,run)
    return min(best,32)

def samples(a,n=0):
    v=np.asarray(a,float)
    if v.shape!=(72,len(DEPTH[n]),5):raise ValueError('Unexpected sample dimensions')
    if np.isinf(v).any() or (v<0).any() or (v>255).any():raise ValueError('Unexpected CT values')
    # Source zero is unobserved. Decoded mixtures touching missing CT are NaN.
    return (np.isfinite(v)&(v>0)).all(axis=(1,2)),v

def classify(raw):
    ok,v=samples(raw)
    prof=np.median(v,axis=2)
    lo,hi=np.percentile(prof[ok],[10,90]) if ok.any() else (0.,0.)
    y=gaussian_filter1d(np.clip((prof-lo)/max(hi-lo,1),0,1),1,axis=-1,mode='reflect')
    support=y[:,17:20].mean(axis=1)
    flank=np.minimum(y[:,:15].max(1),y[:,22:].max(1))
    valid=ok & (hi-lo>=30)
    dark=valid & (support<=.32) & (flank>=np.maximum(.48,support+.30))
    weak=valid & (support<.28) & ~dark
    flags=weak|dark
    labels=np.select([~valid,dark,weak],['UNKNOWN','DARK','WEAK'],default='CLEAR')
    reasons=[]
    if not ok.all():reasons.append('Incomplete CT at one or more boundary vertices')
    if hi-lo<30:reasons.append('Insufficient contrast across the two rings')
    if (dark&MARKS).any():reasons.append('A central transect endpoint sits in a dark trough')
    if flags.sum()>=12:reasons.append('At least 12 boundary vertices have low support')
    if longest(flags)>=3:reasons.append('Three or more neighboring inner vertices have low support')
    return dict(states=labels.tolist(),support=[float(v) if b else None for v,b in zip(support,valid)],
                decision='HOLD' if reasons else 'REVIEW',reasons=reasons,
                contrast=[float(lo),float(hi)],inner_run=longest(flags))

def baseline(raw):
    # Signal component of the older ct_align/refine.py rule, on the same rim-only frame.
    ok,v=samples(raw)
    pro=v.mean(2)
    lo,hi=np.percentile(pro[ok],[10,90]) if ok.any() else (0.,0.)
    sm=gaussian_filter1d(np.clip((pro-lo)/max(25,hi-lo),0,1),1.25,axis=1,mode='reflect')
    weak=ok & (sm[:,15:22].max(1)<.28)
    hold=not ok.all() or hi-lo<30 or weak.sum()>=12 or longest(weak)>=3
    return dict(baseline_weak=[bool(x) if b else None for x,b in zip(weak,ok)],
                baseline_decision='HOLD' if hold else 'REVIEW')

def inspector_case(info,tile,raw):
    tile=masked(tile);frame(tile);rep=classify(raw)
    v=[]
    for i,(r,c) in enumerate(RC):
        v.append(dict(r=int(r),c=int(c),xyz=tile[r,c].tolist(),
            profile=[float(a) if np.isfinite(a) else None for a in np.median(raw[i],axis=-1)],
            support=rep['support'][i],state=rep['states'][i]))
    return dict(**{k:info[k] for k in ['id','segment','row','col']},
                scan=SCAN[0],pitch_um=PITCH[0],decision=rep['decision'],reasons=rep['reasons'],
                depth_um=DEPTH[0].tolist(),vertices=v)
