"""Grow a small inspectable surface from a confirmed starting band. See EXTEND.md."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import uuid

import numpy as np
from PIL import Image

from choose import pilot
from ablation import pairs
from patch_study import (mesh, traces, guidance, march,
                         SIDE, BAND, MODES)
from fetch_ct import load_ct, fetch_ct, CUBES
from fetch_sheets import collect
from local import read_scan

DEMO = "s5_07994_01994_05494_512"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tifxyz(dest, xyz):
    """One dense absolute coordinate triplet per grid point, with a readback check."""
    dest.mkdir()
    key = hashlib.sha256(xyz.tobytes()).hexdigest()
    meta = dict(format="tifxyz", type="seg", scale=[1.,1.],
                uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:ridge:surface:"+key)),
                bbox=[xyz.min((0,1)).tolist(), xyz.max((0,1)).tolist()])
    (dest/"meta.json").write_text(json.dumps(meta, indent=2, allow_nan=False)+"\n")
    for k, plane in zip("xyz", np.moveaxis(xyz, -1, 0)):
        f = dest/(k+".tif")
        Image.fromarray(np.ascontiguousarray(plane)).save(f)
        with Image.open(f) as opened:
            if not np.array_equal(np.asarray(opened), plane):
                raise ValueError("coordinate round trip changed")


def grow(ct, origin, z0, x0, axis, band, options, stage, info):
    if (ct.shape != (512,)*3 or ct.dtype != np.uint8 or not np.isfinite(band).all()
            or band.shape != (BAND, SIDE) or band.min() < 5 or band.max() > 506 or
            any(np.abs(np.diff(band,axis=k)).max()>2 for k in (0,1))
            or min(z0,x0)<0 or max(z0,x0)+SIDE>512 or len(origin)!=3
            or min(origin)<0 or max(origin)>1_000_000 or axis not in ("x","z")):
        raise ValueError("invalid 512 cube, origin, tile or 24 x 224 seed band")
    band = np.asarray(band, dtype=np.float32)
    tile = ct[z0:z0+SIDE,:,x0:x0+SIDE]
    y_start = int(origin[1])
    proposed = list(traces(options,z0,x0,axis))
    goals, weight, used = guidance(band, proposed)
    np.save(stage/"band.npy",band,allow_pickle=False)
    rr, cc = np.indices((SIDE,SIDE))
    maps = {}
    errors = pilot(tile,axis,[band])[0]
    # Selection uses no reference beyond the 24 rows supplied by the user.
    preferred = min(errors,key=errors.get)
    info.update(seed_end_mae=errors, preferred=preferred+"_ct_only")
    def variants():
        for broad in (False,True):
            for direction, slope, field in pairs(tile,broad):
                if direction==axis:
                    yield ("wide" if broad else "narrow")+"_"+slope, field

    for method, direction in variants():
        surfaces = march(direction,band,goals,weight)
        if axis == "x":
            surfaces = surfaces.transpose(0,2,1)
        modes = MODES[:3] if used and method in ("narrow_regression","wide_principal") else MODES[:1]
        for label, h in zip(modes, surfaces):
            base = method+"_"+label
            if not np.isfinite(h).all() or h.min()<0 or h.max()>511:
                raise ValueError("outside CT")
            i = np.minimum(h.astype(int),510)
            w = h-i
            flat = np.rint((1-w)*tile[rr,i,cc]+w*tile[rr,i+1,cc]).astype("u1")
            Image.fromarray(flat).save(stage/(base+".png"))
            xyz = np.stack([cc+x0+origin[2],h+y_start,rr+z0+origin[0]],axis=-1).astype("f4")
            tifxyz(stage/(base+".tifxyz"),xyz)
            np.save(stage/(base+".npy"),h,allow_pickle=False)
            maps[base] = dict(plane_sha256=digest(stage/(base+".npy")),
                              edge_sites=int(((h<=0)|(h>=511)).sum()))
        del surfaces, direction
    info.update(status="UNREVIEWED", origin_zyx=list(map(int,origin)), tile_zx=[z0,x0],
                advance=axis, voxel_size_um=7.91, seed_sha256=digest(stage/"band.npy"),
                sites_with_cues=int(np.count_nonzero(weight)), seeds_used=used, maps=maps)
    (stage/"run.json").write_text(json.dumps(info, indent=2, allow_nan=False)+"\n")


def demo(cache, stage, offline):
    ref = CUBES[DEMO]
    fetch_ct(cache, DEMO, verify_only=offline)
    ct = load_ct(cache, DEMO)
    _, arrays = next(collect(cache/"segments", [DEMO], offline=offline))
    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        f = Path(tmp)/"ref.npz"
        np.savez(f, **arrays)
        values, ids, origin, stamp = mesh(f)
    if not np.array_equal(origin, ref["origin_zyx"]):
        raise ValueError("origin mismatch")
    band = values[np.flatnonzero(ids==52)[0],256:256+BAND,256:256+SIDE].copy()
    grow(ct,origin,256,256,"z",band,{},stage,
         dict(cube=DEMO,winding=52,ct_sha256=ref["sha256"],mesh_sha256=stamp))


def run_local(a, stage):
    info = dict(ct_sha256=digest(a.ct),source_band_sha256=digest(a.band))
    band = np.load(a.band, allow_pickle=False)
    if band.dtype.kind != "f" or not a.confirm_aligned or a.voxel_um != 7.91:
        raise ValueError("confirm an aligned 7.91 µm band with local Y values")
    options = {}
    if a.centers is None:
        ct = np.load(a.ct,mmap_mode="r",allow_pickle=False)
        if ct.dtype not in (np.uint8,np.uint16) or ct.shape!=(512,)*3 or not ct.flags.c_contiguous:
            raise ValueError("expected a C-order 512³ uint8 or uint16 crop")
        if ct.dtype==np.uint16:
            ct = (ct//257).astype("u1")
    else:
        doc = json.loads(a.centers.read_text())
        ct = read_scan(doc,a.ct)
        if doc["origin_zyx"]!=a.origin or ct.shape!=(512,)*3:
            raise ValueError("CT and path frame mismatch")
        info.update(centers_sha256=digest(a.centers),cube=doc["cube"])
        for row in doc["paths"]:
            seed = row["seed"]
            p = np.asarray(row["proposed_zyx"],float)
            if (type(seed) is not int or seed < 1 or seed in options or not np.isfinite(p).all()
                    or p.ndim!=2 or p.shape[1]!=3 or len(p)<3 or (p<0).any() or (p>511).any()
                    or not np.array_equal(np.rint(p),row["original_zyx"])):
                raise ValueError("invalid proposed path")
            options[seed] = {"combined": p}
    grow(ct,a.origin,*a.tile,a.axis,band,options,stage,info)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="task",required=True)
    public = cmds.add_parser("demo")
    public.add_argument("out",type=Path)
    public.add_argument("--cache",type=Path,required=True)
    public.add_argument("--offline",action="store_true")
    local = cmds.add_parser("local")
    for key in ("ct","band","out"):
        local.add_argument(key,type=Path)
    local.add_argument("--origin",nargs=3,type=int,required=True)
    local.add_argument("--tile",nargs=2,type=int,required=True)
    local.add_argument("--axis",choices=("z","x"),required=True)
    local.add_argument("--centers",type=Path)
    local.add_argument("--confirm-aligned",action="store_true",required=True)
    local.add_argument("--voxel-um",type=float,required=True)
    a=parser.parse_args()
    if a.out.exists() or a.out.is_symlink():
        raise FileExistsError(a.out)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as d:
        stage=Path(d)/"result"
        stage.mkdir()
        if a.task=="demo":
            demo(a.cache,stage,a.offline)
        else:
            run_local(a,stage)
        if a.out.exists() or a.out.is_symlink():
            raise FileExistsError(a.out)
        stage.rename(a.out)
    print("UNREVIEWED",a.out/"run.json")


if __name__=="__main__":
    main()
