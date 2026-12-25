"""Post hoc Scroll 3 CT-only factorial comparison. No path guidance or refitting."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path

import numpy as np
import patch_study as study
from ablation import pairs
from transfer_patches import sources

CHECKS = {("narrow","regression"):"original", ("wide","principal"):"wide"}
KEY = ("cube","z0","x0","component","axis")
FIELDS = ("visible","wrong","sustained","mae","near","end")


def run(args):
    name, sha, cache, mesh_dir = args
    values, labels, origin, digest = study.mesh(mesh_dir/(name+".npz"))
    if digest != sha:
        raise ValueError("Scroll 3 mesh digest mismatch")
    ct = study.load_ct(cache,name)
    side = study.SIDE
    weights = np.zeros((side,side))
    goals = np.zeros((3,side,side))
    output = []
    for z in study.TILES:
        for x in study.TILES:
            pending = list(study.tasks(values,labels,z,x,Counter()))
            if not pending:
                continue
            tile = ct[z:z+side,:,x:x+side]
            for broad in (False,True):
                for axis, slope, field in pairs(tile,broad):
                    for component, direction, target, visible, _, others in pending:
                        if axis!=direction:
                            continue
                        start = (target if axis=="z" else target.T)[:study.BAND].copy()
                        fit = study.march(field,start,goals,weights)[:1]
                        if axis=="x":
                            fit=fit.transpose(0,2,1)
                        metrics = study.score(fit,target,others,visible,axis)[0]["ct_only"]
                        output.append(dict(cube=name,z0=z,x0=x,component=component,axis=axis,
                                           neighborhood="wide" if broad else "narrow",slope=slope,
                                           visible=int(visible.sum()),**metrics))
                    del field
            print(name,z,x,len(output),flush=True)
            del pending
    return output


def validate(rows,source):
    def key(r):
        return tuple(str(r[k]) for k in KEY)
    with source.open(newline="") as f:
        base = [r for r in csv.DictReader(f) if r["method"]=="ct_only"]
    refs = {(r["estimator"],key(r)):r for r in base}
    if len(base)!=402 or len(refs)!=402:
        raise ValueError("missing or duplicate reference cases")
    expected = {k for label,k in refs if label=="original"}
    if len(expected)!=201 or {k for label,k in refs if label=="wide"}!=expected:
        raise ValueError("disjoint transfer cases")
    for neighborhood in ("narrow","wide"):
        for slope in ("regression","principal"):
            subset = [r for r in rows if r["neighborhood"]==neighborhood and r["slope"]==slope]
            if len(subset)!=201 or {key(r) for r in subset}!=expected:
                raise ValueError("incomplete factorial cell")
            label = CHECKS.get((neighborhood,slope))
            for r in subset:
                ref = refs[label or "original",key(r)]
                if str(r["visible"])!=ref["visible"] or (label and any(str(r[k])!=ref[k] for k in FIELDS)):
                    raise ValueError(f"transfer reproduction failed for {key(r)}")
    if len(rows)!=804:
        raise ValueError("unexpected rows")


def main(cache,mesh_dir,out,jobs):
    cases = [(c,sha,cache,mesh_dir) for c,sha in sorted(sources().items())]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for result in pool.map(run,cases) for r in result]
    validate(rows,Path(__file__).with_name("transfer.csv"))
    with out.open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Validated both diagonals and all four 201-task cells.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("cache","mesh_dir","out"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--jobs",type=int,choices=[1,2,3],default=1)
    main(**vars(parser.parse_args()))
