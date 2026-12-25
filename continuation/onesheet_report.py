"""Recheck exact retention thresholds and tabulate the matched cases."""
import argparse
import csv
from pathlib import Path


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    if len(rows)!=28 or len({r['case'] for r in rows})!=28:
        raise ValueError("expected the complete 28-case set")
    for r in rows:
        n,m,a = (int(r[k]) for k in ("vertices","trusted","quads"))
        if not 0<=m<=n or a<0 or int(r["failed"]) not in (0,1):
            raise ValueError("invalid counts")
        if 2*m<n or a==0:
            if r["decision"]!="refused" or any(r[k] for k in ("kept","pieces","kept_pct")):
                raise ValueError("missing refusal")
            continue
        b = int(r["kept"])
        if (not 0<=b<=a or float(r["kept_pct"])!=round(100*b/a,6)
                or r["decision"]!=("flag" if 5*b<4*a else "pass")):
            raise ValueError("inconsistent retention")
    return rows


def line(*items):
    print("| "+" | ".join(map(str,items))+" |")


def report(rows):
    print("# OneSheet health versus extension failure\n")
    print("See [the protocol and limits](ONESHEET.md). A low-retention flag means less "
          "than 80% of eligible quads were kept. Refusals are counted separately. "
          "The failure column uses the original extension benchmark, before cutting.\n")
    line("Span","Cases","Failures flagged","Failures refused","Failures passed",
         "Nonfailures flagged","Nonfailures refused","Nonfailures passed")
    line("---",*(["---:"]*7))
    for n in ("40","80","160","320","All"):
        q = [r for r in rows if n=="All" or r["size"]==n]
        line(n,len(q),*(sum(r["failed"]==f and r["decision"]==k for r in q)
                        for f in ("1","0") for k in ("flag","refused","pass")))
    print("\n## Individual traces\n")
    line("Case","Trusted / valid","Kept / eligible","Retention","Pieces","Decision","Wrong area","Failed")
    line("---",*(["---:"]*7))
    for r in rows:
        kept = r["kept"] or "—"
        pct = f'{float(r["kept_pct"]):.2f}%' if r["kept_pct"] else "—"
        line(r["case"],f'{r["trusted"]} / {r["vertices"]}',f'{kept} / {r["quads"]}',pct,
             r["pieces"] or "—",r["decision"],r["wrong_pct"]+"%","yes" if int(r["failed"]) else "no")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path,nargs="?",default=Path(__file__).with_name("onesheet.csv"))
    report(read(p.parse_args().csv))
