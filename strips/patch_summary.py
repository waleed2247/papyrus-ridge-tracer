"""Validate and summarize patch metrics. No CT, mesh or annotation access required."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, median

SOURCE = {
    "s5_06994_00994_04994_512": ("56a5f9b0dcbdd4d6eb06414966bde647c4b98385fbb23ebb3ba7c45a0c703a01",75),
    "s5_07994_01994_05494_512": ("0e67281bd21885ad0f0718bbc2c160614396add757bc2521329d44f07964ad93",22),
}
MODES = {"ct_only":"CT only", "straight":"Initial tangent", "refined":"Ridge offsets",
         "reflected":"Reflected offsets"}
N = 224*200


def read(folder):
    docs, rows = [], []
    for cube,(digest,count) in SOURCE.items():
        d = json.loads((folder/(cube+".json")).read_text())
        if (d["mesh_sha256"] != digest or d["cube"] != cube or len(d["tasks"]) != count
                or d["attempts"]["eligible"] != count):
            raise ValueError("wrong mesh or task count")
        seen = set()
        for row in d["tasks"]:
            key = tuple(row[k] for k in ("winding","z0","x0","axis"))
            if (key in seen or key[1] not in (32,256) or key[2] not in (32,256)
                    or key[3] not in ("z","x") or not N//2 <= row["visible"] <= N
                    or bool(row["used"]) != bool(row["placements"])
                    or not len(row["used"]) <= row["eligible"]
                    or set(row["metrics"]) != set(MODES)):
                raise ValueError("invalid patch record")
            seen.add(key)
            for result in row["metrics"].values():
                if (not 0 <= result["wrong"] <= row["visible"] or not 0 <= result["near"] <= N
                        or not 0 <= result["sustained"] <= 224
                        or (not row["used"] and result != row["metrics"]["ct_only"])):
                    raise ValueError("invalid metrics")
            rows.append(dict(cube=cube,**row))
        docs.append(d)
    return docs, rows


def table(headers, rows, *, last=False):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|"*len(headers))
    for r in rows:
        print("| " + " | ".join(map(str,r)) + " |")
    if not last:
        print()


def totals(r, key):
    values = [t["metrics"][key] for t in r]
    def total(k):
        return sum(m[k] for m in values)
    hits = total("wrong")
    return (hits, 100*hits/sum(t["visible"] for t in r), 100*total("sustained")/(224*len(r)),
            total("mae")/len(r), 100*total("near")/(N*len(r)), total("end")/len(r))


def detail(groups):
    for tag, r in groups:
        for k,m in MODES.items():
            hits,rate,runs,mae,near,end = totals(r,k)
            yield [tag,m,hits,f"{rate:.3f}%",f"{runs:.2f}%",f"{mae:.3f}",f"{near:.2f}%",f"{end:.3f}"]


def changes(groups):
    for tag, rows in groups:
        for key in ["ct_only","straight","reflected"]:
            change = [100*(r["metrics"]["refined"]["wrong"]-r["metrics"][key]["wrong"])/r["visible"]
                      for r in rows]
            diff = totals(rows,"refined")[1]-totals(rows,key)[1]
            yield [tag,MODES[key], f"{diff:+.3f}", f"{median(change):+.3f}",
                   sum(d<0 for d in change),change.count(0),sum(d>0 for d in change),
                   f"{min(change):+.2f} to {max(change):+.2f}"]


def summary(docs, rows):
    groups = [("All",rows)]+[(c[3:8],[r for r in rows if r["cube"]==c]) for c in SOURCE]
    groups.extend(("+"+a.upper(), [r for r in rows if r["axis"]==a]) for a in ("z","x"))
    estimators = {d.get("estimator","original") for d in docs}
    if len(estimators)!=1 or not estimators <= {"wide", "original"}:
        raise ValueError("unexpected estimator combination")
    if "wide" in estimators:
        print("# Scroll 5 patch propagation with a wider CT neighborhood\n")
    else:
        print("# Scroll 5 patch propagation results\n")
    print("The two cube IDs are abbreviated by their starting Z coordinate. Each task propagates "
          "a 224 × 224 surface from a 24-row starting band. The two directions can reuse the same "
          "mesh. See [methods and limits](PATCHES.md).\n")
    print("## Eligibility and support\n")
    table(["Cube","Missing or folded","Margin","Steep","Sparse competitors","Eligible"],
          [[d["cube"],*(d["attempts"].get(k,0) for k in
            ("missing_or_folded","margin","steep","too_few_competitors","eligible"))] for d in docs])
    table(["Group","Tasks","Zero paths","Path uses","Distinct seeds","Cue sites","Test sites","Assessable"],
          [[tag,len(r),sum(not t["used"] for t in r),sum(len(t["used"]) for t in r),
            len({(t["cube"],i) for t in r for i in t["used"]}),sum(t["placements"] for t in r),
            len(r)*N,sum(t["visible"] for t in r)] for tag,r in groups])
    print("## Surface errors\n")
    print("Hit rates use all assessable positions pooled within each group. Sustained errors count "
          "the fraction of tracks with eight successive hits. Depth errors are absolute Y distances "
          "in voxels. Near means within six voxels of the target. MAE and near include all test "
          "sites. The final column uses just the far edge.\n")
    table(["Group","Method","Hits","Hit rate","Sustained","MAE","Near","End MAE"],detail(groups))
    print("## Paired changes in competitor hits\n")
    print("Ridge offsets minus the named control, in percentage points. Negative values favor Ridge. "
          "The median and range use individual task rates. Better, tied and worse are task counts.\n")
    table(["Group","Control","Pooled Δ","Median Δ","Better","Tied","Worse","Range"],changes(groups),last=True)


def write_csv(rows,path):
    with path.open("w",newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cube","z0","x0","winding","axis","eligible_crossings","used","placements",
                    "visible","method","wrong","sustained","mae","near","end"])
        for r in rows:
            for k in MODES:
                m = r["metrics"][k]
                w.writerow([r["cube"],r["z0"],r["x0"],r["winding"],r["axis"],r["eligible"],
                            len(r["used"]),r["placements"],r["visible"],k,m["wrong"],
                            m["sustained"],m["mae"],m["near"],m["end"]])


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs",type=Path)
    p.add_argument("--csv",type=Path)
    args=p.parse_args()
    docs,rows=read(args.runs)
    if args.csv:
        write_csv(rows,args.csv)
    summary(docs,rows)
