"""Matched L2 CT and geometry on the fixed first ATLAS transfer case.

python atlas_figure.py WORK/a45/atlas_4500_000 PAIRS/atlas_4500_000 CT_DIR OUT.png [--offline]

Uses NumPy, SciPy, Pillow, tifffile, DejaVu Sans regular and bold. The CT
download is limited to exactly 24 pinned chunks (50,331,648 uncompressed
bytes) and the array header. The case is fixed before visual inspection.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
import tifffile

HERE = Path(__file__).resolve().parent
SCAN = ('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0332/'
        'volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/2/')
NAME = 'atlas_4500_000'
PITCH = 9.596
DIGEST = (
    'bb630e3054fcac8a7445edbb470b8297c0c70fedb5356349999827e8f92e02aa',
    'dad5fb25db758b44907f201bead1ada1ae29e200d9df8958431b1b8541036283',
    'b074752647f05d081510f1d69e4eb74592f7ca2f312cd10bb5edb3faf1d26d3a',
)
# All positions are in the L2 lattice. Slice bounds have exclusive upper ends.
ORIGIN = np.array([1024, 1152, 5120])
FIELD = (1024, 1216, 1472, 1440)
DETAIL = (1232, 1232, 1456, 1344)


def ct_cube(cache, offline):
    pins = json.loads((HERE/'atlas-ct.json').read_bytes())
    tiles = list(product(range(40,42), range(9,12), range(8,12)))
    if set(pins) != {'.zarray'} | {'%d/%d/%d' % t for t in tiles}:
        raise ValueError('wrong CT inventory')

    def read(key):
        path = cache/key
        if not path.exists() and not offline:
            for i in range(4):
                try:
                    url = SCAN if i%2 == 0 else SCAN.replace('.s3.us-east-1.', '.s3.')
                    with urlopen(url+key, timeout=60) as r:
                        if r.status != 200:
                            raise OSError('incomplete CT response')
                        raw = r.read(128**3+1)
                    if sha256(raw).hexdigest() != pins[key]:
                        raise OSError('CT pin mismatch '+key)
                    path.parent.mkdir(exist_ok=True, parents=True)
                    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                        tmp.write(raw)
                    Path(tmp.name).replace(path)
                    break
                except OSError:
                    if i == 3:
                        raise
                    sleep(2**i)
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pins[key]:
            raise ValueError('wrong CT bytes '+key)
        return raw

    meta = json.loads(read('.zarray'))
    if (meta['shape'] != [8398,3941,3941] or meta['dtype'] != '|u1'
            or meta['chunks'] != [128]*3 or meta['compressor'] is not None
            or meta['filters'] or meta['order'] != 'C' or meta['dimension_separator'] != '/'):
        raise ValueError('unexpected L2 registration')
    out = np.empty((256,384,512), np.uint8)
    with ThreadPoolExecutor(4) as pool:
        for tile, raw in zip(tiles, pool.map(read, ['%d/%d/%d' % t for t in tiles]), strict=True):
            pos = 128*np.array(tile)-ORIGIN[::-1]
            out[tuple(slice(i,i+128) for i in pos)] = np.frombuffer(raw,np.uint8).reshape((128,)*3)
    return out


def registered(reference, case):
    if reference.name != NAME or case.name != NAME:
        raise ValueError('expected the fixed first ATLAS case')
    with np.load(reference/'arrays.npz',allow_pickle=False) as src:
        p = src['P'].astype(float)
        k = np.broadcast_to(np.arange(80)<40,(40,80))
        if not np.array_equal(src['K'],k) or not np.array_equal(src['S'],~k):
            raise ValueError('different checked strip')
    result = [p]
    for path in (case/'run/surface', case/'smooth/surface.tifxyz'):
        meta = json.loads((path/'meta.json').read_bytes())
        if (meta['format'] != 'tifxyz' or meta.get('level',2) != 2
                or str(meta.get('volume','20251211183505')) != '20251211183505'
                or not np.allclose(meta['scale'],[PITCH/47.46]*2,rtol=1e-6)):
            raise ValueError('registration changed')
        q = np.stack([tifffile.imread(path/(axis+'.tif')) for axis in 'xyz'],axis=-1)
        if q.shape != (144,144,3) or q.dtype != np.float32:
            raise ValueError('unexpected padded grid')
        result.append(q[52:92,12:92].astype(float))
    for q,pin in zip(result,DIGEST,strict=True):
        if (sha256(q.astype('<f4').tobytes()).hexdigest() != pin
                or not np.array_equal(p[:,:40],q[:,:40])):
            raise ValueError('mesh differs from scored coordinates')
    if np.linalg.norm(result[2]-result[1],axis=-1).max()>2:
        raise ValueError('correction exceeds two voxels')
    z = round(float(np.median(p[:,40,2])))
    if z != 5214:
        raise ValueError('unexpected median of first target column')
    return result,z


def texture(ct,q,w,h):
    # Triangulate each ABCD quad along AC, matching the benchmark geometry.
    u = np.linspace(0,39,h)[:,None]
    v = np.linspace(0,79,w)[None,:]
    i,j = np.minimum(u.astype(int),38),np.minimum(v.astype(int),78)
    a,b,c,d = q[i,j],q[i+1,j],q[i+1,j+1],q[i,j+1]
    u,v = (u-i)[...,None],(v-j)[...,None]
    xyz = a+u*(b-a)+v*(d-a)+np.minimum(u,v)*(a-b+c-d)
    zyx = (xyz-ORIGIN)[...,::-1]
    if ((zyx<0)|(zyx>=np.array(ct.shape)-1)).any():
        raise ValueError('missing CT interpolation support')
    return map_coordinates(ct,np.moveaxis(zyx,-1,0),output=float,order=1)


def segments(q,z):
    # True intersections of triangles with the selected integer CT plane.
    a,b,c,d = q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]
    faces = np.stack([np.stack([a,b,c],-2),np.stack([a,c,d],-2)]).reshape(-1,3,3)
    edge = np.roll(faces,1,axis=1)
    hit = (faces[...,2]>z)!=(edge[...,2]>z)
    s,t = faces[hit],edge[hit]
    p = s[:,:2]+(t[:,:2]-s[:,:2])*((z-s[:,2])/(t[:,2]-s[:,2]))[:,None]
    return p.reshape(-1,2,2)


def residuals(meshes,z):
    # Compare continuous XY contours on every integer x common to all three
    # growth regions, omitting the checked band. No smoothing or extrapolation.
    sets = [segments(q[:,40:],z) for q in meshes]
    lo = int(np.ceil(max(path[...,0].min() for path in sets)))
    hi = int(np.ceil(min(path[...,0].max() for path in sets)))
    x = np.arange(lo,hi)
    y = np.full((len(sets),len(x)), np.nan)
    for row,path in zip(y,sets,strict=True):
        for pair in path:
            a,b = sorted(pair,key=lambda t:t[0])
            use = (x>=a[0]) & (x<b[0])
            if np.isfinite(row[use]).any():
                raise ValueError('ambiguous intersection')
            if use.any():
                row[use] = a[1]+(b[1]-a[1])*(x[use]-a[0])/(b[0]-a[0])
    if not np.isfinite(y).all() or len(x)<2:
        raise ValueError('broken intersection')
    return x,y[1:]-y[0]


def gray(data):
    # All nine panels use exactly the same uint8 display window.
    return Image.fromarray(np.clip((data.astype(float)-15)*255/180,0,255).astype('u1')).convert('RGB')


def render(ct,meshes,z,font_dir=None):
    ink,muted,paper = '#112f36','#3f5962','#f9faf8'
    ref,base,smooth = '#60fff0','#ffbd44','#ff70a7'
    deep = ['#08726a','#965100','#ab2257']
    panel_w,panel_h,margin,gap = 560,280,36,20
    columns = [margin+i*(panel_w+gap) for i in range(3)]
    W,H = 2*margin+3*panel_w+2*gap,1590
    out = Image.new('RGB',(W,H),paper)
    draw = ImageDraw.Draw(out)

    def label(x,y,s,px=22,color=ink,bold=False,anchor='ls'):
        filename = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
        font = ImageFont.truetype(str(font_dir/filename) if font_dir else filename,px)
        draw.text((x,y),s,font=font,fill=color,anchor=anchor)

    label(margin,53,'PHerc. 332   /   GrowPatch before and after refinement',38,bold=True)
    label(W-margin,51,NAME,24,muted,True,'rs')
    label(margin,95,'ATLAS-30K reference    •    Nominal 1.90 mm growth from a 1.90 mm strip    •    Scan 20251211183505, level 2 at 9.596 µm',24,muted)
    label(margin,145,'CT sampled on each surface',27,bold=True)
    label(W-margin,145,'The dashed line marks the end of the supplied strip. Growth proceeds to the right.',21,muted,anchor='rs')
    for j,(x,q,title) in enumerate(zip(columns,meshes,['Reference','VC3D GrowPatch','GrowPatch + smooth'],strict=True)):
        label(x,186,title,26,deep[j],True)
        out.paste(gray(texture(ct,q,panel_w,panel_h)),(x,202))
        for y in range(202,478,18):
            draw.line((x+279,y,x+279,y+10),fill='#1d3237',width=5)
            draw.line((x+279,y,x+279,y+10),fill='#ffffff',width=2)

    def panel(box,j):
        x0,y0,x1,y1 = box
        plane = ct[z-ORIGIN[2], y0-ORIGIN[1]:y1-ORIGIN[1], x0-ORIGIN[0]:x1-ORIGIN[0]]
        if plane.shape != (y1-y0,x1-x0):
            raise ValueError('unexpected crop')
        # Resize in display coordinates only. CT voxel centers are integer XYZ.
        scale = 3
        a = panel_w*scale/(x1-x0)
        im = gray(plane).resize((panel_w*scale,panel_h*scale),Image.Resampling.BILINEAR)
        d = ImageDraw.Draw(im)
        def line(path,color,width):
            for seg in path:
                xy = (seg - [x0-.5,y0-.5])*a-.5
                d.line([tuple(pt) for pt in xy],fill=color,width=width)
        for n in ([0,j] if j else [0]):
            segs = segments(meshes[n],z)
            line(segs,'#102325',12 if n==0 else 8)
            line(segs,(ref,base,smooth)[n],9 if n==0 else 5)
        if box==FIELD:
            d.rectangle(tuple((np.array(DETAIL)-[x0,y0,x0,y0])*a),outline='#f9faf8',width=4)
        return im.resize((panel_w,panel_h),Image.Resampling.LANCZOS)

    label(margin,535,'Same XY plane   /   z = '+str(z),27,bold=True)
    label(W-margin,535,'The box marks the growth detail shown below. The three contours use actual triangle intersections.',21,muted,anchor='rs')
    label(margin,906,'Growth detail',27,bold=True)
    label(W-margin,906,'x = 1232–1455, y = 1232–1343   •   x increases to the right, y down',21,muted,anchor='rs')
    for col,x in enumerate(columns):
        for y,box,bar in [(556,FIELD,.5),(928,DETAIL,.25)]:
            out.paste(panel(box,col),(x,y))
            length=round(bar*1000/PITCH*panel_w/(box[2]-box[0]))
            draw.rectangle((x+9,y+panel_h-43,x+length+126,y+panel_h-8),fill=ink)
            draw.line((x+20,y+panel_h-25,x+20+length,y+panel_h-25),fill='white',width=4)
            label(x+31+length,y+panel_h-19,f'{bar:g} mm',18,'white')
    for x,c,name in zip(columns,(ref,base,smooth),['Reference in all views','GrowPatch in center view','Smoothed fit in right view'],strict=True):
        draw.rectangle((x,850,x+42,864),fill=ink)
        draw.line((x+4,857,x+38,857),fill=c,width=4)
        label(x+54,864,name,19,muted,True)

    xx,res=residuals(meshes,z)
    label(margin,1252,'Signed y offset from reference',26,bold=True)
    label(W-margin,1252,f'Growth only   •   All {len(xx)} shared x positions on this slice   •   Both axes in L2 voxels',21,muted,anchor='rs')
    xa,xb,ym = 102,1132,1351
    for v in (-4,0,4):
        y = ym-18*v
        draw.line((xa,y,xb,y),fill=('#6e8387' if v==0 else '#ced9d8'),width=2)
        label(xa-15,y+7,f'{v:+d}' if v else '0',18,muted,anchor='rs')
    for v in [xx[0],1300,1350,1400,xx[-1]]:
        if xx[0]<=v<=xx[-1]:
            xp = xa+(v-xx[0])*(xb-xa)/(xx[-1]-xx[0])
            label(xp,1450,str(v),18,muted,anchor='ms')
    label(37,1450,'x',19,muted,True)
    label(1196,1298,'Absolute y offset',20,ink,True)
    label(1606,1298,'Median',20,ink,True,'rs')
    label(W-margin,1298,'95th pct.',20,ink,True,'rs')
    for j,series in enumerate(res):
        points=list(zip(np.linspace(xa,xb,len(series)),ym-18*series))
        draw.line(points,fill=deep[j+1],width=4)
        y=1344+45*j
        med,p95=np.percentile(abs(series),[50,95])
        label(1196,y,('GrowPatch','Smoothed fit')[j],22,deep[j+1],True)
        label(1606,y,f'{med:.2f}',22,deep[j+1],True,'rs')
        label(W-margin,y,f'{p95:.2f}',22,deep[j+1],True,'rs')
    label(1196,1430,'Positive values mean increasing image y.',18,muted)
    draw.line((margin,1470,W-margin,1470),fill='#b2c4c5',width=2)
    label(margin,1500,'The first ATLAS case was selected in advance. Slice z is the rounded median of the first new reference column. CT display window 15–195.',19,muted)
    label(margin,1531,'A single slice and its y offsets cannot establish sheet identity. Full benchmark scoring uses 3D geometry across the entire growth region.',19,muted)
    label(margin,1564,'G. Angelotti et al. / Vesuvius Challenge   •   scrollprize.org/data   •   CT resampled and annotated   •   CC BY-NC 4.0   •   ATLAS-30K by Qualzz20, MIT',18,muted)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('reference','case','cache','output'):
        p.add_argument(key,type=Path)
    p.add_argument('--offline',action='store_true')
    p.add_argument('--font-dir',type=Path)
    p.add_argument('--preview',type=Path)
    a=p.parse_args()
    grids,z=registered(a.reference,a.case)
    ct=ct_cube(a.cache,a.offline)
    out=render(ct,grids,z,a.font_dir)
    with a.output.open('xb') as f:
        out.save(f,format='PNG')
    if a.preview:
        out.thumbnail((896,795),Image.Resampling.LANCZOS)
        with a.preview.open('xb') as f:
            out.save(f,format='PNG')


if __name__=='__main__':
    main()
