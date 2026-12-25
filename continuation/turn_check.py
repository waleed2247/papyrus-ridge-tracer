"""Compare extension targets and proposals with the pinned PHerc0139 turn meshes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import tifffile

ROOT = Path(__file__).resolve().parent
PITCH = 9.362
REACH = 28
TURN = range(49,62)
DTYPE = np.dtype([("d","f8"),("turn","i2"),("clear","?"),("p","f8",3)])


def verify(folder):
    pins = json.loads((ROOT/"turn_pins.json").read_text())
    for name,digest in pins["files"].items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(f"turn digest mismatch {name}")


def read_turn(folder,i):
    name = f"PHerc0139_t{i:03d}"
    q = np.stack([tifffile.imread(folder/"turns"/name/(k+".tif")) for k in "xyz"],-1)
    with Image.open(folder/"doubtful"/(name+".png")) as f:
        mask = np.asarray(f)
    if q.shape != (*mask.shape,3) or not np.isfinite(q).all() or not np.isin(mask,[0,90,255]).all():
        raise ValueError(f"invalid turn {name}")
    return q, mask


def cloud(q,mask,active):
    # Any cell no wider than 36 voxels on each axis and within 28 of a
    # query has its first corner within one occupied 64-voxel bin.
    valid = (q>0).all(-1)
    rows,cols = np.nonzero(valid[:-1,:-1]&valid[:-1,1:]&valid[1:,:-1]&valid[1:,1:])
    a = q[rows,cols]
    include = active[tuple((a.astype(float)/64).astype(int).T)]
    for i,j in ((0,1),(1,0),(1,1)):
        include |= (abs(q[rows+i,cols+j]-a)>36).any(1)
    r,c = rows[include],cols[include]
    # Quarter-cell bilinear grid including shared edges. A mask is clear
    # only if every vertex with nonzero interpolation weight is clear.
    vertices = [q[r+i,c+j].astype(float) for i in (0,1) for j in (0,1)]
    clear = [mask[r+i,c+j]==90 for i in (0,1) for j in (0,1)]
    points = np.empty((25,len(r),3))
    safe = np.empty((25,len(r)),bool)
    for u in range(5):
        for v in range(5):
            w = [(4-u)*(4-v),(4-u)*v,u*(4-v),u*v]
            points[5*u+v] = sum(x*k for k,x in zip(w,vertices) if k)/16
            safe[5*u+v] = np.logical_and.reduce([ok for k,ok in zip(w,clear) if k])
    return points.reshape(-1,3),safe.ravel()


def match(points,folder):
    if not np.isfinite(points).all() or points.min()<0 or points.max()>=32768:
        raise ValueError("invalid XYZ")
    bins = (points.astype(float)/64).astype(np.int16).T
    active = np.zeros((512,)*3,bool)
    for i in (-1,0,1):
        for j in (-1,0,1):
            for k in (-1,0,1):
                active[tuple(np.clip(bins+np.array([i,j,k],dtype=np.int16)[:,None],0,511))] = True
    out = np.zeros((len(points),2),DTYPE)
    out["d"] = np.inf
    for t in TURN:
        xyz,conf = cloud(*read_turn(folder,t),active)
        if not len(xyz):
            continue
        tree = cKDTree(xyz,balanced_tree=False,compact_nodes=False)
        d,ix = tree.query(points,distance_upper_bound=REACH)
        ix_ok = np.flatnonzero(d<out["d"][:,1])
        runner = d[ix_ok]>=out["d"][ix_ok,0]
        improves = ix_ok[~runner]
        out[improves,1] = out[improves,0]
        at = (ix_ok,runner.astype(int))
        out["d"][at] = d[ix_ok]
        out["turn"][at] = t
        out["p"][at] = xyz[ix[ix_ok]]
        out["clear"][at] = conf[ix[ix_ok]]
        print("turn",t,"samples",len(xyz),"updated",len(ix_ok),flush=True)
        del tree,xyz,conf
    return out


def winding(nearest,centre):
    z,y,x = centre
    px,py,pz = nearest["p"].T
    theta = np.arctan2(py-np.interp(pz,z,y),px-np.interp(pz,z,x))
    return nearest["turn"]+1-(theta/(2*np.pi)-.25)%1


def status(a):
    best,second = a[:,0],a[:,1]
    ambiguous = (second["d"]<2*best["d"]) | (second["d"]==best["d"])
    return np.select((best["d"]*PITCH>45, np.isin(best["turn"],[49,61]),
                      ~best["clear"], ambiguous), (1,2,3,4), default=0)


def cases(folder,pred=None):
    pins = json.loads((ROOT/"benchmark_pins.json").read_text())["cases"]
    paths = sorted(folder.glob("*_extend_*/arrays.npz"))
    if len(paths)!=28 or {p.parent.name for p in paths}!={k for k in pins if "_extend_" in k}:
        raise ValueError("expected all 28 extensions")
    ids,pts,proposals,validity = [],[],[],[]
    for i,path in enumerate(paths):
        name = path.parent.name
        with np.load(path,allow_pickle=False) as src:
            p,v,k,s = (src[a] for a in ("P","V","K","S"))
        h = hashlib.sha256()
        for a in (p,v,k,s):
            h.update(np.ascontiguousarray(a))
        if h.hexdigest()!=pins[name] or (s&(~v|k)).any():
            raise ValueError(f"invalid case {name}")
        if pred is not None:
            with np.load(pred/(name+".npz"),allow_pickle=False) as src:
                q,vq = src["Q"],src["VQ"]
            if q.shape!=p.shape or vq.shape!=s.shape or vq.dtype!=bool:
                raise ValueError(f"invalid prediction {name}")
            proposals.append(q[s])
            validity.append(vq[s])
        pts.append(p[s])
        ids.append(np.full(s.sum(),i,np.int16))
    return ([p.parent.name for p in paths],np.concatenate(ids),np.concatenate(pts),
            np.concatenate(proposals) if proposals else None,
            np.concatenate(validity) if validity else None)


def directed_spacing(a,folder,centre):
    """Distance from P's projected point to the nearest other mesh."""
    held = status(a)==0
    point,idx = np.unique(a["p"][held,0],axis=0,return_inverse=True)
    near = match(point,folder)
    # If the projected point falls on two meshes, do not measure a gap.
    if np.max(near["d"][:,0])>1e-6:
        raise ValueError("projected sample absent from repeat query")
    first,next_ = near[:,0],near[:,1]
    dw = abs(winding(first,centre)-winding(next_,centre))
    good = (next_["clear"] & (dw>=.5) & ~np.isin(next_["turn"],[49,61])
            & (next_["d"]>0))
    gap = np.full(len(a),np.nan)
    gap[held] = np.where(good,next_["d"],np.nan)[idx.ravel()]
    return gap


def rows(names,ids,p,q,valid,a,b,gap,centre):
    pa = status(a)
    pb = np.where(valid,status(b),5)
    confident = pa==0
    both = confident & (pb==0)
    dw = abs(winding(a[:,0],centre)-winding(b[:,0],centre))
    close = (gap>=12)&(gap<=15)
    for i,name in enumerate(names):
        for tag,mask in (("all",ids==i),("12_15",(ids==i)&close)):
            held = mask&confident
            keep = mask&both
            same = keep&(dw<.5)
            different = keep&~same
            def counts(prefix,subset,flags):
                labels = ("clear","far","edge","doubt","ambiguous","missing")
                return {prefix+"_"+k:int(n) for k,n in zip(labels,np.bincount(flags[subset],minlength=6))}
            def microns(distance):
                return round(float(distance.sum(dtype=float))*PITCH,6)
            yield dict(case=name,subset=tag,total=int(mask.sum()),
                       **counts("target",mask,pa),**counts("proposal",mask,pb),
                       **counts("given_target",held,pb),
                       spacing_assessed=int((mask&np.isfinite(gap)).sum()),
                       same=int(same.sum()),different=int(different.sum()),
                       raw_turn_change=int((keep&(a["turn"][:,0]!=b["turn"][:,0])).sum()),
                       seam_same=int((same&(a["turn"][:,0]!=b["turn"][:,0])).sum()),
                       delta_ge_1_5=int((different&(dw>=1.5)).sum()),
                       target_um_sum=microns(a["d"][keep,0]),
                       proposal_um_sum=microns(b["d"][keep,0]),
                       displacement_um_sum=microns(np.linalg.norm(p[keep].astype(float)-q[keep],axis=1)))


def compare(cases_dir,turns,pred,out):
    verify(turns)
    names,ids,p,q,valid = cases(cases_dir,pred)
    centre = np.loadtxt(turns/"centre.csv",delimiter=",",skiprows=1).T
    a = match(p,turns)
    gap = directed_spacing(a,turns,centre)
    b = np.zeros_like(a)
    if valid.any():
        b[valid] = match(q[valid],turns)
    data = list(rows(names,ids,p,q,valid,a,b,gap,centre))
    with out.open("x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("cases_dir","turns","pred","out"):
        parser.add_argument(arg,type=Path)
    compare(**vars(parser.parse_args()))
