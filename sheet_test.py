"""Synthetic layer-tracking benchmark. Run from the Papyrus Ridge repository root."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import itertools
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, maximum_flow

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "review"), str(ROOT / "portable")]
from ridge2.trace_v2 import trace_v2
from to_nml import export
from check_nml import check
from consistent import choose_consistent
from profile_rank import rank, features

N = 144
X = np.arange(8, 137, 2)
Y = np.arange(8, 136, 8)
Z = np.arange(48, 97)
BUDGETS = (3, 6)
MODEL = ROOT / "review/profiles.json"
G = np.random.default_rng
LX, LY, STRENGTH = 15, 4, 45


def phantom(seed, fold, contrast, bad):
    """Generate independent image channels on two curved sheet surfaces in ZYX."""
    rng = G(seed)
    y, x = np.ogrid[:N, :N]
    phase, skew = rng.uniform(-np.pi, np.pi, 2)
    h = 72 + 3*np.cos(.046*x+phase) + 2.8*np.sin(.055*y+skew)
    h += 1.5*np.sin(.08*x - .055*y + skew)
    left = 43 + 6*np.sin(.05*y + phase)
    right = 102 + 6*np.cos(.06*y + skew)
    gap = np.full((N, N), 12.)
    if fold:
        gap -= 7*np.exp(-((x-left)/9)**2) + 7*np.exp(-((x-right)/9)**2)
    orientation = rng.choice([-1, 1])
    target, neighbor = h + orientation*gap/2, h - orientation*gap/2
    window = .5*(np.tanh((x-left)/5) - np.tanh((x-right)/5))

    # Equal fiber-like ridges on both sheets. The wrong joins are segmentation
    # artifacts only. Their construction does not change the intensity image.
    strips = np.max(np.exp(-.5*((y[..., None]-Y)/1.55)**2), axis=-1)
    texture = ndimage.gaussian_filter(rng.normal(size=(2, N, N)), (0, 6, 8))
    texture *= 9 / np.std(texture, axis=(1, 2), keepdims=True)
    amplitude = [90 + 23*strips + texture[0] - contrast*window,
                 68 + 23*strips + texture[1] + contrast*window]
    ct = rng.normal(40, 8, size=(N, N, N)).astype('f4')
    z = np.arange(N)[:, None, None]
    for sheet, amp in zip((target, neighbor), amplitude):
        ct += np.exp(-.5*((z-sheet)/1.55)**2)*amp
    ct = np.clip(np.rint(ct), 0, 255).astype('u1')

    # Four of sixteen mask traces start on the neighboring layer. Among each
    # origin group the same fraction switches layers and then returns.
    order = rng.permutation(len(Y))
    opposite = np.isin(np.arange(len(Y)), order[:4])
    swaps = np.isin(np.arange(len(Y)), np.r_[order[:int(4*bad)], order[4:4+int(12*bad)]])
    mask = np.zeros_like(ct, bool)
    for j, lane in enumerate(Y):
        fraction = swaps[j] * window[lane]
        if opposite[j]:
            fraction = 1 - fraction
        center = target[lane] + (neighbor[lane] - target[lane])*fraction
        offset = rng.uniform(-.60, .60) + .34*np.sin(.12*x + rng.uniform(0, 6.28))
        radius = rng.uniform(2.15, 2.85) + .2*np.cos(.19*x + rng.uniform(0, 6.28))
        section = (z-center-offset)**2 + np.arange(-3, 4)[None, :, None]**2
        mask[:, lane-3:lane+4, :] = (section <= radius**2) & (x >= 4) & (x < N-4)
    ground = [a[np.ix_(Y, X)] for a in (target, neighbor)]
    start = np.rint(ground[0][:, 0]).astype(int)
    return ct, mask, start, ground


def queues(ct, mask, folder):
    """Use the shipped extractor, NML checks and frozen rankings."""
    work = Path(folder)
    shape = mask.shape
    dataset = "SYNTHETIC"
    info = dict(cube=f"s0_0_0_0_{N}", origin_zyx=[0]*3, shape=list(shape), voxel_size_um=7.91)
    (work / "meta.json").write_text(json.dumps(info))
    labels, unknown = trace_v2(mask)
    np.save(work / "labels.npy", labels)
    for name, volume in [("mask", mask), ("unresolved", unknown)]:
        np.savez(work / (name+".npz"), shape=shape, packed=np.packbits(volume))
    path = work / "full.nml"
    export(work, work, path, dataset)
    check(work, work, path, dataset)
    tree = ET.parse(path).getroot()
    paths = {int(t.get("id")): np.array([[int(n.get(k)) for k in "zyx"]
             for n in t.findall("nodes/node")]) for t in tree.findall("thing")}
    model = json.loads(MODEL.read_text())
    geo = choose_consistent(tree, work, work, count=max(BUDGETS))
    orders = dict(geometry=geo)
    for key, volume in [("mask", None), ("ct", ct)]:
        orders[key] = rank(features(path, work, volume), model[key], count=max(BUDGETS))
    return paths, {key:[item["seed"] for item in items] for key, items in orders.items()}


def solve(reward, start, lx=LX, ly=LY):
    """Exact discrete L1-TV surface by minimum s-t cut over ordered depth labels."""
    # reward axes Y,X,Z. start is zero-based depth relative to the domain.
    ny, nx, nz = reward.shape
    if not np.all((0 <= start) & (start < nz)):
        raise ValueError("start outside domain")
    r = np.rint(reward).astype(np.int64)
    # This penalty exceeds the maximum cost of fixing one boundary variable.
    r[:, 0] = 0
    r[np.arange(ny), 0, start] = (2*ly + lx)*(nz-1) + 1
    delta = -np.diff(r, axis=2)
    idx = np.arange(delta.size).reshape(delta.shape)
    s, t = idx.size, idx.size+1
    # An infinite capacity greater than the sum of all finite capacities.
    cap = int(np.abs(delta).sum() + 2*(lx+ly)*idx.size + 1)
    if cap > np.iinfo(np.int32).max:
        raise ValueError("cut capacity limit")
    a, b, c = [], [], []

    def arc(i, j, w):
        p, q, v = np.broadcast_arrays(i, j, w)
        a.append(p.ravel())
        b.append(q.ravel())
        c.append(v.ravel())

    arc(idx[:, :, 1:], idx[:, :, :-1], cap)
    for u, v, weight in [(idx[:, 1:], idx[:, :-1], lx), (idx[1:], idx[:-1], ly)]:
        arc(u, v, weight)
        arc(v, u, weight)
    arc(idx[delta>0], t, delta[delta>0])
    arc(s, idx[delta<0], -delta[delta<0])
    net = coo_matrix((np.concatenate(c), (np.concatenate(a), np.concatenate(b))),
                     shape=(t+1, t+1)).tocsr()
    flow = maximum_flow(net, s, t)
    residual = net - flow.flow
    residual.eliminate_zeros()
    source = np.zeros(t+1, bool)
    source[breadth_first_order(residual, s, directed=True, return_predecessors=False)] = True
    thresholds = source[idx]
    if source[t] or np.any(thresholds[:, :, 1:] & ~thresholds[:, :, :-1]):
        raise ValueError("invalid minimum cut")
    result = thresholds.sum(axis=2)
    penalty = lx*np.abs(np.diff(result, axis=1)).sum() + ly*np.abs(np.diff(result, axis=0)).sum()
    value = np.take_along_axis(r, result[..., None], axis=2).sum()
    offset = r[:, :, 0].sum() - delta[delta<0].sum()
    if not np.array_equal(result[:, 0], start) or penalty - value + offset != flow.flow_value:
        raise ValueError("surface objective does not match cut")
    return result


def cue(paths, ids, start, reward, control):
    """Keep only paths registered to the supplied starting boundary, without refill."""
    bonus = np.zeros_like(reward)
    accepted = []
    for ident in ids:
        p = paths[ident]
        z, y, x = p.T
        j = int(np.argmin(abs(Y-y.mean())))
        if (x[0] > X[0] or x[-1] < X[0] or np.any(np.diff(x) <= 0)
                or abs(np.interp(X[0], x, z) - start[j]) > 4):
            continue
        accepted.append(ident)
        valid = X <= x[-1]
        path = np.interp(X[valid], x, z)
        if control == "shift":
            shifted = (j+len(Y)//2) % len(Y)
            path += start[shifted] - start[j]
            j = shifted
        if control == "swap":
            # Adversarial cue in the strongest other CT ridge at each column.
            other = np.where(abs(path[:, None] - Z) >= 5, reward[j, valid], -np.inf)
            path = Z[np.argmax(other, axis=1)]
        bonus[j, valid] += STRENGTH*np.exp(-.5*((path[:, None] - Z)/2)**2)
    return bonus, accepted


def assess(estimate, ground):
    depth = Z[estimate]
    distance = abs(depth - ground[0])
    wrong = distance > abs(depth - ground[1])
    # A sustained excursion is >=5 consecutive mesh vertices, spanning 8 voxels.
    run = np.lib.stride_tricks.sliding_window_view(wrong, 5, axis=1).all(axis=-1)
    return dict(wrong=int(wrong.sum()), vertices=int(wrong.size),
                sustained_rows=int(run.any(axis=1).sum()), rows=len(Y),
                mae=round(float(distance.mean()), 6))


def experiment(case):
    seed, fold, contrast, bad = case
    ct, mask, start, ground = phantom(*case)
    with tempfile.TemporaryDirectory() as folder:
        paths, orders = queues(ct, mask, folder)
    # Sample intensity along the mesh grid, averaging the central and two
    # neighboring y positions. Each cue adds the same soft depth reward.
    reward = np.mean([ct[np.ix_(Z, Y+dy, X)].transpose(1, 2, 0) for dy in (-1, 0, 1)], axis=0)
    result = dict(seed=seed, fold=fold, contrast=contrast, bad=bad, orders=orders,
                  unassisted=assess(solve(reward, start-Z[0]), ground), budgets={})
    for k in BUDGETS:
        outcomes = {}
        for key in ["geometry", "mask", "ct", "shift", "swap"]:
            selected = orders.get(key, orders["ct"])[:k]
            bonus, used = cue(paths, selected, start, reward, key)
            stat = assess(solve(reward + bonus, start-Z[0]), ground)
            outcomes[key] = dict(selected=len(selected), used=used, **stat)
        result["budgets"][str(k)] = outcomes
    return result


def cases():
    return list(itertools.product(range(6101, 6107), (False, True), (0, 12, 18), (.25, .50)))


def check_solver():
    """Verify the actual solver against exhaustive search, including boundary clamps."""
    rng = G(169)
    choices = np.array(list(itertools.product(range(3), repeat=4)))
    for _ in range(30):
        reward = rng.integers(-10, 11, (2, 3, 3))
        start = rng.integers(0, 3, 2)
        result = solve(reward, start, 4, 2)

        def score(d):
            return (np.take_along_axis(reward, d[..., None], axis=2).sum()
                    - 4*np.abs(np.diff(d, axis=1)).sum() - 2*np.abs(np.diff(d, axis=0)).sum())

        opt = max(score(np.column_stack([start, p.reshape(2, 2)])) for p in choices)
        if score(result) != opt or not np.array_equal(result[:, 0], start):
            raise ValueError("minimum cut disagrees with exhaustive enumeration")


def main(out, workers):
    check_solver()
    out.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, row in enumerate(pool.map(experiment, cases())):
            (out / f"{i:03d}.json").write_text(json.dumps(row, indent=2, allow_nan=False)+"\n")
            print("completed", i + 1, "of", len(cases()), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=1, choices=(1, 2))
    main(**vars(parser.parse_args()))
