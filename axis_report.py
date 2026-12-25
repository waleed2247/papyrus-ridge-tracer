"""Summarize the axis diagnostic. Matched label counts and fibers are local to each cube."""
import argparse
import csv
import json
from pathlib import Path

METHODS = {"native": "Ridge", "three": "Three axes", "union": "Union"}
SECTIONS = ("all", "ten", "fifty", "matched")
FIELDS = ("n", "y", "labels", "hits", "supported_y", "supported_labels", "fibers", "possible")


def load(folder):
    meta = json.loads(Path("manifest.json").read_text())["cubes"]
    cubes = sorted(c for c, r in meta.items() if r["side"] == 256)
    if sorted(p.stem for p in folder.glob("*.json")) != cubes or len(cubes) != 10:
        raise ValueError("expected the ten 256-cube records")
    rows = []
    for cube in cubes:
        r = json.loads((folder / (cube + ".json")).read_text())
        group = ("Development" if meta[cube]["archive_stage"] == "development"
                 else "Scroll 5 held out" if cube.startswith("s5") else "Scroll 1 follow-up")
        if set(r) != set(METHODS) or r["union"]["all"]["n"] < r["native"]["all"]["n"]:
            raise ValueError("missing candidate pool")
        for method in METHODS:
            for section in SECTIONS:
                m = r[method][section]
                if section != "all":
                    limit = 10 if section == "ten" else 50
                    if section == "matched":
                        limit = min(len(row["order"]) for row in r.values())
                    if m["labels"] != m["n"] or m["n"] != min(r[method]["all"]["labels"], limit):
                        raise ValueError("wrong rank budget")
                for radius in (2, 4):
                    q = m[f"r{radius}"]
                    if q["possible"] > min(q["labels"], q["fibers"]) or q["paths"] > m["n"]:
                        raise ValueError("implausible assignment")
                    rows.append(dict(cube=cube, group=group, method=method, section=section, radius=radius,
                                     n=m["n"], y=m["y"], labels=m["labels"], hits=q["paths"],
                                     supported_y=q["y"], supported_labels=q["labels"],
                                     fibers=q["fibers"], possible=q["possible"]))
    return rows


def summary(rows):
    print("# Directional detection on the ten public 256³ cubes\n")
    print("All counts follow the shipped center adjustment. A pair gives strict / wide matches "
          "at two and four voxels. The filtered queues offer ten or up to fifty distinct predicted "
          "IDs per cube. Reference identities and predicted labels are local to a cube.\n")
    print("| Group | Pool | Candidates | Y dominant | Y hits | All hits | IDs with hits | Reference fibers | One-to-one | First 10 | Up to 50 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for group in ("Development", "Scroll 1 follow-up", "Scroll 5 held out"):
        for method, name in METHODS.items():
            data = [r for r in rows if r["group"]==group and r["method"]==method]

            def total(k, radius=2, section="all"):
                return sum(r[k] for r in data if r["radius"]==radius and r["section"]==section)

            def pair(k, section="all"):
                return f"{total(k,2,section)} / {total(k,4,section)}"

            def queue(section):
                return pair("hits",section) + " of " + str(total("n",section=section))

            values = [group, name, total("n"), total("y"), pair("supported_y"), pair("hits"),
                      pair("supported_labels"), pair("fibers"), pair("possible"), queue("ten"), queue("fifty")]
            print("| " + " | ".join(map(str,values)) + " |")
    print()
    print("One-to-one counts are the maximum cardinality of a matching between predicted IDs "
          "and supporting reference fibers over all eligible paths. They are retrospective "
          "capacity diagnostics. No annotation enters the queues.\n")
    print("## Equal queue sizes on the two Scroll 5 mask holdouts\n")
    print("After observing that some queues ran out before fifty, we repeated the count at "
          "the shortest available prefix per cube (41 and 44). This secondary check uses the "
          "same frozen ordering and exactly 85 suggestions per method.\n")
    print("| Pool | Strict hits | Wide hits | Distinct strict fibers | Distinct wide fibers |")
    print("|---|---|---|---|---|")
    for method, name in METHODS.items():
        group = [r for r in rows if r["method"] == method and r["section"] == "matched"
                 and r["group"] == "Scroll 5 held out"]
        values = [sum(r[k] for r in group if r["radius"] == radius)
                  for k in ("hits", "fibers") for radius in (2,4)]
        print("| " + name + " | " + " | ".join(map(str, values)) + " |")
    print()
    print("## Individual cubes at the strict tolerance\n")
    print("| Cube | Pool | Candidates | Y dominant | Y hits | All hits | IDs with hits | Reference fibers | One-to-one | First 10 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["radius"] != 2 or r["section"] != "all":
            continue
        top = next(q for q in rows if q["cube"] == r["cube"] and q["method"] == r["method"]
                   and q["radius"] == 2 and q["section"] == "ten")
        values = [r["cube"], METHODS[r["method"]], r["n"], r["y"], r["supported_y"], r["hits"],
                  r["supported_labels"],r["fibers"],r["possible"],top["hits"]]
        print("| " + " | ".join(map(str,values)) + " |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--csv", type=Path)
    args = p.parse_args()
    rows = load(args.folder)
    summary(rows)
    if args.csv:
        with args.csv.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, lineterminator="\n", fieldnames=["cube","group","method","section","radius",*FIELDS])
            writer.writeheader()
            writer.writerows(rows)
