"""Rebuild the review models using only the six public development cubes."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from evaluate import reference, matches, parse_nml, load_fiber_target
from profile_rank import features
from to_nml import export
from check_nml import check

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fetch_ct import load_ct
from reproduce import verify, inspect_output
from trace_mask import trace

INDEX = json.loads((ROOT / "manifest.json").read_text())["cubes"]
DEV = sorted(c for c, item in INDEX.items() if item["archive_stage"] == "development")
MASK_COLS = 6 + 4 * 17


def outcomes(cube, path, eligible):
    gt, mask, meta = load_fiber_target(cube)
    seeds = parse_nml(path, origin_zyx=tuple(meta["origin_zyx"]))
    tree, ids = reference(gt, mask.shape)
    wanted = set(eligible)
    scores = {s.id: matches(tree, ids, s) for s in seeds.fibers if s.id in wanted}
    if set(scores) != wanted:
        raise ValueError("missing seeds")
    return scores


def response(scores, seeds):
    return np.array([(scores[i]["both90_at2"] + scores[i]["both90_at4"]) / 2
                     for i in seeds])


def fit(x, y, penalty=300.):
    """L2-regularized logistic loss, equal weight per eligible path."""
    mean = x.mean(axis=0)
    scale = np.maximum(x.std(axis=0), 1e-5)
    z = (x - mean) / scale

    def objective(b):
        s = z @ b[1:] + b[0]
        residual = expit(s) - y
        value = np.sum(np.logaddexp(0., s) - s * y) + .5 * penalty * (b[1:] @ b[1:])
        return value, np.r_[residual.sum(), z.T @ residual + penalty * b[1:]]

    result = minimize(objective, np.zeros(z.shape[1] + 1), jac=True, method="L-BFGS-B",
                      options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 1000})
    if not result.success:
        raise ValueError(result.message)
    return dict(mean=mean.round(10).tolist(), scale=scale.round(10).tolist(),
                weights=result.x[1:].round(8).tolist(), intercept=round(float(result.x[0]), 8))


def train(samples):
    if sorted(samples) != DEV:
        raise ValueError("use only the six archived development cubes")
    x = np.vstack([samples[c][0] for c in DEV])
    y = np.concatenate([samples[c][1] for c in DEV])
    return dict(development=DEV, seeds=len(y), mask=fit(x[:, :MASK_COLS], y), ct=fit(x, y))


def prepare(name, gt, ct, work):
    cube = gt / "data" / ("fibers_" + name)
    row = INDEX[name]
    for f in ("meta.json", "mask.npz"):
        verify(cube / f, row["inputs"][f])
    run = work / "run"
    if not run.exists():
        trace(cube / "mask.npz", run, "ridge")
    if inspect_output(run, cube / "mask.npz", row["side"], "ridge") != row["outputs"]["ridge"]:
        raise ValueError("incorrect Ridge result")
    path = work / "full.nml"
    export(cube, run, path, "profile-review")
    check(cube, run, path, "profile-review")
    data = features(path, cube, load_ct(ct, name))
    return cube, path, data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("gt", "ct", "output"):
        p.add_argument(k, type=Path)
    args = p.parse_args()
    samples = {}
    for name in DEV:
        with tempfile.TemporaryDirectory() as tmp:
            cube, path, data = prepare(name, args.gt, args.ct, Path(tmp))
            verify(cube / "skeleton.npz", INDEX[name]["inputs"]["skeleton.npz"])
            scores = outcomes(cube, path, data["seed"])
            samples[name] = (data["X"], response(scores, data["seed"]))
    with args.output.open("x") as stream:
        json.dump(train(samples), stream, indent=2, allow_nan=False)
        stream.write("\n")
