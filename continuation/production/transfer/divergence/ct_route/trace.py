"""Continue an axial CT trace from a start and coarse heading. No candidate endpoints."""
import numpy as np
from scipy.ndimage import gaussian_filter as blur, gaussian_filter1d
from slabs import HALF,SPAN,DEPTH,axes
from catalog import SCALE

STEPS=np.arange(-3,4)
CENTER=np.arange(-4,5,2)


def costs(image):
    """Reward a bright ridge with a tangent parallel to motion, resist dark gaps."""
    img=blur(image.astype(float),.95)
    residual=img-blur(img,5)
    scale=np.sqrt(blur(residual**2,6)+1.)
    ridge=np.clip(.55+.52*residual/scale,0.,1.)
    along,across=np.gradient(img)
    xx,xy,yy=[blur(x,2.0) for x in (along**2,along*across,across**2)]
    v=STEPS/2.
    # A step along a sheet has small directional derivative.
    mis=(xx[...,None]+2*xy[...,None]*v+yy[...,None]*v**2)/(
        (1+v**2)*(xx+yy+.15)[...,None])
    value=1.6*(1-ridge[...,None])**2+1.8*mis+.035*v**2
    value[img<=1]=100.
    return value.astype(np.float32)


def walk(image):
    """Two-sample moves, 32-move horizon. Commit eight at a time."""
    c=costs(image)
    w=image.shape[1]
    j=np.arange(w)[:,None]
    dest=j+STEPS
    valid=(0<=dest)&(dest<w)
    dst=np.clip(dest,0,w-1)
    lo,hi=(j+dst)//2,(j+dst+1)//2
    k=np.arange(len(STEPS))
    penalty=(.20*(STEPS[:,None]-STEPS[None,:])**2).astype(np.float32)
    cost=(c[1::2,lo,k]+c[1::2,hi,k]+2*c[2::2,dst,k])*.25
    cost[:,~valid]=np.inf
    path=[w//2]
    prev=3
    for start in range(0,len(cost),8):
        val=np.zeros((w,len(STEPS)),np.float32)
        choice=[]
        for at in range(min(start+32,len(cost))-1,start-1,-1):
            a=cost[at]+val[dst,k]
            score=a[:,None,:]+penalty
            val=score.min(2)
            if at<start+8:
                choice.append(score.argmin(2))
        for pick in reversed(choice):
            prev=pick[path[-1],prev]
            path.append(int(path[-1]+STEPS[prev]))
    return np.array(path)


def predict(block,p,b,scroll):
    if block.shape!=(2*DEPTH+1,SPAN+1,2*HALF+1) or not np.isfinite(block).all():
        raise ValueError('invalid slab')
    views=gaussian_filter1d(block.astype(float),1.4,axis=0)[DEPTH+CENTER]
    tracks=np.stack([walk(img) for img in views])
    x=np.arange(0,SPAN+1,2)
    q=np.zeros((*tracks.shape,3),float)
    q[...,:2]=np.stack([np.broadcast_to(x,tracks.shape),tracks-HALF],-1)@axes(b)
    q[...,2]=CENTER[:,None]
    q=q*SCALE[scroll]+p
    good=(np.abs(tracks-HALF)<HALF-3)
    good &= views[np.arange(len(CENTER))[:,None],x,tracks]>1
    if not good[2,0]:
        raise ValueError('start outside CT')
    # Mark unavailable pixels explicitly. Do not bridge gaps on a path.
    good=np.logical_and.accumulate(good,axis=1)
    q[~good]=-1
    return q.astype('<f4')


def ribbon(q,scroll):
    """Return a connected prefix only. Adjacent rows must stay close."""
    valid=(q>=0).all((0,2))
    close=(np.linalg.norm(np.diff(q.astype(float),axis=0),axis=2)<=4.5*SCALE[scroll]).all(0)
    n=int(np.logical_and.accumulate(valid&close).sum())
    return q[:,:n].copy()
