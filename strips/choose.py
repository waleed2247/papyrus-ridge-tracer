"""Select a CT extension using the first and last rows of the supplied seed band."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from ablation import pairs
import patch_study as study
from patch_summary import SOURCE
from transfer_patches import sources


def band_error(field, start):
    """Re-predict the last known row from the first. No data beyond the band in start."""
    if start.shape != (study.BAND, study.SIDE):
        raise ValueError("wrong seed band")
    current = start[0].copy()
    across = np.arange(study.SIDE)
    for j in range(1,study.BAND):
        i = np.minimum(current.astype(int),510)
        f = current-i
        v = field[j-1]
        step = current + (1-f)*v[across,i]+f*v[across,i+1]
        current = np.clip(gaussian_filter1d(step.astype("f4"),1.),0,511)
    return float(np.mean(abs(current-start[-1]),dtype=float))


def pilot(tile, axis, bands):
    # Rows 0..22, plus 27 voxels for three box passes and five for the derivative.
    # The underlying CT can extend beyond the band. Only the first 24 rows of
    # the seed surface are available. Keep the full depth and transverse context.
    crop = tile[:56] if axis=="z" else tile[:,:,:56]
    records = [dict() for _ in bands]
    for broad in (False,True):
        for direction, slope, field in pairs(crop,broad):
            if direction != axis:
                continue
            key = ("wide" if broad else "narrow")+"_"+slope
            for record, start in zip(records,bands):
                record[key] = band_error(field,start)
            del field
    return records


def run(args):
    name, sha, cache, mesh_dir = args
    values, labels, _, digest = study.mesh(mesh_dir/(name+".npz"))
    if digest != sha:
        raise ValueError("mesh digest mismatch")
    ct = study.load_ct(cache,name)
    side = study.SIDE
    result = []
    for z in study.TILES:
        for x in study.TILES:
            jobs = list(study.tasks(values,labels,z,x,Counter()))
            tile = ct[z:z+side,:,x:x+side]
            for axis in ("z","x"):
                trials = [(w,(target if axis=="z" else target.T)[:study.BAND].copy())
                          for w,d,target,*_ in jobs if axis==d]
                if not trials:
                    continue
                scores = pilot(tile,axis,[b for _,b in trials])
                for (w,_),errors in zip(trials,scores):
                    result.append(dict(cube=name,z0=z,x0=x,sheet=w,axis=axis,
                                       selected=min(errors,key=errors.get),
                                       **{k:round(v,7) for k,v in errors.items()}))
            del jobs
    print(name,len(result),flush=True)
    return result


def main(cache,mesh_dir,out,jobs):
    digests = dict(sources(),**{c:v[0] for c,v in SOURCE.items()})
    cases = [(c,v,cache,mesh_dir) for c,v in sorted(digests.items())]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for result in pool.map(run,cases) for r in result]
    if len(rows)!=298:
        raise ValueError("expected 298 tasks")
    with out.open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cache","mesh_dir","out"):
        p.add_argument(key,type=Path)
    p.add_argument("--jobs",type=int,default=1)
    main(**vars(p.parse_args()))
