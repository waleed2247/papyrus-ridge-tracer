"""Secondary comparison of the same ranked paths with and without recentering."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import tempfile

from priority import select, INDEX
from center_inputs import verify, ROOT
from evaluate import matches, reference, load_fiber_target


def assess(name, gt, ct, nml_dir=None):
    with tempfile.TemporaryDirectory() as tmp:
        cube, seeds, options, selected = select(name, gt, ct, Path(tmp), 50, nml_dir)
    previous = json.loads((ROOT / "scores" / "profiles.json").read_text())[name]["methods"]["ct"]
    if [s["seed"] for s in selected] != previous["order"]:
        raise ValueError("CT ranking changed")
    verify(cube / "skeleton.npz", INDEX[name]["inputs"]["skeleton.npz"])
    skeleton, mask, _ = load_fiber_target(cube)
    tree, ids = reference(skeleton, mask.shape)
    by_id = {f.id: f for f in seeds.fibers}
    before, after = [], []
    for item in selected:
        k = item["seed"]
        seed = by_id[k]
        before.append(matches(tree, ids, seed))
        after.append(matches(tree, ids, replace(seed, coords=options[k]["combined"])))
    report = {}
    for tag, count in [("ten", 10), ("fifty", 50)]:
        result = dict(n=len(before[:count]))
        for key in before[0]:
            pairs = [(a[key], b[key]) for a, b in zip(before[:count], after[:count])]
            if sum(u for u, _ in pairs) != previous[tag][key]:
                raise ValueError("unexpected baseline")
            result[key] = dict(count=sum(v for _, v in pairs), gained=pairs.count((0, 1)),
                               lost=pairs.count((1, 0)))
        report[tag] = result
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path)
    p.add_argument("ct", type=Path)
    p.add_argument("cube", choices=sorted(INDEX) + ["all"])
    p.add_argument("--nml-dir", type=Path)
    args = p.parse_args()
    expected = json.loads((ROOT / "scores" / "priority.json").read_text())
    for name in (sorted(INDEX) if args.cube == "all" else [args.cube]):
        if assess(name, args.gt, args.ct, args.nml_dir) != expected[name]:
            raise ValueError(f"reproduction failed for {name}")
        print(name, "matched original ranking and subvoxel counts", flush=True)
