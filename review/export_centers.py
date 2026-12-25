"""Export UNREVIEWED subvoxel coordinates without changing the NML or predictions."""
import argparse
import json
from pathlib import Path
import tempfile
import uuid

import numpy as np

from center_inputs import HASHES, INDEX, prepare
from fetch_ct import CUBES


def sidecar(name, seeds, options, selected=None, *, frame=None):
    chosen = set(options if selected is None else selected)
    if not chosen or not chosen.issubset(options):
        raise ValueError("unknown or ineligible seed ID")
    info = CUBES[name] if frame is None else frame
    if (tuple(info["origin_zyx"]) != seeds.origin_zyx or
            (info["voxel_size_um"],) * 3 != seeds.scale_um):
        raise ValueError("CT and seed frames disagree")
    paths = []
    for seed in seeds.fibers:
        if seed.id not in chosen:
            continue
        q = options[seed.id]["combined"]
        if (not np.array_equal(np.rint(q), seed.coords) or (q < 0).any()
                or (q > np.asarray(info["shape"]) - 1).any()):
            raise ValueError("inconsistent subvoxel coordinates")
        paths.append(dict(seed=seed.id, name=seed.name, node_ids=seed.node_ids.tolist(),
                          original_zyx=seed.coords.astype(int).tolist(), proposed_zyx=q.tolist()))
    return dict(status="UNREVIEWED", cube=name, method="combined",
                frame="cube_local_zyx", origin_zyx=info["origin_zyx"],
                voxel_size_um=info["voxel_size_um"], nml_sha256=HASHES[name] if frame is None else info["nml_sha256"],
                ct_sha256=info["sha256"], paths=paths)


def transfer(document, folder):
    from vc3d_fiber_format import parse_vc3d_fiber_format

    folder.mkdir()
    for path in document["paths"]:
        # Lift once to full-scroll ZYX, then reverse once into absolute XYZ.
        full = np.asarray(path["proposed_zyx"]) + np.asarray(document["origin_zyx"])
        xyz = full[:, ::-1].tolist()
        key = json.dumps([path["name"], document["voxel_size_um"], xyz], separators=(",", ":"))
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:ridge:subvoxel:" + key))
        obj = dict(type="vc3d_fiber", version=4, uuid=uid,
                   name=path["name"] + " subvoxel", tags=["unreviewed", "ridge_subvoxel"],
                   control_point_ids=list(range(len(xyz))),
                   control_points=[dict(position=p) for p in xyz], line_points=xyz,
                   review_provenance=dict(source="ridge_subvoxel", seed=path["seed"],
                                          frame="absolute_scroll_xyz",
                                          voxel_size_um=document["voxel_size_um"],
                                          nml_sha256=document["nml_sha256"],
                                          ct_sha256=document["ct_sha256"]))
        dest = folder / (uid + ".json")
        with dest.open("x", encoding="utf-8") as stream:
            json.dump(obj, stream, allow_nan=False)
        parsed = parse_vc3d_fiber_format(json.loads(dest.read_text()), path=dest)
        expected = tuple(tuple(p) for p in xyz)
        if (parsed.version != 4 or parsed.metadata["uuid"] != dest.stem
                or parsed.control_points_xyz != expected or parsed.line_points_xyz != expected):
            raise ValueError("VC3D parser returned different geometry or identity")


def export(gt, ct, cube, out, nml_dir=None, seed=None, vc3d=False):
    if out.exists():
        raise FileExistsError(out)
    _, seeds, options = prepare(cube, gt, ct, nml_dir)
    doc = sidecar(cube, seeds, options, seed)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "review"
        stage.mkdir()
        path = stage / "centers.json"
        with path.open("x", encoding="utf-8") as stream:
            json.dump(doc, stream, allow_nan=False)
        if json.loads(path.read_text()) != doc:
            raise ValueError("JSON round trip changed a proposal")
        if vc3d:
            transfer(doc, stage / "vc3d")
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return dict(cube=cube, paths=len(doc["paths"]), status=doc["status"],
                nodes=sum(len(p["node_ids"]) for p in doc["paths"]), bound=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path)
    p.add_argument("ct", type=Path)
    p.add_argument("cube", choices=sorted(INDEX))
    p.add_argument("out", type=Path, help="new directory")
    p.add_argument("--nml-dir", type=Path, help="optional cache of exact full NMLs")
    p.add_argument("--seed", type=int, nargs="+", help="eligible seed IDs to include")
    p.add_argument("--vc3d", action="store_true", help="also generate unbound v4 transfer files")
    print(json.dumps(export(**vars(p.parse_args()))))
