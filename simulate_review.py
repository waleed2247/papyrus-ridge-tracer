"""Post hoc annotation-informed simulation. Never submit these as predictions."""
import argparse
import gc
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "review")]
from bridge_review import apply_links, propose
from reproduce import verify
from repair import load_mask


def supported(tree, ids, line):
    from evaluate import matches
    # The continuous straight line, not the staircase of rounded tube centers.
    path = SimpleNamespace(coords=line[[0, -1]].astype(float), edges=np.array([[0, 1]]))
    return bool(matches(tree, ids, path)["both90_at4"])


def simulate(gt, cube, record):
    from evaluate import reference
    from scrollgt.fibers.eval_trace import score_tracing
    from scrollgt.fibers.target import load_fiber_target

    target = gt / "data" / ("fibers_" + cube)
    verify(target / "mask.npz", record["inputs"]["mask.npz"])
    mask = load_mask(target / "mask.npz")
    labels, options = propose(mask)
    if sorted(options) != list(options) or not np.array_equal(labels > 0, mask):
        raise ValueError("unexpected queue or base foreground")
    labels.flags.writeable = False
    first = list(options)[:10]
    # Access annotations only after freezing the proposal order and endpoints.
    for filename, sha in record["inputs"].items():
        verify(target / filename, sha)
    skel, original, meta = load_fiber_target(target)
    if not np.array_equal(original, mask) or meta["tolerance"] != 2 or mask.shape != (256,)*3:
        raise ValueError("incompatible target")
    tree, ids = reference(skel, mask.shape)
    approved = {i for i, line in options.items() if supported(tree, ids, line)}
    del tree, ids, original
    choices = dict(no_bridges=set(), first10=set(first), reviewed10=approved.intersection(first),
                   reviewed_all=approved)
    # Post hoc control with the same per-cube acceptance count as reviewed10.
    choices["matched"] = set(first[:len(choices["reviewed10"])])
    print(cube, len(options), len(first), len(choices["reviewed10"]), len(approved), flush=True)
    results = {}
    for name, chosen in choices.items():
        if chosen:
            pred, extra = apply_links(labels, options, chosen)
            if (extra & mask).any() or not np.array_equal(pred > 0, mask | extra):
                raise ValueError("unexpected changed foreground")
            added = int(extra.sum())
            del extra
        else:
            pred, added = labels, 0
        metrics = score_tracing(skel, pred, tolerance=2.).as_row()
        del pred
        print(name, metrics["erl"], metrics["erl_merge_penalized"], metrics["merges"], flush=True)
        results[name] = dict(approved=len(chosen), added=added, **metrics)
    return dict(cube=cube, split=record["split"], eligible=len(options), first=first,
                approved_indices=sorted(approved), scores=results)


def main(gt, out):
    manifest = json.loads((ROOT / "manifest.json").read_text())
    for filename, sha in manifest["scorer"].items():
        verify(gt / filename, sha)
    sys.path.insert(0, str(gt / "src"))
    cubes = {c:r for c,r in manifest["cubes"].items() if r["side"] == 256}
    if len(cubes) != 10:
        raise ValueError("expected the ten public 256 cubes")
    out.mkdir(exist_ok=False, parents=True)
    for cube, info in cubes.items():
        row = simulate(gt, cube, info)
        (out / (cube + ".json")).write_text(json.dumps(row, indent=2) + "\n")
        gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gt", type=Path)
    parser.add_argument("out", type=Path)
    main(**vars(parser.parse_args()))
