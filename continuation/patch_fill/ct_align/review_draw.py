"""Build a masked five-plane session from locked predictions, never scores.

Usage: python review_draw.py RUN CACHE SEEDFILE OUTPUT_DIRECTORY
Use a separate secret 32-byte SEEDFILE, without the seed in the HTML.
Use --replicate for a separate pilot on the same 96 predictions with a new seed.
Only share the HTML with the reviewer. Keep the key outside the packet.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from refine import ct, HERE, INSIDE
from panels import intersections
from predict_new import inputs,receipt
from draw_new import SCROLLS


def encode(img):
    fp=io.BytesIO()
    Image.fromarray(img).save(fp,format='PNG')
    b=fp.getvalue()
    return sha256(b).hexdigest()[:20],'data:image/png;base64,'+base64.b64encode(b).decode()


def scene(i,sc,base,aligned):
    inner=base[1:-1,1:-1].astype(float)
    border=np.concatenate([inner[0],inner[1:-1,-1],inner[-1,::-1],inner[-2:0:-1,0]])
    center=border.mean(0)
    pitch=ct.PITCH_UM[sc]
    zs=round(center[2])+np.arange(-2,3)*round(80/pitch)
    def xy(v):
        return (np.asarray(v)-center[:2])*pitch/8+150
    markers=[]
    for z in zs:
        cuts=[]
        for a,b in zip(border,np.roll(border,-1,axis=0)):
            if a[2]<=z<b[2] or b[2]<=z<a[2]:
                cuts.append(a[:2]+(b[:2]-a[:2])*(z-a[2])/(b[2]-a[2]))
        if len(cuts)!=2:return None
        ends=xy(cuts)
        if ends.min()<10 or ends.max()>290 or np.linalg.norm(ends[0]-ends[1])<70:return None
        markers.append(ends)
    context=base.copy().astype(float)
    context[INSIDE]=np.nan
    rim=[xy(intersections(context,z)).round(3).tolist() for z in zs]
    paths=[]
    hashes=[]
    for q in [base,aligned]:
        hashes.append(sha256(q[2:9,2:9].astype('<f4').tobytes()).hexdigest())
        lines=[]
        for z,ends in zip(zs,markers):
            seg=xy(intersections(q[1:-1,1:-1].astype(float),z))
            if len(seg)==0 or not np.isfinite(seg).all():return None
            if any(np.linalg.norm(seg-p,axis=-1).min()>1e-4 for p in ends):return None
            lines.append(seg.round(3).tolist())
        paths.append(lines)
    return dict(case=i,sc=sc,xy=center[:2].tolist(),zs=zs.astype(int).tolist(),
                rim=rim,ends=np.array(markers).round(3).tolist(),paths=paths,hashes=hashes)


def select(run,seed,*,replicate=False):
    if len(seed)!=32:raise ValueError('use exactly 32 bytes')
    original=sha256(seed).hexdigest()=='32b2cee83107c42bfdc110f9998949579af2ebad6dcd358610fe60f84acc6e66'
    if original==replicate:raise ValueError('wrong seed for this study mode')
    if json.loads((HERE/'receipt.json').read_text())!=receipt(run):
        raise ValueError('published receipt mismatch')
    if json.loads((run/'receipt.json').read_text())!=receipt(run):
        raise ValueError('predictions changed')
    a,rows=inputs(run)
    arrays=[np.load(run/(k+'.npy'),allow_pickle=False) for k in ('base','aligned')]
    reports=json.loads((run/'diagnostics.json').read_text())
    def rank(text):
        return sha256(seed+text.encode()).digest()
    picks=[]
    for sc in SCROLLS:
        order=sorted((i for i,r in enumerate(rows) if r['scroll']==sc),
                     key=lambda i:rank('order/'+str(i)))
        groups={True:[],False:[]}
        for i in order:
            if any(not np.array_equal(x[i,~INSIDE],a[i,~INSIDE]) for x in arrays):
                raise ValueError('rim changed')
            tile=scene(i,sc,arrays[0][i],arrays[1][i])
            if tile is not None:
                groups[bool(reports[i]['flags'])].append(tile)
        n_hold=min(len(groups[True]),max(2,6-len(groups[False])))
        chosen=groups[False][:6-n_hold]+groups[True][:n_hold]
        if len(chosen)!=6:raise ValueError('not enough eligible cases')
        for k,info in enumerate(sorted(chosen,key=lambda q:rank('swap/'+str(q['case'])))):
            picks.append(dict(info,swap=bool(k%2)))
    picks.sort(key=lambda q:rank('position/'+str(q['case'])))
    repeats=[next(q for q in picks if q['sc']==sc) for sc in SCROLLS]
    for q in repeats:
        picks.append(dict(q,swap=not q['swap']))
    return picks


def render(row,cache):
    sc=row['sc']
    xx,yy=row['xy']
    d=(np.arange(301)-150)*8/ct.PITCH_UM[sc]
    z,y,x=np.meshgrid(row['zs'],yy+d,xx+d,indexing='ij')
    if sc=='1667':
        # Context extends past the prediction profiles. Check absent Zarr
        # blocks by the same metadata + object + directory rule as inference.
        from sparse_cache import ensure
        from itertools import product
        ct._meta(sc,ct._folder(sc,cache))
        def keys(points):
            low=np.floor((np.asarray(points)+.5)/4-.5).astype(int)
            return sorted(set(low//128)|set((low+1)//128))
        needed=product(keys(row['zs']),keys(yy+d),keys(xx+d))
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda k:ensure(cache,k,review_context=True),needed))
    v=ct.sample(sc,np.stack([x,y,z],-1),cache)
    low,high=np.percentile(v,[.5,99.8])
    if not high>low:raise ValueError('empty CT plane stack')
    u8=np.rint(np.clip((v-low)*255/(high-low),0,255)).astype('u1')
    return [encode(img) for img in u8]


def build(run,cache,seedfile,out,*,replicate=False):
    seed=seedfile.read_bytes()
    rows=select(run,seed,replicate=replicate)
    with ThreadPoolExecutor(max_workers=2) as pool:
        scans={r['case']:imgs for r,imgs in zip(rows[:12],pool.map(lambda q:render(q,cache),rows[:12]))}
    bank={}
    items=[]
    key=[]
    for j,r in enumerate(rows):
        imgs=scans[r['case']]
        bank.update(imgs)
        step=-1 if r['swap'] else 1
        record=dict(item=j+1,scan=ct.SCAN[r['sc']],case=r['case'],center_xy=r['xy'],
                    z=r['zs'],pixel_um=8,grid_center=150,
                    sha256_7x7x3_le_float32=r['hashes'][::step])
        items.append(dict(src=[p[0] for p in imgs],rim=r['rim'],ends=r['ends'],
                          lines=r['paths'][::step],record=record))
        key.append(dict(item=j+1,case=r['case'],a='aligned' if r['swap'] else 'base'))
    def pack(x):return json.dumps(x,separators=(',',':'),allow_nan=False)
    locked=sha256(pack(items).encode()).hexdigest()
    data=pack(dict(set=locked,items=items,bank=bank))
    template=(HERE/'review.template.html').read_text()
    if template.count('__DATA__')!=1:raise ValueError('wrong template')
    out.mkdir(exist_ok=False,parents=True)
    (out/'key.json').write_text(pack(key))
    (out/'Boundary-Review.html').write_text(template.replace('__DATA__',data))
    print('packet',locked,'items',len(items),'distinct planes',len(bank))


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('run','cache','seedfile','out'):cli.add_argument(arg,type=Path)
    cli.add_argument('--replicate',action='store_true')
    build(**vars(cli.parse_args()))
