"""Inspect guarded bridge proposals on CT and rebuild labels from explicit selections."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.ndimage import map_coordinates

from fetch_ct import fetch_ct, load_ct, CUBES
from reproduce import digest, verify

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "portable"))
from guarded import decision
from repair import coalesce, match_tips, tracks, load_mask, split_contacts

INDEX = json.loads((ROOT / "manifest.json").read_text())["cubes"]


def propose(mask):
    """Split contacts and reunite uninterrupted tracks, before drawing bridges."""
    if (mask.ndim != 3 or mask.dtype != bool or min(mask.shape) < 1 or max(mask.shape) > 512):
        raise ValueError("expected a binary 3D mask up to 512 per axis")
    points, chain = tracks(mask)
    labels = split_contacts(mask)
    if not len(points):
        return labels, {}
    order = np.argsort(chain, kind="stable")
    points, chain = points[order], chain[order]
    path = labels[tuple(points.T)]
    same = chain[1:] == chain[:-1]
    labels = coalesce(labels, path[:-1][same], path[1:][same])
    lines = match_tips(np.split(points, np.flatnonzero(~same) + 1))
    return labels, {i: line for i, line in enumerate(lines) if decision(labels, line) == "accept"}


OFFSETS = np.mgrid[-2:3, -2:3, -2:3].reshape(3, -1).T
OFFSETS = OFFSETS[(OFFSETS ** 2).sum(1) <= 2.5 ** 2]


def tube_pixels(line, labels):
    vox = (line[:, None] + OFFSETS).reshape(-1, 3)
    vox = vox[np.all((vox >= 0) & (vox < labels.shape), axis=1)]
    return vox[labels[tuple(vox.T)] == 0]


def apply_links(labels, options, chosen):
    """Preserve proposal order and leave the source array unchanged."""
    if not set(chosen) <= options.keys():
        raise ValueError("unknown proposal")
    lines = [line for i, line in options.items() if i in chosen]
    if not lines:
        return labels.copy(), np.zeros(labels.shape, bool)
    start = labels[tuple(np.array([line[0] for line in lines]).T)]
    end = labels[tuple(np.array([line[-1] for line in lines]).T)]
    result = coalesce(labels, start, end)
    for line in lines:
        result[tuple(tube_pixels(line, result).T)] = result[tuple(line[0])]
    return result, (result > 0) & (labels == 0)


def describe(line, labels, ct):
    """Two perpendicular views containing the proposed axis, plus parallel cuts."""
    a, b = line[[0, -1]]
    length = np.linalg.norm(b - a)
    if length == 0:
        raise ValueError("zero length bridge")
    axis = (b - a) / length
    u = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    layer, row, col = np.mgrid[-6:7, -18:19, -32:33][..., None]
    center = (a + b) * .5 + axis * col
    grid = np.stack([center + row*u + layer*v, center + row*v - layer*u])
    coords = np.moveaxis(grid, -1, 0)
    intensity = map_coordinates(ct, coords, order=1, output=np.float32, prefilter=False)
    ids = map_coordinates(labels, coords, order=0, cval=-1, prefilter=False)
    lo, hi = np.percentile(intensity[ids >= 0], [1, 99])
    if not np.isfinite(intensity).all() or not hi > lo:
        raise ValueError("need finite local CT contrast")
    gray = np.rint(255 * np.clip((intensity - lo) / (hi - lo), 0., 1.)).astype(np.uint8)
    start, end = int(labels[tuple(a)]), int(labels[tuple(b)])
    state = np.select([ids < 0, ids == start, ids == end, ids > 0], [5, 1, 2, 3], 0).astype(np.uint8)
    pixels = np.unique(tube_pixels(line, labels), axis=0)
    if len(pixels):
        # map_coordinates rounds halfway upwards, unlike round-to-even.
        nearest = np.floor(grid[state == 0] + .5).astype(np.int64)
        state[state == 0] = 4 * np.isin(np.ravel_multi_index(nearest.T, labels.shape),
                                        np.ravel_multi_index(pixels.T, labels.shape))

    def encoded(x):
        return base64.b64encode(x.tobytes()).decode("ascii")

    return dict(gray=encoded(gray), state=encoded(state), length=float(length),
                left=start, right=end, count=len(pixels), window=[float(lo), float(hi)],
                u=u.tolist(), v=v.tolist())


def signature(maskfile, labels, options, frame, count):
    return dict(version=1, frame=frame, mask=digest(maskfile),
                base=hashlib.sha256(np.ascontiguousarray(labels)).hexdigest(),
                total=len(options), proposals=[
                    dict(id=i, points=options[i][[0, -1]].tolist()) for i in list(options)[:count]])


def key(record):
    payload = json.dumps(record, sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(payload).hexdigest()


def render(project, ct, frame, count):
    if type(count) != int or not 1 <= count <= 100:
        raise ValueError("select between one and 100 proposals")
    path = project / "source.npz"
    mask = load_mask(path)
    if (not frame["name"].strip() or not np.isfinite(frame["spacing"]) or frame["spacing"] <= 0
            or len(frame["origin"]) != 3 or not all(type(i) is int for i in frame["origin"])
            or ct.shape != mask.shape or ct.dtype.kind not in "iuf" or not ct.flags.c_contiguous
            or not all(np.isfinite(s).all() for s in ct)):
        raise ValueError("verify frame and finite aligned ZYX intensities")
    labels, options = propose(mask)
    if not options:
        raise ValueError("no eligible bridge in this crop")
    frame = dict(frame, pixels=hashlib.sha256(ct).hexdigest(), dtype=ct.dtype.str)
    record = signature(path, labels, options, frame, count)
    views = [describe(options[p["id"]], labels, ct) for p in record["proposals"]]
    data = json.dumps(dict(record=record, batch=key(record), views=views), allow_nan=False)
    template = (ROOT / "review" / "bridge_view.html").read_text()
    (project / "index.html").write_text(template.replace("/*DATA*/null", data.replace("<", "\\u003c")),
                                        encoding="utf-8")
    (project / "review.json").write_text(json.dumps(record, indent=2) + "\n")


def decode(record, response):
    if response.get("batch") != key(record):
        raise ValueError("decisions are from a different review")
    rows = response.get("decisions")
    if (not isinstance(rows, list) or len(rows) != len(record["proposals"])
            or not all(type(r.get("id")) is int and r["id"] == p["id"] and
                       r.get("choice") in ("skip", "accept", "reject", "unsure")
                       for p, r in zip(record["proposals"], rows))):
        raise ValueError("invalid or reordered decisions")
    return {r["id"] for r in rows if r["choice"] == "accept"}


def rebuild(project, decisions, dest):
    record = json.loads((project / "review.json").read_text())
    response = json.loads(decisions.read_text())
    chosen = decode(record, response)
    source = project / "source.npz"
    verify(source, record["mask"])
    mask = load_mask(source)
    labels, options = propose(mask)
    if signature(source, labels, options, record["frame"], len(record["proposals"])) != record:
        raise ValueError("the proposal set or initial labels changed")
    result, added = apply_links(labels, options, chosen)
    if not np.array_equal(result > 0, mask | added) or (added & mask).any():
        raise ValueError("invalid inferred foreground")
    # A transitive union can silently defeat a direct rejection.
    for row in response["decisions"]:
        if row["choice"] == "reject":
            line = options[row["id"]]
            if result[tuple(line[0])] == result[tuple(line[-1])]:
                raise ValueError(f"accepted links indirectly connect rejected pair {row['id']}")
    np.save(dest / "labels.npy", result, allow_pickle=False)
    np.savez_compressed(dest / "added.npz", shape=added.shape, packed=np.packbits(added))
    audit = dict(review=record, response=response, labels=digest(dest / "labels.npy"),
                 accepted=sorted(chosen), added_voxels=int(added.sum()))
    (dest / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")


def example(cube, gt, cache, out, count):
    from shutil import copyfile
    import urllib.request
    import time

    target = out / "source.npz"
    if gt:
        copyfile(gt / "data" / ("fibers_" + cube) / "mask.npz", target)
    else:
        ref = json.loads((ROOT / "manifest.json").read_text())["scrollgt"]
        url = f"https://raw.githubusercontent.com/jonmarrs/scrollgt/{ref}/data/fibers_{cube}/mask.npz"
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=60) as f:
                    target.write_bytes(f.read(20 * 1024**2))
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    verify(target, INDEX[cube]["inputs"]["mask.npz"])
    volume = load_ct(fetch_ct(cache, cube), cube)
    frame = dict(name=cube, spacing=7.91, origin=CUBES[cube]["origin_zyx"])
    render(out, volume, frame, count)


def main():
    import shutil

    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    demo = modes.add_parser("demo", help="download public CT and a mask, without manual labels")
    demo.add_argument("--cube", choices=sorted(CUBES), default="s5_13497_01497_02497_256")
    demo.add_argument("--gt", type=Path, help="use mask from the pinned local ScrollGT checkout")
    demo.add_argument("--cache", type=Path, default=Path("ct"))
    local = modes.add_parser("local", help="use your own registered ZYX crop pair")
    local.add_argument("mask", type=Path)
    local.add_argument("ct", type=Path)
    local.add_argument("--name", required=True)
    local.add_argument("--origin", required=True, nargs=3, type=int)
    local.add_argument("--voxel-um", required=True, type=float)
    local.add_argument("--confirm-aligned", action="store_true", required=True)
    apply = modes.add_parser("apply", help="recompute a local prediction with explicit decisions")
    apply.add_argument("project", type=Path)
    apply.add_argument("decisions", type=Path)
    for p in [demo, local]:
        p.add_argument("--count", type=int, default=10)
    for p in [demo, local, apply]:
        p.add_argument("out", type=Path)
    a = parser.parse_args()
    if a.out.exists():
        parser.error("choose a fresh output directory")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        dest = Path(tmp) / "output"
        dest.mkdir()
        if a.mode == "demo":
            if a.cache.resolve().is_relative_to(a.out.resolve()):
                parser.error("keep the CT cache outside the project")
            example(a.cube, a.gt, a.cache, dest, a.count)
        elif a.mode == "local":
            shutil.copyfile(a.mask, dest / "source.npz")
            volume = np.load(a.ct, allow_pickle=False, mmap_mode="r")
            render(dest, volume, dict(name=a.name, origin=a.origin, spacing=a.voxel_um), a.count)
        else:
            rebuild(a.project, a.decisions, dest)
        if a.out.exists():
            raise FileExistsError(a.out)
        dest.rename(a.out)
    print(a.out / ("audit.json" if a.mode == "apply" else "index.html"))


if __name__ == "__main__":
    main()
