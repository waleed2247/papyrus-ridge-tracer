"""Independently re-sample the two exported demo maps against the cached public data."""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from extend import DEMO, collect, load_ct, mesh, BAND, SIDE


def check(cache, out):
    ct = load_ct(cache,DEMO)
    _, arrays = next(collect(cache/"segments",[DEMO],offline=True))
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/"mesh.npz"
        np.savez(p,**arrays)
        values, ids, origin, _ = mesh(p)
    crop = values[:,256:256+SIDE,256:256+SIDE]
    ref = crop[ids==52][0]
    others = crop[ids!=52]
    gap = np.min(abs(others-ref),axis=0)
    valid = (gap>=10)&(gap<=36)
    valid[:BAND] = False
    z,x = np.indices(ref.shape)
    summary = json.loads((out/"run.json").read_text())
    if summary["preferred"]!="wide_principal_ct_only":
        raise ValueError("unexpected demo selection")
    for label in ("narrow_regression","narrow_principal","wide_regression","wide_principal"):
        size, slope = label.split("_")
        prefix = label+"_ct_only"
        h = np.load(out/(prefix+".npy"),allow_pickle=False)
        np.testing.assert_array_equal(h[:BAND],ref[:BAND])
        planes = []
        for axis in "xyz":
            with Image.open(out/(prefix+".tifxyz")/(axis+".tif")) as f:
                planes.append(np.asarray(f).copy())
        xyz = np.stack(planes,axis=-1)
        expected = np.stack([x+256,h,z+256],axis=-1)+origin[::-1]
        np.testing.assert_array_equal(xyz,expected.astype("f4"))
        pixels = map_coordinates(ct,[z+256,h,x+256],order=1,output=np.float64)
        with Image.open(out/(prefix+".png")) as im:
            np.testing.assert_array_equal(np.asarray(im),np.rint(pixels).astype("u1"))
        delta = abs(h-ref)
        near = np.min(abs(others-h),axis=0)
        wrong = valid & (near<=7) & (near+2<=delta)
        mae = float(delta[BAND:].mean(dtype=float))
        with Path(__file__).with_name("ablation.csv").open() as f:
            r, = (r for r in csv.DictReader(f) if r["cube"]==DEMO and r["z0"]==r["x0"]=="256"
                  and r["axis"]=="z" and r["winding"]=="52" and r["neighborhood"]==size and r["slope"]==slope)
        if (wrong.sum()!=int(r["wrong"]) or valid.sum()!=int(r["visible"])
                or round(mae,6)!=float(r["mae"])):
            raise ValueError(f"score mismatch for {label}")
        print(f"{label}  {wrong.sum()}/{valid.sum()} competitor hits, {mae:.3f} voxels MAE")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--cache",required=True,type=Path)
    check(**vars(parser.parse_args()))
