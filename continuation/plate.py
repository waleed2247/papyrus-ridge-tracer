"""Render one post hoc PHerc0139 extension example on an unwarped XY slice."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from edge import approved, volume

PAPER, INK, MUTED = "#f7f6f1", "#152f42", "#416071"
START, REF, TRACK = "#ffffff", "#38f3cd", "#ffb433"
PITCH = 9.362


def label(draw, xy, value, size=20, bold=False, color=INK):
    face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    draw.text(xy, value, font=ImageFont.truetype(face,size), fill=color)


def compact(canvas, gray=4):
    colors = [ImageColor.getrgb(c) for c in (PAPER,INK,MUTED,START,REF,TRACK)]
    colors += [(x,x,x) for x in range(0,256,gray)]
    for a,b in [(PAPER,INK),(PAPER,MUTED),(INK,REF),(INK,TRACK),(INK,START)]:
        colors.extend(np.rint(np.linspace(ImageColor.getrgb(a),ImageColor.getrgb(b),14)[1:-1]).astype(int).tolist())
    palette = Image.new("P",(1,1))
    palette.putpalette([v for rgb in colors for v in rgb])
    return canvas.quantize(palette=palette,dither=Image.Dither.NONE)


def load_case(args, name):
    folder = args.cases / name
    band,k,s = approved(folder)
    with np.load(folder/"arrays.npz",allow_pickle=False) as z:
        p = z["P"]
    with np.load(args.pred/(name+".npz"),allow_pickle=False) as z:
        q,v = z["Q"],z["VQ"]
    np.testing.assert_array_equal(q[k],p[k])
    if not v[k].all() or np.any(v & ~(k|s)):
        raise ValueError("prediction mask mismatch")
    ct,lo,factor = volume(args.cache,band,args.pins)
    n = len(band)
    return (band,p[s].reshape(n,n,3).astype(float),q[s].reshape(n,n,3).astype(float),
            v[s].reshape(n,n),ct,lo,factor)


def cut(grid, z):
    """Exact XY intersections, same grid diagonal as the benchmark."""
    a,b,c,d = grid[:-1,:-1],grid[1:,:-1],grid[1:,1:],grid[:-1,1:]
    tri = np.stack([np.stack(t,-2) for t in [(a,b,c),(a,c,d)]]).reshape(-1,3,3)
    other = np.roll(tri,1,axis=1)
    i,j = np.where((tri[:,:,2] < z) != (other[:,:,2] < z))
    if not len(i) or not np.all(np.unique(i,return_counts=True)[1]==2):
        raise ValueError("invalid section")
    left,right = tri[i,j],other[i,j]
    t = (z-left[:,2])/(right[:,2]-left[:,2])
    return (left[:,:2]+t[:,None]*(right[:,:2]-left[:,:2])).reshape(-1,2,2)


def window(a):
    low, high = np.percentile(a,[1,99])
    if not high>low:
        raise ValueError("empty intensity window")
    return np.rint(np.clip((a-low)/(high-low),0,1)*220+14).astype("u1")


def plate(args):
    with args.scores.open() as f:
        rows = [r for r in csv.DictReader(f) if r["kind"]=="extend" and int(r["size"])==40]
    expected = {p.stem for p in args.pred.glob("*_extend_*_s40__*.npz")}
    if len(rows)!=9 or {x["case"] for x in rows}!=expected:
        raise ValueError("expected all nine 40-cell cases")
    row = min(rows,key=lambda r:(float(r["local_score"]),r["case"]))
    band,p,q,valid,ct,lo,factor = load_case(args,row["case"])
    if not valid.all() or factor!=2:
        raise ValueError("expected complete level-one extension")
    idx = int(np.linalg.norm(p[:,-1]-q[:,-1],axis=1).argmax())
    off = (factor-1)/2
    plane = int(np.rint((band[idx,-1,2]-off)/factor))
    z = plane*factor+off
    seed = cut(band[:,-9:],z)
    ref,fit = [cut(np.concatenate((band[:,-1:],x),axis=1),z) for x in (p,q)]
    traces = [seed,ref,fit]
    pts = (np.concatenate(traces).reshape(-1,2)-off)/factor
    n,scale = 116,5
    x,y = np.rint((pts.min(0)+pts.max(0)-(n-1))/2).astype(int)
    iz,iy,ix = np.array([plane,y,x])-lo
    a = ct[iz,iy:iy+n,ix:ix+n]
    if a.shape!=(n,n) or min(iz,iy,ix)<0 or (pts-[x,y]).min()<2 or (pts-[x,y]).max()>=n-2:
        raise ValueError("section exceeds frame")
    w = n*scale
    raw = Image.fromarray(window(a)).convert("RGB").resize((w,w),Image.Resampling.BILINEAR)
    ss = 3
    overlay = Image.new("RGBA",(w*ss,w*ss))
    draw = ImageDraw.Draw(overlay)
    def project(xy):
        return ((((xy-off)/factor-[x,y])+.5)*scale-.5)*ss
    for segs,color,width in [(ref,REF,6),(fit,TRACK,3),(seed,START,4)]:
        for hue,weight in [(INK,width+1.6),(color,width)]:
            pen = round(weight*ss)
            for a,b in project(segs):
                draw.line([tuple(a),tuple(b)],fill=hue,width=pen)
                for u,v in (a,b):
                    r = (pen-1)/2
                    draw.ellipse((u-r,v-r,u+r,v+r),fill=hue)
    edge = band[:,-1]
    j = np.flatnonzero(np.diff(edge[:,2]<z))
    if len(j)!=1:
        raise ValueError("expected a single start")
    a,b = edge[j[0]:j[0]+2]
    u,v = project((a+(b-a)*(z-a[2])/(b[2]-a[2]))[:2])
    r=7*ss
    draw.ellipse((u-r,v-r,u+r,v+r),fill=START,outline=INK,width=ss*2)
    overlay = overlay.resize(raw.size,Image.Resampling.LANCZOS)
    marked = Image.alpha_composite(raw.convert("RGBA"),overlay).convert("RGB")
    page = Image.new("RGB",(1232,874),PAPER)
    d = ImageDraw.Draw(page)
    label(d,(24,12),"A 1.9 mm extension drifts away from the reference",35,True)
    label(d,(25,67),f"PHerc. 139    /    {row['winding'][-4:]}    /    XY at Z = {z:,.1f}    /    X right, Y down    /    {PITCH*factor:.3f} µm per CT pixel",21)
    label(d,(24,114),"CT section",23,True)
    for start,hue,legend in [(628,START,"Approved"),(809,REF,"Reference"),(1006,TRACK,"Prediction")]:
        d.line((start,131,start+38,131),fill=INK,width=9)
        d.line((start,131,start+38,131),fill=hue,width=5)
        label(d,(start+50,116),legend,20,True)
    page.paste(raw,(24,157))
    page.paste(marked,(628,157))
    d.line((24,762,24+round(500*scale/(factor*PITCH)),762),width=5,fill=INK)
    label(d,(173,749),"0.5 mm",19,True)
    label(d,(320,748),"White dot = end of approved strip. Slice selected for large drift at the far edge.",20)
    label(d,(24,787),f"Lowest of nine short extensions    /    {row['local_score']} points    /    {row['local_wrong_pct']}% wrong or uncovered across the patch",19,True)
    label(d,(24,831),"CT by G. Angelotti et al.   ·   Mesh via Vesuvius Challenge   ·   Benchmark by M. Nestorović   ·   CC BY-NC 4.0",18,False,MUTED)
    print(row['case'],'row',idx,'level 1 ZYX',plane,y,x,'full-resolution Z',z)
    with args.out.open('xb') as f:
        compact(page).save(f,format="PNG",optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('cases','cache','pred','scores','out'):
        parser.add_argument(k,type=Path)
    parser.add_argument('--pins',type=Path)
    a=parser.parse_args()
    if a.pins:
        a.pins=json.loads(a.pins.read_text())
    plate(a)
