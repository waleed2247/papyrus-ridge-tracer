"""Build an offline inspection page for one UNREVIEWED path and a matching ZYX crop."""
import argparse
import base64
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np


def path_samples(nml, seed, cube, volume, origin, spacing, shape):
    root = ET.parse(nml).getroot()
    scale = root.find("parameters/scale")
    if (not volume.strip() or root.find("parameters/experiment").get("name") != volume
            or scale.get("unit") != "micrometer" or any(float(scale.get(k)) != spacing for k in "xyz")):
        raise ValueError("volume name or scale disagrees with NML")
    chosen = [t for t in root.findall("thing") if t.get("id") == str(seed)]
    if len(chosen) != 1:
        raise ValueError("select one existing tree ID")
    tree = chosen[0]
    match = re.fullmatch(rf"UNREVIEWED {re.escape(cube)} id=([1-9]\d*) seed={seed}", tree.get("name", ""))
    nodes = tree.findall("nodes/node")
    ids = [node.get("id") for node in nodes]
    edges = [(e.get("source"), e.get("target")) for e in tree.findall("edges/edge")]
    if (not match or len(nodes) < 2 or len(set(ids)) != len(ids)
            or None in ids or edges != list(zip(ids, ids[1:]))):
        raise ValueError("invalid seed name or disconnected graph")
    path = np.array([[int(n.get(k)) for k in "zyx"] for n in nodes]) - origin
    lengths = np.linalg.norm(np.diff(path, axis=0), axis=1)
    if (path < 0).any() or (path >= shape).any() or (lengths == 0).any():
        raise ValueError("invalid path coordinates")
    arc = np.r_[0, np.cumsum(lengths)]
    targets = np.linspace(0, arc[-1], 17)
    samples = np.stack([np.interp(targets, arc, c) for c in path.T], axis=1)
    return int(match[1]), path, np.rint(samples).astype(int)


def packed(path, shape):
    with np.load(path, allow_pickle=False) as f:
        data = f["packed"]
        if (not np.array_equal(f["shape"], shape) or data.dtype != np.uint8
                or data.shape != ((int(np.prod(shape)) + 7) // 8,)):
            raise ValueError("invalid packed volume")
        return data


def planes(path, shape, label=False):
    """Read one C-order plane at a time to bound memory even on 512 cubes."""
    a = np.load(path, allow_pickle=False, mmap_mode="r")
    if (a.shape != shape or not a.flags.c_contiguous or a.dtype.kind not in "iuf"
            or (label and a.dtype != np.int32)):
        raise ValueError("expected full matching C-order ZYX numeric .npy")
    with path.open("rb") as f:
        f.seek(a.offset)
        for _ in range(shape[0]):
            yield np.fromfile(f, a.dtype, shape[1] * shape[2]).reshape(shape[1:])


def sections(cube, run, ct, shape, ident, path, samples):
    mask = packed(cube / "mask.npz", shape)
    unknown = packed(run / "unresolved.npz", shape)
    v, u = np.mgrid[-32:33, -32:33]
    zero = np.zeros_like(v)
    shifts = np.array([(zero, v, u), (v, zero, u), (v, u, zero)]).transpose(0, 2, 3, 1)
    coords = samples[:, None, None, None, :] + shifts
    inside = ((coords >= 0) & (coords < shape)).all(axis=-1)
    image = np.zeros(inside.shape, float)
    state = np.full(inside.shape, 4, np.uint8)
    boxes = [(np.minimum(p, q), np.maximum(p, q)) for p, q in zip(path, path[1:])]
    n = shape[1] * shape[2]
    sources = zip(planes(ct, shape), planes(run / "labels.npy", shape, True), strict=True)
    for z, (raw, labels) in enumerate(sources):
        def slab(bits):
            start = z * n
            block = bits[start // 8:(start + n + 7) // 8]
            return np.unpackbits(block)[start % 8:start % 8 + n].reshape(labels.shape).view(bool)
        fg, uncertain = slab(mask), slab(unknown)
        if (not np.isfinite(raw).all() or labels.min() < 0 or (uncertain & ~fg).any()
                or not np.array_equal(labels > 0, fg)):
            raise ValueError("invalid intensity, label foreground or uncertainty")
        for lo, hi in boxes:
            if lo[0] <= z <= hi[0]:
                box = np.s_[lo[1]:hi[1]+1, lo[2]:hi[2]+1]
                if uncertain[box].any() or (labels[box] != ident).any():
                    raise ValueError("edge outside resolved label")
        at = inside & (coords[..., 0] == z)
        pixels = tuple(coords[at][:, 1:].T)
        image[at] = raw[pixels]
        state[at] = np.select([uncertain[pixels], labels[pixels] == ident, fg[pixels]], [3, 2, 1], 0)
    if not (state[:, :, 32, 32] == 2).all():
        raise ValueError("sample left resolved source")
    return image, state


def inspect(cube, run, nml, ct, out, *, seed, volume, origin_zyx, voxel_um, source, confirm_aligned):
    if out.exists():
        raise FileExistsError(out)
    meta = json.loads((cube / "meta.json").read_text(encoding="utf-8"))
    shape, origin = tuple(meta["shape"]), tuple(origin_zyx)
    key = re.fullmatch(r"s\d+_(\d+)_(\d+)_(\d+)_(\d+)", meta["cube"])
    if (not confirm_aligned or source not in ("ct", "synthetic") or not key
            or tuple(map(int, key.groups())) != (*origin, shape[0])
            or shape != (shape[0],) * 3 or not 1 <= shape[0] <= 512
            or tuple(meta["origin_zyx"]) != origin or meta["voxel_size_um"] != voxel_um
            or not 0 < voxel_um < np.inf or ct.samefile(run / "labels.npy")):
        raise ValueError("confirm the aligned volume, origin, spacing and complete cube")
    ident, path, samples = path_samples(nml, seed, meta["cube"], volume, origin, voxel_um, shape)
    raw, state = sections(cube, run, ct, shape, ident, path, samples)
    values = raw[state != 4]
    lo, hi = np.percentile(values, [1, 99])
    if lo == hi:
        lo, hi = values.min(), values.max()
    if not hi > lo:
        raise ValueError("no intensity contrast in sampled sections")
    gray = np.rint(255 * np.clip((raw - lo) / (hi - lo), 0, 1)).astype(np.uint8)
    def encode(a):
        return base64.b64encode(a.tobytes()).decode("ascii")
    data = dict(cube=meta["cube"], volume=volume, origin=origin, spacing=voxel_um,
                source=source, seed=seed, label=ident, side=shape[0], window=[float(lo), float(hi)],
                xyz=(samples + origin)[:, ::-1].tolist(), center=raw[:, 0, 32, 32].tolist(),
                gray=encode(gray), state=encode(state))
    template = Path(__file__).with_name("ct_view.html").read_text(encoding="utf-8")
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    with out.open("x", encoding="utf-8") as f:
        f.write(template.replace("/*DATA*/null", payload))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("cube", "run", "nml", "ct", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--volume", required=True, help="exact full-scroll NML dataset name")
    parser.add_argument("--origin-zyx", type=int, nargs=3, required=True)
    parser.add_argument("--voxel-um", type=float, required=True)
    parser.add_argument("--source", choices=("ct", "synthetic"), required=True)
    parser.add_argument("--confirm-aligned", action="store_true", required=True)
    inspect(**vars(parser.parse_args()))
