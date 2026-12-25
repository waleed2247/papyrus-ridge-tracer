"""Show the median CT-only change among +X tasks with assessable fiber support."""
import argparse
from fractions import Fraction
from pathlib import Path

import numpy as np

from patch_figure import figure, read


def choose(base, wide):
    """Pair by task and take the lower median of per-task reductions."""
    names = sorted(p.name for p in base.glob("s5_*.npz"))
    if len(names) != 97 or names != sorted(p.name for p in wide.glob("s5_*.npz")):
        raise ValueError("expected 97 matched narrow and wide trials")
    choices = []
    for name in names:
        with np.load(base / name, allow_pickle=False) as a, np.load(wide / name, allow_pickle=False) as b:
            if str(a["axis"]) != "x":
                continue
            for field in ("axis", "cube", "z0", "x0", "winding", "origin_zyx", "modes",
                          "visible", "target", "competitor", "cues"):
                if not np.array_equal(a[field], b[field], equal_nan=(field == "cues")):
                    raise ValueError(f"{field} differs in {name}")
            visible = a["visible"]
            rows = np.where(visible & np.isfinite(a["cues"]))[0]
            if not rows.size:
                continue
            i = a["modes"].tolist().index("ct_only")
            diff = int(a["wrong"][i].sum()) - int(b["wrong"][i].sum())
            choices.append((Fraction(diff, int(visible.sum())), name, int(rows[(rows.size-1)//2])))
    if len(choices) != 41:
        raise ValueError(f"expected 41 +X trials with assessable cues, got {len(choices)}")
    return sorted(choices)[(len(choices)-1)//2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "wide", "ct", "out"):
        parser.add_argument("--"+key, required=True, type=Path)
    args = parser.parse_args()
    change, name, row = choose(args.base, args.wide)
    print(name, "CT hit rate reduction in points", float(100*change), "tile row", row)
    a, b = read(args.base / name), read(args.wide / name)
    ct, ridge = [a["modes"].tolist().index(k) for k in ("ct_only", "refined")]
    for field in ("heights", "flat", "wrong"):
        a[field] = np.stack([a[field][ct], b[field][ct], b[field][ridge]])
    labels = ("Narrow CT", "Wide CT", "Wide CT + Ridge offsets")
    a["modes"] = np.array(labels)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    figure(a, args.ct, args.out, methods=labels, labels=labels, row=row,
           title="A wider CT neighborhood keeps the fit closer on this patch")


if __name__ == "__main__":
    main()
