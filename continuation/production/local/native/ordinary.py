"""Propose limited review edits on an ordinary VC3D TIFXYZ, in its original grid."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import numpy as np
from scipy import ndimage as ndi
import tifffile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1])]
import grow_io as io
import forecast
from coherent import coherent
from refine import SCANS
from fetch_support import fetch, keys
from snap import samples
from repair import proposal, unsafe, mesh


def channel(s,*stems):
    """Use the same TIFF aliases that grow_io accepts and preserves."""
    names=[name for name in s.channels if Path(name).stem.lower() in stems]
    if len(names)>1:
        raise ValueError('ambiguous '+stems[0]+' channels')
    return s.channels[names[0]] if names else None


def selection(s,box):
    """Checked coordinates are *always* in input row, column order."""
    gen=channel(s,'generation','generations')
    if gen is not None and gen.dtype.kind not in 'iu':
        raise ValueError('expected integer generations')
    if box is None:
        if gen is None:
            raise ValueError('no generations.tif, specify an approved rectangle')
        keep=s.valid & (gen==1)
    else:
        r,c,h,w=box
        if min(r,c)<0 or min(h,w)<1 or r+h>s.valid.shape[0] or c+w>s.valid.shape[1]:
            raise ValueError('approved rectangle out of bounds')
        keep=np.zeros_like(s.valid)
        keep[r:r+h,c:c+w]=True
    if not keep.any() or not s.valid[keep].all():
        raise ValueError('missing or invalid checked seed')
    return keep


def region(q,keep,step,pitch):
    """Inscribed square at the approved edge. Never bridge a missing vertex."""
    r,c=np.where(keep)
    h,w=int(np.ptp(r))+1,int(np.ptp(c))+1
    if h*w!=len(r):
        raise ValueError('seed must be rectangular, use --box for a checked subset')
    row,end=int(r.min()),int(c.max())
    n=min(h,w,1+int(79*47.46/(step*pitch)))
    row+=(h-n)//2
    k=step*pitch/47.46
    m=1+int((n-1)*k)
    if not 20<=m<=80:
        raise ValueError('checked square must span at least 19 analysis intervals')
    rr=row+(n-1)/2+(np.arange(m)-(m-1)/2)/k
    cc=end+np.arange(1-m,m+1)/k
    last=min(int(np.ceil(cc[-1])),q.shape[1]-1)
    while last>end and (q[row:row+n,end+1:last+1]<=0).any():
        last-=1
    cols=min(m,int((last-end)*k+1.e-6))
    if cols<20:
        return None
    cc=cc[:m+cols]
    if rr.min()<row-1.e-6 or rr.max()>row+n-1+1.e-6 or cc.min()<end-n+1-1.e-6:
        raise ValueError('analysis footprint')
    rr=np.clip(rr,row,row+n-1)
    cc=np.clip(cc,end-n+1,last)
    rr,cc=np.meshgrid(rr,cc,indexing='ij')
    dense=sample(q,rr,cc)
    if not (dense>0).all():
        raise ValueError('invalid analysis grid')
    return dense,m,rr[:,0],cc[0],k


def sample(q,r,c):
    return np.stack([ndi.map_coordinates(a,[r,c],order=1,mode='nearest')
                     for a in np.moveaxis(q,-1,0)],-1)


def transfer(q,allowed,region_data,fit):
    """Lift displacement only. Preserve raw nodes when the fine edit is zero."""
    base,m,rows,cols,k=region_data
    if fit.shape!=base.shape or not np.array_equal(fit[:,:m],base[:,:m]):
        raise ValueError('mismatched input or moved checked strip')
    r,c=np.nonzero(allowed)
    take=(r>=rows[0]-1e-6)&(r<=rows[-1]+1e-6)&(c>cols[m-1])&(c<=cols[-1]+1.e-6)
    r,c=r[take],c[take]
    if len(r)==0:
        return q.copy(),0
    shift=sample(fit.astype(float)-base,(r-rows[0])*k,(c-cols[0])*k)
    # Preserve mesh topology, including one ring outside the edited region.
    region=np.s_[max(0,r.min()-3):r.max()+4,max(0,c.min()-3):c.max()+4]
    old=mesh(q[region].astype(float))
    for j in range(10):
        out=q.copy()
        out[r,c]=q[r,c]+shift*2.**(-j)
        moved=(out[region]!=q[region]).any(2)
        if not (out[r,c]>0).all() or not np.isfinite(out[r,c]).all():
            continue
        if not (unsafe(old,out[region].astype(float))&moved).any():
            return out,j
    return q.copy(),-1


def correct(rect,m,scan,level,download,pins):
    _,_,_,shape,base=SCANS[scan]
    paths=['.zarray']+keys(rect)
    if not download and not all((level/key).is_file() for key in paths):
        raise FileNotFoundError('M7 cache incomplete')
    if pins is not None and not set(paths)<=pins.keys():
        raise ValueError('unverified M7 cells')
    hashes=dict(fetch(level,key,pins,base=base) for key in paths)
    used={}
    try:
        smooth,bias=coherent(rect,m,lambda xyz:samples(level,xyz,used,shape=shape))
    except ValueError as e:
        if str(e)!='too few votes for bias calibration':
            raise
        smooth,bias=rect.copy(),None
    if not used.items()<=hashes.items():
        raise ValueError('changed M7 bytes')
    return smooth,bias,hashes


def run(source,out,scan,side,box,ct,level,download=False,pins=None):
    """Pass ct=None for the supported M7-only operator."""
    volume,l,pitch,shape,_=SCANS[scan]
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(source.resolve()):
        raise FileExistsError('use a fresh output outside the original')
    for folder in ((level,) if ct is None else (ct,level)):
        if folder.resolve().is_relative_to(source.resolve()) or folder.resolve().is_relative_to(out.resolve()):
            raise ValueError('use separate caches')
    s=io.read(source,volume=volume,level=l,pitch_um=pitch)
    nested=s.meta.get('vc_gsfs_params',{})
    if not np.isclose(float(nested.get('voxelsize',pitch)),pitch,rtol=1.e-5,atol=0):
        raise ValueError('native VC3D pitch differs from scan')
    step=s.step_vox[0]
    if not np.isclose(step,s.step_vox[1]) or not 3<=step<=25:
        raise ValueError('expected square, 3 to 25 voxel grid step')
    if (s.xyz[s.valid]>=np.array(shape[::-1])).any():
        raise ValueError('outside scan bounds')
    checked=selection(s,box)
    movable=s.valid&~checked
    gen=channel(s,'generation','generations')
    mask=channel(s,'mask')
    if gen is not None:
        movable &= gen>1
    if mask is not None:
        movable &= mask!=0
    movable=ndi.binary_erosion(s.valid,np.ones((3,3),bool))&movable
    q=io.orient(s.xyz,side)
    k=io.orient(checked,side)
    allow=io.orient(movable,side)
    reg=region(q,k,step,pitch)
    report=dict(volume=volume,level=l,scan=scan,pitch_um=pitch,approved=int(k.sum()),
                side=side,box=box,input_sha256=s.sha256,ct={},m7={},status='short_or_missing')
    a=b=q
    if reg is not None:
        rect,m,*_=reg
        smooth,bias,mp=correct(rect,m,scan,level,download,None if pins is None else pins['m7'])
        fit,hashes,stats=smooth,{},None
        if ct is not None:
            seed=rect[:,:m].copy()
            hashes=forecast.stage(seed,ct,None if pins is None else pins['ct'],scan,download=download)
            wide,tr=forecast.from_cache(seed,ct,hashes,scan)
            fit,stats=proposal(smooth,wide[:,:rect.shape[1]],tr[:,:rect.shape[1]],m,13*9.4/pitch)
        a,j=transfer(q,allow,reg,smooth)
        b,h=transfer(q,allow,reg,fit)
        if h<0:
            b=a
        report.update(analysis_shape=list(rect.shape[:2]),bias=bias,ct=hashes,m7=mp,
                      local=stats,scale_halvings=[j,h],status='review' if (b!=q).any() else 'unchanged')
    out.mkdir()
    for key,result in [('smooth',a),('candidate',b)]:
        grid=io.restore(result,side)
        if (grid[s.valid]>=np.array(shape[::-1])).any():
            raise ValueError('candidate outside scan')
        saved=io.write(s,grid,out/key,allowed=movable)
        report[key+'_sha256']=saved.sha256
    shift=np.linalg.norm(io.restore(b,side).astype(float)-s.xyz,axis=2).astype('<f4')
    tifffile.imwrite(out/'shift_vox.tif',shift,metadata=None)
    report.update(changed=int((shift>0).sum()),max_shift_vox=float(shift.max()),
                  different_from_smooth=int((a!=b).any(-1).sum()))
    (out/'audit.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n')
    return report


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('source','out','cache'):
        p.add_argument(key,type=Path)
    p.add_argument('--scan',required=True,choices=tuple(SCANS))
    p.add_argument('--checked-side',choices=tuple(io.TURNS),required=True)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--box',type=int,nargs=4,metavar=('ROW','COL','HEIGHT','WIDTH'))
    group.add_argument('--approve-generation-one',action='store_true')
    p.add_argument('--download',action='store_true')
    p.add_argument('--experimental-ct',action='store_true',help='Research replay only. Introduced new failures on PHerc. 332.')
    p.add_argument('--pins',type=Path)
    a=p.parse_args()
    root=a.cache/a.scan
    result=run(a.source,a.out,a.scan,a.checked_side,a.box,root/'ct' if a.experimental_ct else None,root/'m7',
               a.download,json.loads(a.pins.read_text()) if a.pins else None)
    print(result['status'],result['changed'],'changed vertices. Inspect candidate on CT before use.')
