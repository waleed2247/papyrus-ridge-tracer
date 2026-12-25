"""Audit S3 cube identities, empty cases and paired trials, then generate tables."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

import patch_summary
from patch_summary import MODES, N, changes, detail, table, totals

ROOT = Path(patch_summary.__file__).resolve().parent
ORDER = ("original", "wide")
FLAGGED = {"s3_00994_00494_01994_512": -16, "s3_03494_01494_00494_512": 13}
EXPECTED = [10, 0, 44, 6, 16, 58, 0, 67]


def load(folder):
    with (ROOT/"inputs.csv").open(newline="") as f:
        meshes = {r["cube"]:r["mesh_sha256"] for r in csv.DictReader(f)
                  if r["start"]=="mesh" and r["cube"].startswith("s3_")}
    if len(meshes)!=8:
        raise ValueError("expected eight Scroll 3 cubes")
    docs, rows = [], {m:[] for m in ORDER}
    for cube,count in zip(sorted(meshes),EXPECTED):
        diag = json.loads((folder/(cube+".json")).read_text())
        if diag["cube"] != cube or (cube in FLAGGED and diag["offset"] != FLAGGED[cube]):
            raise ValueError("unexpected intensity profile")
        original = None
        for method in ORDER:
            d = json.loads((folder/method/(cube+".json")).read_text())
            if (d["cube"]!=cube or d["mesh_sha256"]!=meshes[cube] or len(d["tasks"])!=count
                    or d["attempts"].get("eligible",0)!=count
                    or sum(d["attempts"].values()) != 8*diag["components"]
                    or d.get("estimator","original")!=method):
                raise ValueError("wrong mesh, count or estimator")
            seen = set()
            for r in d["tasks"]:
                key = tuple(r[k] for k in ("winding","z0","x0","axis"))
                if (key in seen or key[1] not in (32,256) or key[2] not in (32,256)
                        or key[3] not in ("z","x") or not N//2 <= r["visible"] <= N
                        or bool(r["used"]) != bool(r["placements"])
                        or not len(r["used"]) <= r["eligible"] or set(r["metrics"])!=set(MODES)):
                    raise ValueError("invalid patch record")
                seen.add(key)
                for metric in r["metrics"].values():
                    if (not 0<=metric["wrong"]<=r["visible"] or not 0<=metric["near"]<=N
                            or not 0<=metric["sustained"]<=224 or metric["mae"]<0
                            or (not r["used"] and metric != r["metrics"]["ct_only"])):
                        raise ValueError("unexpected patch scores")
                rows[method].append(dict(cube=cube,**r))
            common = dict(attempts=d["attempts"],paths=d["paths"],
                          tasks=[{k:v for k,v in r.items() if k!="metrics"} for r in d["tasks"]])
            if original is None:
                original = common
                docs.append(dict(**diag,**common))
            elif common!=original:
                raise ValueError("patch selection, cue placement or input differs across estimators")
    return docs, rows


def subsets(rows):
    return [("All",rows),("Without flagged",[r for r in rows if r["cube"] not in FLAGGED]),
            ("+Z",[r for r in rows if r["axis"]=="z"]),("+X",[r for r in rows if r["axis"]=="x"])]


def support(docs):
    for d in docs:
        tasks = d["tasks"]
        yield [d["cube"],len(tasks),sum(not t["used"] for t in tasks),sum(len(t["used"]) for t in tasks),
               len({i for r in tasks for i in r["used"]}),sum(r["placements"] for r in tasks),
               sum(t["visible"] for t in tasks)]


def cube_rates(docs,rows):
    for d in docs:
        for m in ORDER:
            subset = [r for r in rows[m] if r["cube"]==d["cube"]]
            scores = [f"{totals(subset,key)[1]:.3f}%" if subset else "—" for key in MODES]
            yield [d["cube"],m,*scores]


def compare(rows):
    for (group,first),(_,second) in zip(subsets(rows["original"]),subsets(rows["wide"])):
        for key,label in MODES.items():
            diff = [100*(b["metrics"][key]["wrong"]-a["metrics"][key]["wrong"])/a["visible"]
                    for a,b in zip(first,second)]
            pooled = totals(second,key)[1]-totals(first,key)[1]
            yield [group,label,f"{pooled:+.3f}",f"{median(diff):+.3f}",sum(d<0 for d in diff),
                   diff.count(0),sum(d>0 for d in diff)]


def report(docs,rows):
    print("# Scroll 3 transfer measurements\n")
    print("The same geometry screen and candidate placements apply to both estimators. "
          "A Scroll 3 component is a local piece of the cropped mesh. Its ID does not establish "
          "winding identity. See [methods and interpretation](TRANSFER.md).\n")
    print("## All eight cubes, including exclusions\n")
    print("The offset is the location in voxels of the strongest mean CT response along mesh "
          "normals, scanned from −24 to +24. Peak − center reports the change in mean 8-bit intensity. No coordinates were shifted.\n")
    table(["Cube","Components","Centers","Peak offset","Peak − center","Missing or folded","Margin","Steep","Sparse competitors","Eligible"],
          [[d["cube"],d["components"],d["centers"],f'{d["offset"]:+d}',f'{d["peak_mean"]-d["center_mean"]:.3f}',*(d["attempts"].get(k,0) for k in
            ("missing_or_folded","margin","steep","too_few_competitors","eligible"))] for d in docs])
    records = list(support(docs))
    records.append(["All",*[sum(col) for col in list(zip(*records))[1:]]])
    table(["Cube","Tasks","Zero paths","Path uses","Distinct seeds","Cue sites","Assessable"],records)
    print("## Surface errors\n")
    print("Hits are pooled over assessable positions. Sustained means a track with eight "
          "consecutive hits. Absolute Y errors and agreement within six voxels include all "
          "test positions. The far edge is reported separately. The sensitivity group excludes "
          "both flagged cubes.\n")
    table(["Estimator","Group","Method","Hits","Hit rate","Sustained","MAE","Near","End MAE"],
          [[m,*r] for m in ORDER for r in detail(subsets(rows[m]))])
    print("## Paired guidance effect\n")
    print("Ridge offsets minus the named control, in percentage points. A negative value favors "
          "Ridge. Better, tied and worse count directional tasks.\n")
    table(["Estimator","Group","Control","Pooled Δ","Median Δ","Better","Tied","Worse","Range"],
          [[m,*r] for m in ORDER for r in changes(subsets(rows[m]))])
    print("## Paired estimator effect\n")
    print("Wide minus original in percentage points, with the guidance method fixed. A negative "
          "value favors the wide estimator.\n")
    table(["Group","Method","Pooled Δ","Median Δ","Better","Tied","Worse"],compare(rows))
    print("## Competitor-hit rates by cube\n")
    table(["Cube","Estimator",*MODES.values()],cube_rates(docs,rows),last=True)


def write_csv(rows,dest):
    with dest.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["estimator","cube","flagged","z0","x0","component","axis","eligible_crossings",
                    "used","placements","visible","method","wrong","sustained","mae","near","end"])
        for method in ORDER:
            for r in rows[method]:
                for key in MODES:
                    s=r["metrics"][key]
                    w.writerow([method,r["cube"],int(r["cube"] in FLAGGED),r["z0"],r["x0"],r["winding"],
                                r["axis"],r["eligible"],len(r["used"]),r["placements"],r["visible"],key,
                                s["wrong"],s["sustained"],s["mae"],s["near"],s["end"]])


def write_cubes(docs,dest):
    reasons = ("missing_or_folded", "margin", "steep", "too_few_competitors")
    with dest.open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["cube","flagged","components","centers","peak_offset","center_mean","peak_mean",
                    *reasons,"eligible","zero_paths","path_uses","distinct_seeds","cue_sites","assessable"])
        for d, counts in zip(docs,support(docs)):
            w.writerow([d["cube"],int(d["cube"] in FLAGGED),d["components"],d["centers"],
                        d["offset"],d["center_mean"],d["peak_mean"],
                        *(d["attempts"].get(k,0) for k in reasons),*counts[1:]])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--csv",type=Path)
    parser.add_argument("--cubes",type=Path)
    args=parser.parse_args()
    docs,rows=load(args.folder)
    if args.csv:
        write_csv(rows,args.csv)
    if args.cubes:
        write_cubes(docs,args.cubes)
    report(docs,rows)
