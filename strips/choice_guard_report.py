"""Audit paired choices, abstentions and geometric losses from the checked CSVs."""
import argparse
import csv
from pathlib import Path
from statistics import median

from choice_report import key, MODES, results

BASE = MODES[0]
METHODS = ("base", "band", "guard")


def records(path):
    pilots, grid = results()
    with path.open() as f:
        rows = list(csv.DictReader(f))
    if list(map(key,rows)) != list(map(key,pilots)):
        raise ValueError("guard task mismatch")
    for row, pilot in zip(rows,pilots):
        g = grid[key(row)]
        b = pilot["selected"]
        gains = [float(row[f"gain{i}"]) for i in range(1,5)]
        a = b if min(gains)>0 else BASE
        if (b != row["selected"] or a != row["guarded"] or
            abs(sum(gains)/4 - (float(pilot[BASE])-float(pilot[b]))) > 1.1e-7):
            raise ValueError("inconsistent block decision")
        r = dict(cube=row["cube"],z0=row["z0"],x0=row["x0"],axis=row["axis"],sheet=row["sheet"],
                 band_method=b,guard_method=a,visible=int(g[BASE]["visible"]))
        for name,mode in zip(METHODS,(BASE,b,a)):
            track = g[mode]
            for m in ("wrong","sustained","near","mae","end"):
                r[name+"_"+m] = (float if m in ("mae","end") else int)(track[m])
            for tag in ("close","first"):
                n = r[tag+"_n"] = int(row[tag+"_n"])
                count = int(row[("base" if mode==BASE else "band")+"_"+tag])
                if not (0<=count<=min(n,r[name+"_wrong"]) and n<=r["visible"] and
                        r[name+"_wrong"]-count<=r["visible"]-n):
                    raise ValueError("invalid subset count")
                r[name+"_"+tag] = count
            r[name+"_pp"] = 100*(r[name+"_wrong"]-r["base_wrong"])/r["visible"]
            r[name+"_dm"] = round(r[name+"_mae"]-r["base_mae"],6)
        yield r


def line(*items):
    print("| "+" | ".join(map(str,items))+" |")


def table(*heads):
    line(*heads)
    line("---",*(["---:"]*(len(heads)-1)))


def pct(a,b):
    return f"{100*a/b:.3f}%" if b else "—"


def summary(pool,t):
    n = len(pool)
    def total(m):
        return sum(r[t+"_"+m] for r in pool)
    def size(m):
        return sum(r[m] for r in pool)
    return (n, pct(total("wrong"),size("visible")), pct(total("sustained"),224*n),
            f'{total("mae")/n:.3f}',pct(total("near"),44800*n),f'{total("end")/n:.3f}',
            pct(total("close"),size("close_n")),pct(total("first"),size("first_n")))


def risk(pool,t):
    hits = [r[t+"_pp"] for r in pool]
    worse = [x for x in hits if x>0]
    mae = [r[t+"_dm"] for r in pool]
    return (sum(x<0 for x in hits),hits.count(0),len(worse),
            sum(x>0 for x in mae),sum(x>0 and y>0 for x,y in zip(hits,mae)),
            sum(x>=5 for x in hits),sum(x>=10 for x in hits),
            f'{median(worse):.2f}' if worse else "—", f'{max(hits):.2f}', f'{max(mae):.2f}')


def report(rows):
    s3, s5 = ([r for r in rows if r["cube"].startswith(prefix)] for prefix in ("s3","s5"))
    sensitivity = [r for r in s3 if not r["cube"].startswith(("s3_00994_00494","s3_03494_01494"))]
    groups = [("All",rows),("S3",s3),("S5",s5),("S3 sensitivity",sensitivity)]
    print("# Checks on the starting-band choice\n")
    print("Read [the design and interpretation](CHOICE_GUARD.md) before using these numbers. "
          "Base uses narrow regression. Band uses the lowest pilot MAE. Guard reverts to base "
          "unless all four transverse blocks favor the same candidate over base. "
          "Close and first show pooled hits on sites with a 12–15 Y gap and on the first 50 test rows, respectively.\n")
    table("Pool","Rule","Tasks","Hits","Sustained","MAE","Near","End MAE","Close","First")
    for name,pool in groups:
        for t in METHODS:
            line(name,t,*summary(pool,t))
    print("\n## Paired increases over base\n")
    print("Better, equal and worse refer to the number of hits per task. Both counts increases "
          "in hits and MAE together. Hit increases are in percentage points (pp). The median uses "
          "only increases, the maxima cover all tasks. MAE increases are in Y voxels.\n")
    table("Pool","Rule","Better","Equal","Worse","MAE worse","Both","≥5 pp","≥10 pp","Median pp","Max pp","Max MAE rise")
    for name,pool in groups:
        for t in ("band","guard"):
            line(name,t,*risk(pool,t))
    print("\n## How much did the guard change?\n")
    print("A switch is any departure from base. Compare the retained and reverted switches with "
          "the original band decisions on those same tasks. The random control keeps exactly as many "
          "switches as the guard, uniformly among all band switches within each scroll. Expected counts "
          "and pooled hit rates follow by linearity with a fixed denominator.\n")
    table("Scroll","All","Band switches","Kept","Reverted","Kept better","Kept worse","Reverted better",
          "Reverted worse","Random better","Random worse","Random hits")
    subsets = []
    for name,pool in groups[1:3]:
        candidates = [r for r in pool if r["band_method"]!=BASE]
        kept = [r for r in candidates if r["guard_method"]!=BASE]
        reverted = [r for r in candidates if r["guard_method"]==BASE]
        subsets.extend([(name+" kept",kept),(name+" reverted",reverted)])
        frac = len(kept)/len(candidates)
        expected = sum(r["base_wrong"]+frac*(r["band_wrong"]-r["base_wrong"]) for r in pool)
        a,b,c = [risk(part,"band") for part in (kept,reverted,candidates)]
        line(name,len(pool),len(candidates),len(kept),len(reverted),a[0],a[2],b[0],b[2],
             f"{frac*c[0]:.2f}", f"{frac*c[2]:.2f}",pct(expected,sum(r["visible"] for r in pool)))
    print()
    table("Subset","Rule","Tasks","Hits","Sustained","MAE","Near","End MAE","Close","First")
    for name,pool in subsets:
        for t in ("base","band"):
            line(name,t,*summary(pool,t))
    print("\n## Where the losses occur\n")
    print("Counts cover all eligible tasks by cube and direction. The three site columns are "
          "denominators shared by all policies. Close tasks have at least one close site.\n")
    table("Cube","Axis","Tasks","Visible","Close sites","Close tasks","First sites",
          "Band worse","Guard worse","Band MAE worse","Guard MAE worse","Band max pp")
    for cube,axis in sorted({(r["cube"],r["axis"]) for r in rows}):
        pool = [r for r in rows if (r["cube"],r["axis"])==(cube,axis)]
        b,g = risk(pool,"band"),risk(pool,"guard")
        line(cube,axis,len(pool),sum(r["visible"] for r in pool),sum(r["close_n"] for r in pool),
             sum(r["close_n"]>0 for r in pool),sum(r["first_n"] for r in pool),b[2],g[2],b[3],g[3],b[-2])
    print("\n## Worst extensions\n")
    print("Union of the top five band increases in hit percentage and in MAE. "
          "The final column says whether the guard kept the band switch.\n")
    table("Cube","Z0","X0","Axis","ID","Band","Base hits","Band hits","Δ pp","Δ MAE","Kept")
    top = []
    for m in ("band_pp","band_dm"):
        for r in sorted(rows,key=lambda r:-r[m])[:5]:
            if r not in top:
                top.append(r)
    for r in top:
        line(*(r[k] for k in ("cube","z0","x0","axis","sheet","band_method")),
             *(pct(r[t+"_wrong"],r["visible"]) for t in ("base","band")),
             f'{r["band_pp"]:+.3f}',f'{r["band_dm"]:+.3f}',"yes" if r["guard_method"]!=BASE else "no")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,nargs="?",default=Path(__file__).with_name("choice_guard.csv"))
    p.add_argument("--paired",type=Path)
    args = p.parse_args()
    rows = list(records(args.input))
    if args.paired:
        with args.paired.open("x",newline="") as f:
            w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    report(rows)
