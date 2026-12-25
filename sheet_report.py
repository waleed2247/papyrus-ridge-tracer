"""Validate the paired synthetic sweep and print complete summary tables."""
import argparse
import csv
import json
from pathlib import Path
import statistics as stats

from sheet_test import cases, BUDGETS, X, Y

NAMES = dict(unassisted="No cues", geometry="Geometry", mask="Mask model", ct="Mask + CT",
             shift="Shifted CT cues", swap="Competing CT peak")


def read(runs):
    files = sorted(runs.glob("*.json"))
    if [p.name for p in files] != [f"{i:03d}.json" for i in range(len(cases()))]:
        raise ValueError("incomplete sweep")
    data = []
    for path, case in zip(files, cases()):
        r = json.loads(path.read_text())
        if tuple(r[k] for k in ("seed", "fold", "contrast", "bad")) != case:
            raise ValueError("case mismatch")
        for budget in BUDGETS:
            methods = r["budgets"][str(budget)]
            if set(methods) != set(NAMES)-{"unassisted"}:
                raise ValueError("missing method")
            for key, m in methods.items():
                order = r["orders"].get(key, r["orders"]["ct"])[:budget]
                if (m["selected"] != len(order) or len(order) != budget
                        or not set(m["used"]) <= set(order) or len(set(order)) != budget):
                    raise ValueError("bad queue")
                if key in ("shift", "swap") and m["used"] != methods["ct"]["used"]:
                    raise ValueError("cross-control mismatch")
            for m in [r["unassisted"], *methods.values()]:
                if (m["vertices"] != len(X)*len(Y) or m["rows"] != len(Y)
                        or not 0 <= m["wrong"] <= m["vertices"]
                        or not 0 <= m["sustained_rows"] <= m["rows"] or m["mae"] < 0):
                    raise ValueError("invalid mesh metric")
        data.append(r)
    return data


def score(row, key, budget):
    return row["unassisted"] if key == "unassisted" else row["budgets"][str(budget)][key]


def wrong(m):
    return 100*m["wrong"]/m["vertices"]


def average(rows, key, budget):
    return stats.mean(wrong(score(r, key, budget)) for r in rows)


def table(headers, entries, *, last=False):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in entries:
        print("| " + " | ".join(map(str, row)) + " |")
    if not last:
        print()


def means(rows):
    for budget in BUDGETS:
        for key, name in NAMES.items():
            if key == "unassisted" and budget != BUDGETS[0]:
                continue
            s = [score(r, key, budget) for r in rows]
            offered = sum(m.get("selected", 0) for m in s)
            used = sum(len(m.get("used", [])) for m in s)
            sustained = 100*stats.mean(m["sustained_rows"]/m["rows"] for m in s)
            yield [name, 0 if key == "unassisted" else budget,
                   f"{used}/{offered}" if offered else "—", f"{stats.mean(map(wrong, s)):.2f}%",
                   f"{sustained:.2f}%", f'{stats.mean(m["mae"] for m in s):.3f}']


def paired(rows):
    for budget in BUDGETS:
        for key, name in NAMES.items():
            if key == "ct":
                continue
            diff = [wrong(score(r, "ct", budget))-wrong(score(r, key, budget)) for r in rows]
            seeds = sorted({r["seed"] for r in rows})
            by_seed = [stats.mean(d for d,r in zip(diff, rows) if r["seed"] == v) for v in seeds]
            yield [budget, name, f"{stats.mean(diff):+.2f}", f"{stats.median(diff):+.2f}",
                   sum(d < 0 for d in diff), diff.count(0), sum(d > 0 for d in diff),
                   f"{min(by_seed):+.2f} to {max(by_seed):+.2f}"]


def strata(rows):
    for field, values, names in [("fold", (False, True), ("Parallel", "Pinched")),
                                 ("contrast", (0, 12, 18), ("0", "12", "18")),
                                 ("bad", (.25, .50), ("25%", "50%"))]:
        for val, name in zip(values, names):
            group = [r for r in rows if r[field] == val]
            for budget in BUDGETS:
                yield [name, len(group), budget, *(f"{average(group,k,budget):.2f}%" for k in NAMES)]


def summary(rows):
    print("# Synthetic sheet tracking results\n")
    print("The same target boundary starts every solve. Lower error is better. Cues that do not "
          "reach the supplied boundary or fall outside its gate still consume a queue slot. "
          "Every case contributes equally. See [design and limitations](SHEETS.md).\n")
    table(["Queue", "Budget", "Used / offered", "Wrong vertices", "Rows with sustained errors",
           "Mean depth error (voxels)"], means(rows))
    print("## Paired wrong-sheet error\n")
    print("Each difference is mask + CT minus the comparison in percentage points. Negative numbers "
          "favor the CT queue. Better, tied and worse count paired scenes. The range spans the six "
          "seed averages, each based on twelve related conditions.\n")
    table(["Budget", "Compared with", "Mean", "Median", "Better", "Tied", "Worse", "Seed range"],
          paired(rows))
    print("## Wrong-sheet fraction by single factor\n")
    print("Groups vary one factor at a time and pool over the others. The three numbers 0, 12 "
          "and 18 describe central contrast changes. Percentages in the first column give the "
          "fraction of mask paths switching to the neighboring sheet and back.\n")
    table(["Factor", "Cases", "Budget", *NAMES.values()], strata(rows), last=True)


def save(rows, out):
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["seed", "pinched", "contrast", "switch_rate", "budget", "queue",
                    "selected", "used", "wrong", "vertices", "sustained_rows", "rows", "mae"])
        for r in rows:
            for b in BUDGETS:
                for key in NAMES:
                    if key == "unassisted" and b != BUDGETS[0]:
                        continue
                    m = score(r, key, b)
                    w.writerow([r["seed"], int(r["fold"]), r["contrast"], r["bad"],
                                0 if key == "unassisted" else b, key, m.get("selected", 0),
                                len(m.get("used", [])), m["wrong"], m["vertices"],
                                m["sustained_rows"], m["rows"], m["mae"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", type=Path)
    p.add_argument("--csv", type=Path)
    args = p.parse_args()
    data = read(args.runs)
    summary(data)
    if args.csv:
        save(data, args.csv)
