"""Transfer both frozen S5 patch estimators to every public S3 cube, including empty cases."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json

import numpy as np
from scipy.ndimage import map_coordinates

import patch_study as study

ROOT = Path(study.__file__).resolve().parent
ORDER = ("original", "wide")
FLAGS = {"s3_00994_00494_01994_512": -16, "s3_03494_01494_00494_512": 13}


def sources():
    with (ROOT / "inputs.csv").open(newline="") as f:
        expected = {r["cube"]:r["mesh_sha256"] for r in csv.DictReader(f)
                    if r["start"]=="mesh" and r["cube"].startswith("s3_")}
    if len(expected) != 8:
        raise ValueError("expected all eight Scroll 3 cubes")
    return expected


def contrast(cube, cache, mesh):
    """Unshifted sanity check on triangle centers, independent of fitting."""
    with np.load(mesh / (cube+".npz"), allow_pickle=False) as data:
        pt = data["triangles_zyx"].mean(1)
        normal = data["normal_zyx"]
        nids = len(np.unique(data["winding"]))
    keep = np.all((pt > 25) & (pt < 512-26),axis=1)
    distance = np.arange(-24,25)
    sample = pt[keep,None] + normal[keep,None]*distance[:,None]
    ct = study.load_ct(cache,cube)
    profile = map_coordinates(ct,sample.transpose(2,0,1),order=1,output=float).mean(0)
    peak = int(distance[np.argmax(profile)])
    if cube in FLAGS and peak != FLAGS[cube]:
        raise ValueError("normal-profile diagnostic changed")
    return dict(cube=cube, components=nids, centers=int(keep.sum()), offset=peak,
                center_mean=round(float(profile[24]),3), peak_mean=round(float(profile.max()),3))


def pair(cube, gt, cache, mesh, out, nml_dir):
    data = contrast(cube,cache,mesh)
    for method in ORDER:
        study.run(cube,gt,cache,mesh,out/method,nml_dir,False,wide=method=="wide")
    (out/(cube+".json")).write_text(json.dumps(data,indent=2)+"\n")
    print("paired",cube,flush=True)


def main(gt,cache,mesh,out,nml_dir,jobs):
    cubes = sources()
    out.mkdir(parents=True,exist_ok=False)
    for method in ORDER:
        (out/method).mkdir()
    with ProcessPoolExecutor(max_workers=jobs) as workers:
        pending = [workers.submit(pair,c,gt,cache,mesh,out,nml_dir) for c in sorted(cubes)]
        for job in pending:
            job.result()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("gt","cache","mesh","out"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--nml-dir",type=Path)
    parser.add_argument("--jobs",type=int,choices=[1,2],default=1)
    main(**vars(parser.parse_args()))
