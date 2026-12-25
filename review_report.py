"""Summarize the post hoc simulation using only its scores and pinned Guarded cards."""
import argparse
import csv
from decimal import Decimal as D
import hashlib
import json
import operator
from pathlib import Path

NAMES = {
    "no_bridges": "No bridges", "first10": "Approve first ten",
    "reviewed10": "Filter first ten", "matched": "Approve first k",
    "all": "Approve all", "reviewed_all": "Filter all",
}
RAW, PEN = "erl", "erl_merge_penalized"
TOTALS = ("shown", "approved", "added", "splits", "merges", "merged_instances")
METRICS = (RAW, PEN, "coverage", "precision")


def load(folder, scores):
    logs = json.loads((scores / "guarded.json").read_text())
    expected = {k for k in logs if k.endswith("_256")}
    if len(expected) != 10 or expected != {p.stem for p in folder.glob("*.json")}:
        raise ValueError("expected ten public 256 cubes")
    rows = []
    for cube in sorted(expected):
        record = json.loads((folder / (cube + ".json")).read_text())
        log = logs[cube]
        raw = (scores / "guarded" / ("fibers_" + cube + ".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != log["card_sha256"]:
            raise ValueError("Guarded card mismatch")
        card = json.loads(raw)
        n = record["eligible"]
        first, approved = record["first"], record["approved_indices"]
        if (record["cube"] != cube or n != log["decisions"]["accept"]
                or len(first) != min(10, n) or sorted(set(first)) != first
                or sorted(set(approved)) != approved or len(approved) > n
                or record["split"] != card["split"] or card["target"] != "fibers_" + cube):
            raise ValueError(f"mismatched queue or card for {cube}")
        methods = record["scores"]
        methods["all"] = dict(approved=n, added=log["added"], **card["metrics"])
        k = len(set(first) & set(approved))
        filters = [0, len(first), k, k, n, len(approved)]
        shown = [0, len(first), len(first), len(first), n, n]
        for key, accepted, count in zip(NAMES, filters, shown):
            m = methods[key]
            if (m["approved"] != accepted or m["scoring_version"] != 3 or m["tolerance"] != 2
                    or m["pred_length"] - m["added"] != methods["no_bridges"]["pred_length"]):
                raise ValueError(f"inconsistent simulation at {cube} {key}")
            m["shown"] = count
        if n <= 10 and (methods["all"] != methods["first10"]
                        or methods["reviewed_all"] != methods["reviewed10"]):
            raise ValueError("overlapping queues gave different scores")
        if (set(first[:k]) == set(first) & set(approved)
                and methods["matched"] != methods["reviewed10"]):
            raise ValueError("identical approvals gave different scores")
        rows.append((cube, record["split"], methods))
    return rows


def table(headers, entries):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in entries:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def measures(rows, key):
    methods = [r[2][key] for r in rows]
    result = {k: sum(m[k] for m in methods) for k in TOTALS}
    for k in METRICS:
        result[k] = sum(D(str(m[k])) for m in methods) / len(methods)
    return result


def totals(rows):
    for key, name in NAMES.items():
        m = measures(rows, key)
        yield [name, m["shown"], m["approved"], m["added"],
               f'{m[RAW]:.3f} / {m[PEN]:.3f}', m["splits"], m["merges"], m["merged_instances"],
               f'{m["coverage"]:.5f}', f'{m["precision"]:.5f}']


def contrasts(rows):
    for left, right in (("reviewed10", "first10"), ("reviewed10", "matched"),
                        ("reviewed10", "no_bridges"),
                        ("first10", "no_bridges"), ("reviewed_all", "all"),
                        ("reviewed_all", "no_bridges"), ("all", "no_bridges")):
        a, b = measures(rows, left), measures(rows, right)
        counts = []
        for k in (RAW, PEN):
            pairs = [(m[left][k], m[right][k]) for _, _, m in rows]
            counts.append(" / ".join(str(sum(test(p, q) for p, q in pairs))
                                     for test in (operator.gt, operator.eq, operator.lt)))
        yield [NAMES[left] + " − " + NAMES[right], f"{a[RAW]-b[RAW]:+.3f}", counts[0],
               f"{a[PEN]-b[PEN]:+.3f}", counts[1], a["merges"] - b["merges"],
               a["splits"] - b["splits"], a["added"] - b["added"]]


def by_cube(rows):
    for cube, split, m in rows:
        def fraction(key):
            return str(m[key]["approved"]) + "/" + str(m[key]["shown"])
        pairs = [f'{m[key][RAW]:.2f} / {m[key][PEN]:.2f}' for key in NAMES]
        yield [cube, split, fraction("reviewed10"), fraction("reviewed_all"), *pairs]


def report(rows):
    print("# Bridge review simulation on ten public 256³ cubes\n")
    print("This exploratory study gives a simulated reviewer access to the very annotations used "
          "for scoring. It measures the effect of a particular decision rule with privileged "
          "information. It cannot estimate human performance, the maximum possible score, or the "
          "performance of a deployable predictor. **Exclude simulated selections from leaderboards.**\n")
    print("Both ERLs are in voxels, raw / merge-penalized, under ScrollGT scoring version 3 with a "
          "two-voxel tolerance. Queue sizes and voxel and event counts are totals. ERL, coverage and "
          "precision are unweighted means of the published-precision per-cube metrics.\n")
    filtered = measures(rows, "reviewed10")
    full = measures(rows, "first10")
    matched = measures(rows, "matched")
    print("## What changed\n")
    print(f"The annotation rule approved {filtered['approved']} of {full['shown']} candidates. "
          f"Compared with approving the entire short queue, it added "
          f"{1-filtered['added']/full['added']:.1%} fewer voxels. Mean penalized ERL changed by "
          f"{filtered[PEN]-full[PEN]:+.3f} voxels. When the control approved the same number of "
          f"links per cube, that difference shrank to {filtered[PEN]-matched[PEN]:+.3f} voxels. "
          f"Against this matched control, the filter changed mean raw ERL by "
          f"{filtered[RAW]-matched[RAW]:+.3f} voxels, avoiding {matched['splits']-filtered['splits']} "
          f"splits while adding {filtered['added']-matched['added']:,} more voxels. "
          "The comparison gives little evidence that this filter consistently improves "
          "penalized ERL beyond the effect of accepting fewer candidates.\n")
    print("## Same queue, different decisions\n")
    print("The first contrast compares the same first ten eligible candidates per cube, or fewer "
          "if the queue ends. Approve first k uses the same approval count as the simulated "
          "filter on each cube, taking candidates in their original order. Counts show cubes "
          "higher / tied / lower. The all-candidate control "
          "comes from the Guarded scorecards.\n")
    table(["Contrast", "Δ raw", "Raw counts", "Δ penalized", "Penalized counts",
           "Δ merges", "Δ splits", "Δ voxels"], contrasts(rows))
    headers = ["Policy", "Offered", "Approved", "Added voxels", "Raw / penalized", "Splits",
               "Merges", "Merged IDs", "Coverage", "Precision"]
    print("## All ten cubes\n")
    table(headers, totals(rows))
    print("## Individual cubes\n")
    print("The two fractions are simulated approvals / candidates offered for each queue length.\n")
    table(["Cube", "Split", "First ten", "Full queue", *NAMES.values()], by_cube(rows))
    for split in ("primary", "cross_scroll", "held_out"):
        subset = [r for r in rows if r[1] == split]
        print(f"## {split.replace('_', ' ').capitalize()} ({len(subset)} cubes)\n")
        table(headers, totals(subset))
    print("""## Design and limitations

1. Start with all ten public ScrollGT 256³ cubes, five each from Scrolls 1 and 5. Six informed Guarded development. The split labels describe exposure of the reference mask model. The annotation data were public throughout.
2. For each cube, run `bridge_review.propose` once on its binary mask. Freeze the labels after thin-contact splitting and uninterrupted ridge unions. This is the no-bridge baseline. Keep only the Guarded candidates in their original order. Never rematch or rerank after a rejection.
3. Compare approving every one of the first ten candidates against filtering those **same** candidates. Two queues end at nine, giving 98 decisions. The exploratory full-queue comparison includes all 249 candidates.
4. For the simulated filter, draw a straight segment between each pair of tips. Use `review/evaluate.py` to sample that segment including its endpoints and the scoreable reference traces at intervals of at most one voxel. For each sample, query the nearest reference sample. Ties between different fibers within 1e-9 voxel count as unsupported. Require both endpoints and at least 90% of samples to match the same fiber within four voxels. This is a centerline test. It does not account for tube walls or transitive merges.
5. Apply each selection independently to the frozen labels with `bridge_review.apply_links`. Preserve the original priority order. Score the resulting labels with the pinned ScrollGT Python API, including all voxels from each accepted tube. The two-voxel scoring tolerance differs from the four-voxel review threshold. Report deltas between rounded per-cube scorecard values.

We added the matched-count control after inspecting initial Scroll 1 results. It uses the annotation-derived acceptance count per cube, so it also has privileged information. It controls the number of accepted candidates, leaving the identity of the approved links and the number of inferred voxels free to differ. Aggregates describe these ten cubes, which are clustered within two scrolls. A real review study would require independent, blinded decisions without reference overlays.

## Reproduce

Use the checkout and environment in [REPRODUCE.md](REPRODUCE.md). Set `GT` to the pinned ScrollGT checkout, then run these commands from the repository root with a fresh output directory. No CT or GPU is required. The simulation stores decision indices and metrics only.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python simulate_review.py "$GT" simulation-runs
python review_report.py simulation-runs --csv ../review-results.csv > ../review-summary.md
diff -u SIMULATION.md ../review-summary.md
diff -u simulation.csv ../review-results.csv
```""")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--scores", type=Path, default=Path("scores"))
    p.add_argument("--csv", type=Path)
    args = p.parse_args()
    rows = load(args.folder, args.scores)
    if args.csv:
        with args.csv.open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            keys = TOTALS + METRICS
            writer.writerow(["cube", "split", "policy", *keys])
            for cube, split, m in rows:
                for key in NAMES:
                    writer.writerow([cube, split, key, *(m[key][k] for k in keys)])
    report(rows)
