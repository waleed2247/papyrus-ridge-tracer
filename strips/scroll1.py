"""Diagnostic local components from the public Scroll 1 generation-19 spiral, 7.91 µm export."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

URL = ("https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHercParis4/"
       "segments/20260926044226-spiral-output-generation-19/mesh/"
       "20260926044226-on-20230205180739-7.91um.tifxyz/")
FILES = {
    "meta.json": ("s1.json", 30945, "c4d4c84a93411fac3c4b4d2b1b08eb47407fe06f2d02eeeefedfbc9c503d2442"),
    "x.tif": ("s1x.tif", 328088234, "4781668ed80066a7acffe5c211f24d682566d1814374d887c98823f4ef5e8156"),
    "y.tif": ("s1y.tif", 328088234, "49369686dcace26c39f2509ef01cdf8ec2e5083582f1544e71c372365ee800cc"),
    "z.tif": ("s1z.tif", 328088234, "935115148d9369ccd184e6549e83a2982801e23ce8189bccf430d4db17e7c3be"),
}


def fetch(cache, offline):
    def verify(path, size, sha):
        with path.open("rb") as f:
            if path.stat().st_size != size or hashlib.file_digest(f, "sha256").hexdigest() != sha:
                raise ValueError(f"unexpected source bytes in {path}")

    cache.mkdir(exist_ok=True, parents=True)
    paths = {}
    for remote, (name, size, sha) in FILES.items():
        path = cache / name
        if not path.exists() and not offline:
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                temp = Path(tmp) / name
                with urllib.request.urlopen(URL + remote, timeout=180) as src, temp.open("xb") as out:
                    for block in iter(lambda: src.read(1024**2), b""):
                        out.write(block)
                        if out.tell() > size:
                            raise ValueError(f"oversized {name}")
                verify(temp, size, sha)
                os.link(temp, path)
        verify(path, size, sha)
        paths[remote] = path
    return paths


def raster(path):
    # Source metadata describes the pre-transform grid. Trust only the pinned TIFF layout.
    with Image.open(path) as im:
        tags = im.tag_v2
        if (im.size != (69925, 1173) or im.mode != "F" or tags[259] != 1 or
                tags[273] != (8,) or tags[279] != (4 * im.width * im.height,)):
            raise ValueError("unexpected raster dimensions or strip layout")
        return np.memmap(path, mode="r", dtype="<f4", offset=tags[273][0], shape=im.size[::-1])


def mesh(fields, origin, side=256):
    # Search in bands. Only form vertex arrays for cells fully within the cuboid.
    candidates = []
    height, width = fields[0].shape
    for first in range(0, height-1, 32):
        rows = slice(first, min(height, first+33))
        keep = np.ones(fields[0][rows].shape, bool)
        for start, field in zip(origin, fields):
            a = field[rows]
            keep &= (a >= start-40) & (a <= start+side-1+40)
        r, c = np.nonzero(keep[:-1, :-1] & keep[:-1, 1:] & keep[1:, :-1] & keep[1:, 1:])
        candidates.append((r+first)*width+c)
    cells = np.concatenate(candidates)[:, None] + [0, 1, width, width+1]
    vertices = np.stack([f.ravel()[cells] for f in fields], axis=-1) - origin
    a, b, c, d = vertices.transpose(1, 0, 2)
    # Require approximately 20-voxel steps and consistent local orientation.
    u, v = (b-a, d-c), (c-a, d-b)
    lengths = np.linalg.norm(np.stack(u+v, axis=1), axis=2)
    keep = ((lengths >= 10) & (lengths <= 30)).all(axis=1)
    normals = np.stack([np.cross(dx, dy) for dx in u for dy in v], axis=1)
    areas = np.linalg.norm(normals, axis=2)
    keep &= (areas > 100).all(axis=1)
    normals /= np.maximum(areas[:, :, None], 1e-9)
    keep &= ((normals * normals[:, :1]).sum(axis=2) > .5).all(axis=1)
    selected = cells[keep][:, [[0, 1, 3], [0, 3, 2]]]
    used, inverse = np.unique(selected.ravel(), return_inverse=True)
    faces = inverse.reshape(-1, 3)
    points = np.stack([f.ravel()[used] for f in fields], axis=-1) - origin.astype(np.float32)
    tri = points[faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    i, j = faces.ravel(), faces[:, [1, 2, 0]].ravel()
    graph = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(points), len(points)))
    _, ids = connected_components(graph, directed=False)
    return dict(mesh_zyx=points, faces=faces, triangles_zyx=tri, normal_zyx=n, winding=ids[faces[:, 0]],
                origin_zyx=origin)


def profile(data, ct):
    """Mean CT over triangle centroids with at least 25 voxels to every cube boundary."""
    p = data["triangles_zyx"].mean(axis=1)
    keep = ((p >= 25) & (p <= np.array(ct.shape)-26)).all(axis=1)
    p, n = p[keep], data["normal_zyx"][keep]
    if not len(p):
        raise ValueError("no interior sample")
    samples = [map_coordinates(ct, (p + k*n).T, order=1, output=float).mean() for k in range(-25, 26)]
    return dict(interior=len(p), peak=int(np.argmax(samples)-25), mean=np.round(samples, 3).tolist())


def export(cache, out, manifest, offline=False, ct=None):
    paths = fetch(cache, offline)
    fields = [raster(paths[axis + ".tif"]) for axis in "zyx"]
    out.mkdir(exist_ok=True, parents=True)
    for cube, row in json.loads(manifest.read_text())["cubes"].items():
        if not cube.startswith("s1_"):
            continue
        origin = np.array(row["origin_zyx"])
        if tuple(map(int, cube.split("_")[1:])) != (*origin, 256) or row["shape"] != [256]*3:
            raise ValueError("unexpected cube frame")
        data = mesh(fields, origin)
        with (out / (cube + ".npz")).open("xb") as stream:
            np.savez_compressed(stream, **data)
        print(cube, len(data["faces"]), "faces", len(np.unique(data["winding"])), "components")
        if ct is not None:
            import sys
            sys.path.insert(0, str(manifest.resolve().parent))
            from fetch_ct import load_ct
            print(json.dumps(profile(data, load_ct(ct, cube))))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parents[1] / "ct_manifest.json")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--ct", type=Path, help="also inspect CT profiles in this verified cache")
    export(**vars(p.parse_args()))
