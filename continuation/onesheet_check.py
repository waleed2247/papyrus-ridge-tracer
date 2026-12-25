"""Screen 28 full predicted PHerc0139 traces with the pinned OneSheet cutter."""
import argparse
from contextlib import chdir
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile

import numpy as np
import tifffile

ZIP_SHA = "7248bc3f66b118582e000ba22760084a9781eb51f692218da9b7ec3cb27effcc"
VOLUME = "20250728140407"


def load_kit(archive,stage):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ZIP_SHA:
        raise ValueError("expected the OneSheet v0.19.0 clean kit")
    with zipfile.ZipFile(archive) as z:
        z.extractall(stage)
    folder = stage/"onesheet-clean"
    sys.path.insert(0,str(folder))
    import clean_mesh
    if Path(clean_mesh.__file__).resolve().parent!=folder:
        raise ValueError("unexpected OneSheet module")
    return clean_mesh


def tif_grid(pred,dest):
    # Keep both supplied and predicted positions, sampled at 4x model pitch.
    with np.load(pred,allow_pickle=False) as z:
        q,v = z["Q"],z["VQ"]
    if q.shape!=(*v.shape,3) or v.dtype!=bool or not np.isfinite(q[v]).all() or (q[v]<=0).any():
        raise ValueError(f"invalid proposal {pred}")
    xyz = np.where(v[::4,::4,None],q[::4,::4],-1).astype("f4")
    dest.mkdir()
    scale = 9.362/(4*47.46)
    meta = dict(format="tifxyz",volume=VOLUME,scale=[scale,scale])
    (dest/"meta.json").write_text(json.dumps(meta))
    for axis,plane in zip("xyz",xyz.transpose(2,0,1)):
        tifffile.imwrite(dest/(axis+".tif"),plane)


def evaluate(kit,stage,names,pred):
    grids,own = {},{}
    for name in names:
        path = stage/name
        tif_grid(pred/(name+".npz"),path)
        k,xyz = kit.mesh(str(path),"PHerc0139",own)
        if k!=name or k not in own:
            raise ValueError("unexpected registration")
        grids[k] = xyz
    for name,xyz,normals,sheets in kit.lasagna(grids,"PHerc0139"):
        count = int(np.isfinite(xyz).all(-1).sum())
        trusted = int((kit.trusted(xyz,normals)&np.isfinite(sheets)).sum())
        area = int(kit.quad_mask(kit.footprint(xyz)).sum())
        digest = hashlib.sha256()
        for a in (xyz,normals,sheets):
            digest.update(np.ascontiguousarray(np.nan_to_num(a,nan=-1e6)).tobytes())
        record = dict(case=name,vertices=count,trusted=trusted,quads=area,
                      fields_sha256=digest.hexdigest(),pieces="",kept="",kept_pct="",decision="refused")
        if 2*trusted>=count and area:
            labels = kit.clean(xyz,normals,sheets)
            kept = int(kit.quad_mask(labels).sum())
            original,meta = own[name]
            pieces = kit.write_pieces(stage/"pieces"/name,name,original,labels,**meta) if labels.any() else 0
            if kept>area or (kept==0)!=(pieces==0):
                raise ValueError("invalid piece count")
            record.update(pieces=pieces,kept=kept,kept_pct=round(100*kept/area,6),
                          decision="flag" if 5*kept<4*area else "pass")
        yield record


def main(kit_zip,pred,work,out,pairs):
    with pairs.open() as f:
        ref = {r["case"]:r for r in csv.DictReader(f)}
    if len(ref)!=28 or any("_extend_" not in k or Path(k).name!=k for k in ref):
        raise ValueError("expected 28 extensions")
    work.mkdir(parents=True,exist_ok=True)
    work,pred,kit_zip = (p.resolve() for p in (work,pred,kit_zip))
    with tempfile.TemporaryDirectory(dir=work) as tmp, chdir(work):
        stage = Path(tmp)
        kit = load_kit(kit_zip,stage)
        data = list(evaluate(kit,stage,sorted(ref),pred))
    if [r["case"] for r in data]!=sorted(ref):
        raise ValueError("missing extensions")
    for row in data:
        source = ref[row["case"]]
        row.update(size=source["size"],failed=source["local_failed"],
                   wrong_pct=source["local_wrong_pct"],score=source["local_score"])
    with out.open("x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("kit_zip","pred","work","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--pairs",type=Path,default=Path(__file__).with_name("pairs.csv"))
    main(**vars(p.parse_args()))
