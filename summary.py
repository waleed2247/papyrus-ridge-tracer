"""Regenerate the public tables from scorecards, comparisons and review counts."""
import csv
from decimal import Decimal as D
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCORES = ROOT/"scores"
RAW, PEN = "erl", "erl_merge_penalized"
METHODS = {"cc": "Components", "loomline": "Loomline", "ridge": "Ridge v2.1",
           "repair": "Repair", "archive": "Archived v2"}
GROUPS = [(256,"primary","S1",5),(256,"cross_scroll","S5",3),(256,"held_out","S5",2),
          (512,"cross_scroll","S5",3),(512,"held_out","S3",8)]


def read(path):
    return json.loads(path.read_text())


def collect():
    manifest = read(ROOT/"manifest.json")
    with (SCORES/"comparison.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    cubes = {}
    for row in rows:
        name, method = row["cube"], row["method"]
        meta = manifest["cubes"][name]
        if row["split"] != meta["split"] or int(row["side"]) != meta["side"]:
            raise ValueError("wrong group")
        if method in cubes.setdefault(name, {}):
            raise ValueError("duplicate case")
        if method != "loomline":
            f = SCORES/("ridge" if method == "cc" else method)/("fibers_"+name+".json")
            card = read(f)
            if (card["scoring_version"] != 3 or card["tolerance"] != 2 or
                    card["target"] != "fibers_"+name or card["split"] != meta["split"]
                    or card["size_class"] != meta["side"]):
                raise ValueError(f"card identity mismatch in {f}")
            measured = (card["floors"]["floor_connected_components"]
                        if method == "cc" else card["metrics"])
            for key in measured.keys() & row.keys():
                if D(str(measured[key])) != D(row[key]):
                    raise ValueError(f"card mismatch in {f} for {key}")
        cubes[name][method] = row
    if len(cubes) != 21 or not all(set(q) == set(METHODS) for q in cubes.values()):
        raise ValueError("incomplete evidence")
    return cubes


def wins(group, method, reference):
    return sum(all(D(q[method][k]) > D(q[reference][k]) for k in (RAW, PEN)) for q in group)


def pair(rows):
    n = len(rows)
    return " / ".join(f"{sum(D(str(r[k])) for r in rows) / n:.3f}" for k in (RAW, PEN))


def tables(cubes):
    review = read(SCORES/"review.json")
    ablation = read(SCORES/"ablation.json")
    if set(cubes) != set(review) or set(cubes) != set(ablation):
        raise ValueError("incomplete supplementary data")
    yield "# Full benchmark"
    yield ""
    yield "ScrollGT v3 at a two-voxel tolerance. Each pair gives raw / merge-penalized expected run length in voxels. Higher is better. Entries are arithmetic means within one size, scroll and mask-training split, rounded only for display. Event columns are mean counts per cube. A double win requires both scores to exceed the original 26-connected components on the same cube."
    yield ""
    yield "Primary and cross-scroll masks were in the mask model’s training set. Held-out masks were outside it. All annotations are public. The tracer development stages are listed separately in [the case table](scores/comparison.csv)."
    for side in (256,512):
        groups = []
        for n, split, scroll, expected in GROUPS:
            if n == side:
                ids = [k for k,c in cubes.items() if int(c["cc"]["side"]) == side
                       and c["cc"]["split"] == split and k.startswith(scroll.lower()+"_")]
                if len(ids) != expected:
                    raise ValueError(f"wrong case count in {n}, {split}")
                groups.append((scroll+" "+split.replace("_"," "), ids))
        yield ""
        yield f"## {side}³ cubes"
        yield ""
        yield "| Split | n | Method | Raw / penalized ERL | Splits | Merge events | Merged IDs | Coverage | Precision | Double wins |"
        yield "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"
        for name, ids in groups:
            group = [cubes[i] for i in ids]
            for key, label in METHODS.items():
                rows = [q[key] for q in group]
                values = [name,str(len(rows)),label,pair(rows)]
                for m in ("splits","merges","merged_instances","coverage","precision"):
                    prec = 4 if m in ("coverage","precision") else 2
                    values.append(f"{sum(D(row[m]) for row in rows) / len(rows):.{prec}f}")
                values.append(str(wins(group,key,"cc")) if key != "cc" else "–")
                yield "| "+" | ".join(values)+" |"
        yield ""
        yield "### Repair controls"
        yield ""
        yield "The middle two columns are [diagnostic rescoring](REPAIR.md). The end columns use ScrollGT values. Added volume is the total number of inferred voxels divided by total input foreground for that group."
        yield ""
        yield "| Split | Original components | Repair IDs on input | Components on repaired mask | Full Repair | Added volume |"
        yield "|---|---:|---:|---:|---:|---:|"
        for name, ids in groups:
            ab = [ablation[i] for i in ids]
            num = sum(int(cubes[i]["repair"]["added"]) for i in ids)
            den = sum(D(cubes[i]["cc"]["pred_length"]) for i in ids)
            values = [name]+[pair([x[k] for x in ab]) for k in (
                "original_cc","original_repair_ids","repaired_cc","repaired_ids")]+[f"{num/den:.2%}"]
            yield "| "+" | ".join(values)+" |"
        yield ""
        yield "### Ridge review paths"
        yield ""
        yield "These [annotation comparisons](review/GEOMETRY.md) ask whether both endpoints and at least 90% of path samples agree with one reference fiber. Counts pool suggestions within a group. Only the last two columns exclude unmatched suggestions. The two radii are separate from the official ERLs."
        yield ""
        yield "| Split | Radius | Geometry | Longest | All candidates | Geometry in pairs | Span-matched controls |"
        yield "|---|---:|---:|---:|---:|---:|---:|"
        for name, ids in groups:
            sets = [review[i] for i in ids]
            for radius in (2,4):
                k = f"both90_at{radius}"
                values = [name,str(radius)]
                for part in ("geometry","top","all_seeds"):
                    values.append(f'{sum(x[part][k] for x in sets)} / {sum(x[part]["n"] for x in sets)}')
                controls = [x["matched_control"] for x in sets]
                for part in ("selected","control"):
                    values.append(f'{sum(x[k][part] for x in controls)} / {sum(x["matched"] for x in controls)}')
                yield "| "+" | ".join(values)+" |"
        yield ""
        yield "### Individual scorecards"
        yield ""
        yield "| Target | Split | Original components | Loomline | Ridge v2.1 | Repair | Archived v2 |"
        yield "|---|---|---:|---:|---:|---:|---:|"
        for name, ids in groups:
            for i in ids:
                values = [i, name]
                for method in METHODS:
                    row = cubes[i][method]
                    value = f'{D(row[RAW]):.2f} / {D(row[PEN]):.2f}'
                    if method in ("ridge","repair","archive"):
                        value = f"[{value}](scores/{method}/fibers_{i}.json)"
                    values.append(value)
                yield "| "+" | ".join(values)+" |"
    yield ""
    yield "The [CSV](scores/comparison.csv) reports each method, including voxel precision, coverage, number of predicted IDs and added volume. [Review counts](scores/review.json) also include the stronger requirement that every sample match, path spans and the number of large component boxes skipped. [Control results](scores/ablation.json) give per-cube values. [Resource logs](scores/resources.csv) cover prediction in a shared CPU environment, excluding scoring."


if __name__ == "__main__":
    print("\n".join(tables(collect())))
