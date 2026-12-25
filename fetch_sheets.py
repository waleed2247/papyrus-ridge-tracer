"""Verify public Scroll 5 meshes and extract local indexed triangles in ZYX voxel coordinates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.request

import numpy as np
from PIL import Image

BASE = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0172/segments/"
MANIFEST = Path(__file__).with_name("sheet_manifest.json")
MARGIN = 40


def fingerprint(arrays):
    """Hash canonical arrays, independent of container timestamps and ZIP compression."""
    h = hashlib.sha256()
    for key, a in sorted(arrays.items()):
        h.update(json.dumps([key, list(a.shape), a.dtype.str]).encode())
        h.update(a.tobytes(order="C"))
    return h.hexdigest()


def read_mesh(directory):
    directory = Path(directory)
    meta = json.loads((directory / "meta.json").read_text())
    if meta.get("format") != "tifxyz" or meta.get("scale") != [.05, .05]:
        raise ValueError("unexpected TIFXYZ format or scale")
    fields = []
    for axis in "zyx":
        with Image.open(directory / (axis + ".tif")) as im:
            if im.mode != "F" or im.n_frames != 1:
                raise ValueError("expected one float32 image per coordinate")
            fields.append(np.asarray(im))
    return np.stack(fields, axis=-1)


def crop_grid(nodes, cube):
    """Split every qualifying quad at its upper-left to lower-right diagonal."""
    z, y, x, n = map(int, cube.split("_")[1:])
    origin = np.array([z, y, x])
    valid = np.ones(nodes.shape[:2], bool)
    for axis, start in enumerate(origin):
        value = nodes[:, :, axis]
        valid &= (value >= max(0, start-MARGIN)) & (value <= start+n-1+MARGIN)
    rows, cols = np.nonzero(valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, :-1] & valid[1:, 1:])
    i = rows * nodes.shape[1] + cols
    cells = i[:, None] + [0, 1, nodes.shape[1], nodes.shape[1]+1]
    flat = nodes.reshape(-1, 3)
    a, b, c, d = (flat[cells] - origin).transpose(1, 0, 2)
    # Reject discontinuities, near-degenerate cells and local folds.
    u, v = (b-a, d-c), (c-a, d-b)
    lengths = np.linalg.norm(np.stack(u+v, axis=1), axis=2)
    keep = ((lengths >= 10) & (lengths <= 30)).all(axis=1)
    normals = np.stack([np.cross(dx, dy) for dx in u for dy in v], axis=1)
    areas = np.linalg.norm(normals, axis=2)
    keep &= (areas > 100).all(axis=1)
    normals /= np.maximum(areas[:, :, None], 1e-9)
    keep &= ((normals * normals[:, :1]).sum(axis=2) > .5).all(axis=1)
    if not keep.any():
        return None
    index = cells[keep][:, [[0, 1, 3], [0, 3, 2]]].reshape(-1, 3)
    used, faces = np.unique(index, return_inverse=True)
    mesh = (flat[used] - origin).astype("<f4")
    return mesh, faces.reshape(-1, 3).astype("<i4")


def assemble(cube, parts):
    if not parts:
        raise ValueError("no numbered surfaces inside the specified margin")
    ids = sorted(parts)
    mesh, faces, segment, winding = [], [], [], []
    offset = 0
    for j, seg in enumerate(ids):
        points, triangles = parts[seg]
        code = int(re.match(r"^\d{14}-w(\d{3})_", seg)[1])
        mesh.append(points)
        faces.append(triangles + offset)
        segment.append(np.full(len(triangles), j, "<i2"))
        winding.append(np.full(len(triangles), code, "<i2"))
        offset += len(points)
    mesh = np.concatenate(mesh).astype("<f4")
    faces = np.concatenate(faces).astype("<i4")
    tri = mesh[faces]
    # Cross products use XYZ order. Reverse components back into ZYX.
    a, b, c = tri[:, :, ::-1].astype(float).transpose(1, 0, 2)
    vec = np.cross(b - a, c - a)
    vec /= np.linalg.norm(vec, axis=1, keepdims=True)
    return dict(mesh_zyx=mesh, faces=faces, triangles_zyx=tri, normal_zyx=vec[:, ::-1].astype("<f4"),
                segment_ids=np.array(ids, dtype="<U" + str(max(map(len, ids)))),
                segment_index=np.concatenate(segment).astype("<i2"),
                winding=np.concatenate(winding).astype("<i2"),
                cube=np.array(cube, dtype="<U" + str(len(cube))),
                origin_zyx=np.array(cube.split("_")[1:4], dtype="<i4"))


def _verify(path, stamp):
    size, digest = stamp
    if path.stat().st_size != size:
        raise ValueError(f"wrong size for {path}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path}")


def source(cache, seg, entry, offline):
    if not re.fullmatch(r"\d{14}-w\d{3}_[\w-]+", seg):
        raise ValueError("invalid numbered segment")
    folder = cache / seg
    prefix = BASE + seg + "/mesh/" + seg[:14] + "-on-20241024131838-7.91um.tifxyz/"
    for f in ("meta.json", "x.tif", "y.tif", "z.tif"):
        dest = folder / f
        stamp = entry["files"][f]
        if not offline and not dest.exists():
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=folder) as scratch:
                path = Path(scratch) / f
                with urllib.request.urlopen(prefix + f, timeout=120) as response:
                    if response.status != 200 or not response.geturl().startswith("https://"):
                        raise ValueError(f"unexpected response for {seg}/{f}")
                    path.write_bytes(response.read(stamp[0]+1))
                _verify(path, stamp)
                os.link(path, dest)
        _verify(dest, stamp)
    return folder


def collect(cache, cubes, offline=False, audit_all=False):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["base"] != BASE:
        raise ValueError("unexpected source root")
    groups = {k: {} for k in cubes}
    expected = manifest["cubes"]
    selected = {seg for k in cubes for seg in expected[k]["segments"]}
    for seg, entry in manifest["segments"].items():
        if seg not in selected and not audit_all:
            continue
        nodes = read_mesh(source(cache, seg, entry, offline))
        for cube in cubes:
            grid = crop_grid(nodes, cube)
            if grid is not None:
                groups[cube][seg] = grid
    for cube, parts in groups.items():
        arrays = assemble(cube, parts)
        if fingerprint(arrays) != expected[cube]["arrays_sha256"]:
            raise ValueError(f"surface mismatch for {cube}")
        yield cube, arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cubes", nargs="*", help="S5 cube IDs without the fibers_ prefix")
    parser.add_argument("--all", action="store_true", help="all four cubes intersecting the margin")
    parser.add_argument("--cache", type=Path, required=True, help="source TIFXYZ cache")
    parser.add_argument("--out", type=Path, required=True, help="output directory for NPZ files")
    parser.add_argument("--offline", action="store_true", help="only use verified local source files")
    parser.add_argument("--audit-all", action="store_true", help="check all 44 numbered grids")
    args = parser.parse_args()
    index = json.loads(MANIFEST.read_text())["cubes"]
    if bool(args.cubes) == args.all or any(c not in index for c in args.cubes):
        parser.error("select --all or one or more of " + ", ".join(index))
    cubes = list(dict.fromkeys(args.cubes)) if args.cubes else list(index)
    args.out.mkdir(parents=True, exist_ok=True)
    for cube in cubes:
        path = args.out / (cube + ".npz")
        if path.exists():
            raise FileExistsError(path)
    for cube, arrays in collect(args.cache, cubes, args.offline, args.audit_all):
        path = args.out / (cube + ".npz")
        with path.open("xb") as stream:
            np.savez_compressed(stream, **arrays)
        print(cube, len(arrays["faces"]), "triangles", fingerprint(arrays), flush=True)


if __name__ == "__main__":
    main()
