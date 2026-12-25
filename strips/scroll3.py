"""Extract local triangle components of the public 7.91 µm Scroll 3 Thaumato OBJ."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import urllib.request

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

URL = ("https://dl.ash2txt.org/full-scrolls/Scroll3/PHerc332.volpkg/paths/"
       "20240702133100_thaumato_20231117143551/mesh_flatboi.obj")
SHA = "a5da4f24ce1cf1bbfe399884c00ebcc565176b0c69ffe5257076deb608a27615"


def check(file):
    with file.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA:
            raise ValueError("unexpected Scroll 3 source")


def read(path):
    check(path)

    def vertices(f):
        for row in f:
            if row.startswith(b"v "):
                yield row[2:]
            if row.startswith(b"vt "):
                break

    def faces(f):
        for row in f:
            if row.startswith(b"f "):
                yield b" ".join(s.split(b"/", 1)[0] for s in row.split()[1:])

    with path.open("rb") as f:
        zyx = np.loadtxt(vertices(f), dtype=np.float32)[:, ::-1]
        tris = np.loadtxt(faces(f), dtype=np.int32) - 1
    if (zyx.shape != (1362690, 3) or tris.shape != (2714746, 3) or
            tris.min() < 0 or tris.max() >= len(zyx)):
        raise ValueError("unexpected OBJ structure")
    return zyx, tris


def mesh(zyx, faces, origin, side):
    inside = np.all((zyx >= origin - 40) & (zyx <= origin + side - 1 + 40), axis=1)
    selected = faces[inside[faces].all(axis=1)]
    ix, inverse = np.unique(selected.ravel(), return_inverse=True)
    v = zyx[ix] - origin.astype(np.float32)
    f = inverse.reshape(-1, 3)
    length = np.linalg.norm(v[f] - v[f[:, [1, 2, 0]]], axis=2)
    f = f[(length.max(axis=1) <= 96) & (length.min(axis=1) >= .1)]
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(n, axis=1)
    keep = size > 1
    f, tri, n = f[keep], tri[keep], n[keep] / size[keep, None]
    i, j = f.ravel(), f[:, [1, 2, 0]].ravel()
    graph = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(v), len(v)))
    _, ids = connected_components(graph, directed=False)
    return dict(mesh_zyx=v, faces=f, triangles_zyx=tri, normal_zyx=n, winding=ids[f[:, 0]],
                origin_zyx=origin)


def export(path, out, manifest):
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            temp = Path(d) / "mesh.obj"
            with urllib.request.urlopen(URL, timeout=150) as src, temp.open("xb") as f:
                for block in iter(lambda: src.read(1024**2), b""):
                    f.write(block)
                    if f.tell() > 450_000_000:
                        raise ValueError("unexpected object size")
            check(temp)
            if path.exists():
                raise FileExistsError(path)
            temp.rename(path)
    zyx, tris = read(path)
    out.mkdir(exist_ok=True, parents=True)
    for cube, entry in json.loads(manifest.read_text())["cubes"].items():
        if cube.startswith("s3_"):
            data = mesh(zyx, tris, np.array(entry["origin_zyx"]), entry["shape"][0])
            with (out / (cube + ".npz")).open("xb") as f:
                np.savez_compressed(f, **data)
            print(cube, len(data["faces"]), "faces", len(np.unique(data["winding"])), "components")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parents[1] / "ct_manifest.json")
    export(**vars(p.parse_args()))
