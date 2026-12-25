"""Rebuild the strip-level evidence, checked against saved trials."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

import numpy as np

from auto import AUTO_MODES, MODES
from local import flag
from mesh import measure


def write_csv(out, rows):
    with out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def load(folder, kind, inputs):
    rows = []
    modes = MODES if kind == "mesh" else AUTO_MODES
    for path in sorted(folder.glob("s*.json")):
        doc = json.loads(path.read_text())
        cube = doc["name"]
        counts = doc["counts"]
        if (path.stem != cube or len(doc["tasks"]) != counts.get("eligible", 0)
                or sum(counts.values()) % 2):
            raise ValueError(f"invalid counts in {path}")
        inputs.append(dict(start=kind, cube=cube, attempts=sum(counts.values()),
                           **{k: counts.get(k, 0) for k in ("eligible", "no_anchor", "steep",
                              "no_local_plane", "insufficient_reference", "edge_or_no_contrast")},
                           mesh_sha256=doc["mesh_sha256"],
                           result_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        seen = set()
        for t in doc["tasks"]:
            tag = (t["seed"], t["direction"])
            if tag in seen or tag[1] not in (-1, 1) or list(t["metrics"]) != list(modes):
                raise ValueError(f"unexpected key or model in {path}")
            seen.add(tag)
            audit = None
            if kind != "window":
                with np.load(folder / f"{cube}_{tag[0]}_{tag[1]}.npz", allow_pickle=False) as z:
                    heights = z["heights"]
                    truth = (z["target"], z["competing"], z["visible"])
                    if (z["modes"].tolist() != list(modes) or heights.shape != (len(modes), 49)
                            or not np.all(np.abs(np.diff(heights)) <= 2) or np.any(heights[:, 0])
                            or not np.isfinite(z["flat"]).all() or
                            any(t["metrics"][m] != measure(h, *truth) for m, h in zip(modes, heights))):
                        raise ValueError(f"trial mismatch {cube} {tag}")
                    audit = int(flag(heights, modes))
            rows.append(dict(cube=cube, kind=kind, audit=audit, **t))
    return rows


def subset(rows, rank="ct", k=50):
    return [r for r in rows if (r["rank"][rank] or 999) <= k]


def contrasts(rows, arm):
    old, new = ([r["metrics"][m]["jump"] for r in rows] for m in ("ct_only", arm))
    return [len(rows), sum(old), sum(new), sum(a>b for a,b in zip(old,new)),
            sum(a<b for a,b in zip(old,new))]


def trial(row):
    out = dict(study=row["kind"], cube=row["cube"], seed=row["seed"], direction=row["direction"],
               start=row.get("start"), stop=row.get("stop"), component=row["sheet"],
               visible=row["visible"], integer_steps=row["used"], refined_steps=row["refined_used"],
               flag=row["audit"])
    for name in ("ct", "mask", "geometry"):
        out[name+"_rank"] = row["rank"].get(name)
    for m in AUTO_MODES:
        for key in ("run", "wrong", "mae", "end"):
            out[m+"_"+key] = row["metrics"].get(m, {}).get(key)
    return out


def summary(rows, kind, scope):
    modes = MODES if kind == "mesh" else AUTO_MODES
    choices = [("ct", m) for m in modes]
    if kind != "window":
        choices += [("geometry", "integer"), ("mask", "integer")]
    total = contrasts(rows, "ct_only")[1]
    for budget in (10, 50):
        for rank, mode in choices:
            selected = subset(rows, rank, budget)
            n, old, new, saved, caused = contrasts(selected, mode)
            error = [r["metrics"][mode]["mae"] for r in selected]
            yield dict(study=kind, scope=scope, budget=budget, rank=rank, mode=mode,
                       eligible=len(rows), eligible_jumps=total, fits=n,
                       ct_only=old, guided=new, avoided=saved, introduced=caused,
                       union_policy=total-saved+caused, mae=round(mean(error), 5) if n else None)


def markdown(studies, cubes):
    header = ["# Paired strip measurements", "",
              "The same eligible directions are compared within a row. See [the protocol](STRIPS.md), "
              "[all policies](policies.csv), [individual trials](trials.csv) and [exclusions](inputs.csv).",
              "", "## CT-ranked top 50, both directions", "",
              "| Start | Scroll | Fits | CT alone | Straight | Integer | Refined | Avoided | Introduced | Half | Double | Uniform straight | Blend |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def add(*values):
        header.append("| " + " | ".join(map(str, values)) + " |")
    def groups(rows):
        for label in ("3+5", "3", "5", "1"):
            yield label, [r for r in rows if r["cube"][1] in label]
    for kind, rows in studies.items():
        for label, pool in groups(rows):
            q = subset(pool)
            jumps = lambda m: contrasts(q, m)[2]
            n, old, new, a, b = contrasts(q, "refined")
            add(kind, label, n, old, jumps("straight"), jumps("integer"), new, a, b,
                jumps("weak"), jumps("strong"), *(["–", "–"] if kind == "mesh" else
                [jumps("flat"), jumps("blend")]))
    header.extend(["", "## Fixed union of tasks", "",
                   "Use the indicated cue only when the seed is in that queue. Otherwise use CT alone. "
                   "The CT queue uses refined cues. Geometry and mask use integer cues.", "",
                   "| Start | Scroll | Budget | Tasks | CT alone | Geometry | Mask | CT queue |",
                   "|---|---|---:|---:|---:|---:|---:|---:|"])
    for kind in ("mesh", "auto"):
        for label, pool in groups(studies[kind]):
            total = contrasts(pool, "ct_only")[1]
            for k in (10, 50):
                scores = []
                for rank in ("geometry", "mask", "ct"):
                    effect = contrasts(subset(pool, rank, k), "refined" if rank == "ct" else "integer")
                    scores.append(total-effect[-2]+effect[-1])
                add(kind, label, k, len(pool), total, *scores)
    header.extend(["", "## Disagreement as a review flag", "",
                   "CT-ranked first 50. Remaining means unflagged. The flag never chooses a fit.", "",
                   "| Start | Scroll | Flags | Total | New jumps flagged | All new jumps | Remaining CT alone | Remaining refined |",
                   "|---|---|---:|---:|---:|---:|---:|---:|"])
    for kind in ("mesh", "auto"):
        for label, pool in groups(studies[kind]):
            q = subset(pool)
            marked = [r for r in q if r["audit"]]
            remaining = contrasts([r for r in q if not r["audit"]], "refined")
            add(kind, label, len(marked), len(q), contrasts(marked, "refined")[-1],
                contrasts(q, "refined")[-1], *remaining[1:3])
    header.extend(["", "## CT-ranked per cube", "",
                   "Only directions from the first 50 seeds are shown. Zero-fit cubes stay in the table.", "",
                   "| Cube | Mesh fits | Alone → refined | CT start fits | Alone → refined | Window fits | Alone → refined |",
                   "|---|---:|---:|---:|---:|---:|---:|"])
    for n in sorted(cubes):
        vals = []
        for kind, rows in studies.items():
            k, a, b, _, _ = contrasts(subset([r for r in rows if r["cube"] == n]), "refined")
            vals.extend((k, f"{a} → {b}"))
        add(n, *vals)
    return "\n".join(header)+"\n"


def report(mesh, auto, window, out):
    inputs = []
    studies = {k: load(v, k, inputs) for k, v in (("mesh", mesh), ("auto", auto), ("window", window))}
    refs = [{t["cube"]:t["mesh_sha256"] for t in inputs if t["start"] == k} for k in studies]
    if len(refs[0]) != 17 or not refs[0] == refs[1] == refs[2]:
        raise ValueError("need matching sets of 17 mesh inputs")
    policies, trials = [], []
    for kind, rows in studies.items():
        trials.extend(map(trial, rows))
        main = [r for r in rows if r["cube"][1] in "35"]
        weak = ("s3_00994_00494_01994", "s3_03494_01494_00494")
        pools = {"S3+S5": main, "S3+S5_exclude_two": [r for r in main if not r["cube"].startswith(weak)]}
        pools.update({"S"+k: [r for r in rows if r["cube"][1] == k] for k in "351"})
        for scope, pool in pools.items():
            policies.extend(summary(pool, kind, scope))
    out.mkdir()
    write_csv(out/"inputs.csv", inputs)
    write_csv(out/"trials.csv", trials)
    write_csv(out/"policies.csv", policies)
    (out/"MEASUREMENTS.md").write_text(markdown(studies, refs[0]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("mesh", "auto", "window", "out"):
        p.add_argument(key, type=Path)
    report(**vars(p.parse_args()))
