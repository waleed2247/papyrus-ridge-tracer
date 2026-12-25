"""Replay the fixed review experiment. Access annotations only after making all queues."""
import argparse
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from fit_profiles import INDEX, ROOT, MASK_COLS, prepare, outcomes, parse_nml, verify
from profile_rank import rank, save_queue
from consistent import choose_consistent
from control import control

MODEL = Path(__file__).with_name("profiles.json")


def compare(name, cube, path, data, work):
    model = json.loads(MODEL.read_text())
    original = ET.parse(path).getroot()
    queues = dict(geometry=choose_consistent(original, cube, work / "run", 50),
                  mask=rank(dict(data, X=data["X"][:, :MASK_COLS]), model["mask"], 50),
                  ct=rank(data, model["ct"], 50))
    origin = tuple(json.loads((cube / "meta.json").read_text())["origin_zyx"])
    lengths = {len(v) for v in queues.values()}
    if len(lengths) != 1:
        raise ValueError("unequal review budgets")
    for method, selected in queues.items():
        out = work / f"{method}.nml"
        save_queue(path, selected, out)
        replay = parse_nml(out, origin_zyx=origin)
        if [s.id for s in replay.fibers] != [q["seed"] for q in selected]:
            raise ValueError("round trip changed IDs")
    verify(cube / "skeleton.npz", INDEX[name]["inputs"]["skeleton.npz"])
    scores = outcomes(cube, path, data["seed"])

    def stats(subset):
        ids = [r["seed"] for r in subset]
        return dict(n=len(ids), span=round(sum(r["span_vox"] for r in subset), 3),
                    **{k: sum(scores[s][k] for s in ids) for k in next(iter(scores.values()))})

    report = dict(eligible=len(scores), methods={})
    for method, selected in queues.items():
        report["methods"][method] = dict(ten=stats(selected[:10]), fifty=stats(selected),
                                         matched_ten=control(path, scores, selected[:10]),
                                         order=[r["seed"] for r in selected])
    old = json.loads((ROOT / "scores" / "review.json").read_text())[name]["geometry"]
    if any(report["methods"]["geometry"]["ten"][k] != v for k, v in old.items()):
        raise ValueError("historical geometry result changed")
    return report


def evaluate(name, gt, ct, existing=None):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if existing is not None:
            (work / "run").symlink_to(existing.resolve(), target_is_directory=True)
        cube, path, data = prepare(name, gt, ct, work)
        return compare(name, cube, path, data, work)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path)
    p.add_argument("ct", type=Path)
    p.add_argument("cube", choices=sorted(INDEX) + ["all"])
    args = p.parse_args()
    expected = json.loads((ROOT / "scores" / "profiles.json").read_text())
    for name in (sorted(INDEX) if args.cube == "all" else [args.cube]):
        row = evaluate(name, args.gt, args.ct)
        if row != expected[name]:
            raise ValueError(f"reproduction failed for {name}")
        print(name, "matched all three review orders and counts", flush=True)
