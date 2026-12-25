"""Summarize the two independent mesh assignments with explicit denominators."""
import argparse
import csv
from pathlib import Path


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    cases = {r["case"] for r in rows}
    if len(cases)!=28 or len(rows)!=56 or {(r["case"],r["subset"]) for r in rows} != {
            (c,tag) for c in cases for tag in ("all","12_15")}:
        raise ValueError("expected 28 paired extensions")
    for r in rows:
        for key in list(r)[2:]:
            r[key] = (float if key.endswith("_sum") else int)(r[key])
            if r[key]<0:
                raise ValueError("negative totals")
        for prefix in ("target","proposal","given_target"):
            n = r["target_clear"] if prefix=="given_target" else r["total"]
            if sum(r[prefix+"_"+k] for k in ("clear","far","edge","doubt","ambiguous","missing"))!=n:
                raise ValueError("nonexclusive statuses")
        if r["same"]+r["different"]!=r["given_target_clear"] or r["spacing_assessed"]>r["target_clear"]:
            raise ValueError("inconsistent paired totals")
        if r["subset"]=="12_15" and r["spacing_assessed"]!=r["total"]:
            raise ValueError("unmeasured spacing")
        if r["subset"]=="all" and r["total"]!=size(r)**2:
            raise ValueError("incomplete extension")
    return rows


def size(r):
    return int(r["case"].split("_s")[-1].split("_")[0])


def totals(rows):
    return {k:sum(r[k] for r in rows) for k in list(rows[0])[2:]}


def line(*cells):
    print("| "+" | ".join(map(str,cells))+" |")


def head(*names):
    line(*names)
    line("---",*(["---:"]*(len(names)-1)))


def pct(a,b):
    return f"{100*a/b:.2f}%" if b else "—"


def audit(label,d):
    n = d["target_clear"]
    m = d["given_target_clear"]
    return (label,d["total"],n,m,d["same"],d["different"],n-m,pct(d["same"],n),
            pct(d["different"],m))


def report(rows):
    print("# PHerc0139 turn assignments\n")
    print("See [the procedure and limits](TURNS.md). P is the withheld target. Q is the proposed extension. "
          "Both counts paired cells with two confident assignments. Unresolved counts cells with clear P "
          "but no confident Q. The final two columns use different denominators.\n")
    names = ("Span","Cells","Clear P","Both","Same","Different","Unresolved","Same / clear P","Different / both")
    for tag,title in (("all","All target cells"),("12_15","Directed spacing from 12 through 15 voxels")):
        pool = [r for r in rows if r["subset"]==tag]
        d = totals(pool)
        print("## "+title+"\n")
        head(*names)
        for n in (40,80,160,320):
            part = [r for r in pool if size(r)==n]
            line(*audit(f"{n} ({len(part)} cases)",totals(part)))
        line(*audit("All",d))
        print()
        head("Assignment","Clear","Far","Boundary","Doubtful","Ambiguous","Missing")
        for k,title in (("target","P"),("proposal","Q"),("given_target","Q given clear P")):
            line(title,*(d[k+"_"+tag] for tag in ("clear","far","edge","doubt","ambiguous","missing")))
        n = d["given_target_clear"]
        print(f'\nThere are {d["spacing_assessed"]:,} measured spacings. On the {n:,} paired cells, '
              f'mean distance to the nearest turn is {d["target_um_sum"]/n:.2f} µm for P and '
              f'{d["proposal_um_sum"]/n:.2f} µm for Q. Mean P to Q displacement is '
              f'{d["displacement_um_sum"]/n:.2f} µm. Raw turn IDs differ on {d["raw_turn_change"]:,} '
              f'of these pairs, with {d["seam_same"]:,} such pairs having a winding difference below 0.5. '
              f'Absolute winding difference reaches 1.5 on {d["delta_ge_1_5"]:,} pairs.\n')
    print("## Individual cases, all target cells\n")
    head("Case",*names[1:])
    for r in rows:
        if r["subset"]=="all":
            line(*audit(r["case"],r))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path,nargs="?",default=Path(__file__).with_name("turn_comparison.csv"))
    report(read(p.parse_args().csv))
