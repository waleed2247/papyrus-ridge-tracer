"""Audit the selection on the starting band against the fixed four-way grid."""
from collections import Counter
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("narrow_regression", "narrow_principal", "wide_regression", "wide_principal")


def read(name):
    with (ROOT/name).open() as stream:
        return list(csv.DictReader(stream))


def key(r):
    return (r["cube"], r["z0"], r["x0"], r["axis"], r.get("sheet", r.get("component",r.get("winding"))))


def results():
    grid = {}
    for row in read("transfer_ablation.csv")+read("ablation.csv"):
        k = key(row)
        mode = row["neighborhood"]+"_"+row["slope"]
        if mode in grid.setdefault(k,{}):
            raise ValueError("duplicate grid item")
        grid[k][mode] = row
    rows = read("choice.csv")
    if len(rows)!=298 or len(grid)!=298 or set(map(key,rows))!=set(grid):
        raise ValueError("mismatched tasks")
    for r in rows:
        d = grid[key(r)]
        if set(d)!=set(MODES) or len({v["visible"] for v in d.values()})!=1:
            raise ValueError("incomplete or unmatched alternatives")
        if min(MODES,key=lambda m: float(r[m]))!=r["selected"]:
            raise ValueError("unexpected choice")
        d["band"] = d[r["selected"]]
    return rows,grid


def compare(pool, grid, mode):
    chosen = [grid[key(r)][mode] for r in pool]
    total = lambda k: sum(float(v[k]) for v in chosen)
    n = len(pool)
    diff = [int(v["wrong"])-int(grid[key(r)][MODES[0]]["wrong"]) for r,v in zip(pool,chosen)]
    return (n, f'{100*total("wrong")/total("visible"):.3f}%',f'{100*total("sustained")/(224*n):.2f}%',
            f'{total("mae")/n:.3f}',f'{100*total("near")/(224*200*n):.2f}%',
            f'{total("end")/n:.3f}',sum(v<0 for v in diff),diff.count(0),sum(v>0 for v in diff))


def line(*items):
    print("| "+" | ".join(map(str,items))+" |")


def main():
    rows,grid = results()
    print("# Starting-band selection results\n")
    print("All methods here use CT alone after the starting band. Better and worse count tasks with fewer "
          "or more competitor hits than narrow regression. The hit percentage pools assessable sites. "
          "Sustained counts tracks with eight consecutive hits. Near is the fraction of all test positions "
          "within six voxels of target. MAE is absolute Y error in voxels. See [design and caveats](CHOICE.md).\n")
    line("Scroll","Method","Tasks","Hits","Sustained","MAE","Near","End MAE","Better","Tied","Worse")
    line(*(["---"]*2+["---:"]*9))
    for tag in ("s5","s3","unflagged"):
        pool = [r for r in rows if (r["cube"].startswith(tag) if tag!="unflagged" else
                r["cube"].startswith("s3") and not r["cube"].startswith(("s3_00994_00494","s3_03494_01494")))]
        for m in (*MODES,"band"):
            line("S3 sensitivity" if tag=="unflagged" else tag.upper(), m.replace("_"," "), *compare(pool,grid,m))
    print("\n## By cube\n")
    print("The four selection columns count choices. No eligible tasks were available for two other Scroll 3 cubes. "
          "See the [exclusions](TRANSFER_RESULTS.md). Each line reuses the same tasks for the baseline and the band choice.\n")
    line("Cube","Tasks",*(m.replace("_"," ") for m in MODES),"Baseline hits","Band hits","Baseline MAE","Band MAE")
    line("---",*(["---:"]*9))
    for name in sorted({r["cube"] for r in rows}):
        pool = [r for r in rows if r["cube"]==name]
        counts = Counter(r["selected"] for r in pool)
        base, band = [compare(pool,grid,m) for m in ("narrow_regression","band")]
        line(name,len(pool),*(counts[m] for m in MODES),base[1],band[1],base[3],band[3])


if __name__=="__main__":
    main()
