"""Convert verified v2 review seeds to unbound VC3D v4 transfer JSON."""
import argparse
import json
from pathlib import Path
import tempfile
import uuid

from check_nml import check


def record(fiber, scale):
    # ScrollGT's parser returned absolute ZYX. These are already full-scroll
    # voxels, so reverse once for VC3D's XYZ and never add the origin again.
    xyz = fiber.coords[:, ::-1].astype(int).tolist()
    identity = json.dumps([fiber.name, scale, xyz], separators=(",", ":"))
    uid = str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:scrollgt:v2:seed:" + identity))
    return dict(type="vc3d_fiber", version=4, uuid=uid, name=fiber.name,
                tags=["unreviewed", "v2_seed"],
                control_point_ids=list(range(len(xyz))),
                control_points=[dict(position=p) for p in xyz],
                line_points=xyz,
                review_provenance=dict(source="v2", voxel_size_um=scale,
                                       frame="absolute_scroll_xyz", seed=fiber.id))


def convert(cube, run, nml, out, dataset, seed=None):
    from scrollgt.fibers.skeleton_io import parse_nml
    from vc3d_fiber_format import parse_vc3d_fiber_format

    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        source = Path(tmp) / "review.nml"
        source.write_bytes(nml.read_bytes())
        check(cube, run, source, dataset)
        skeleton = parse_nml(source)
        chosen = set(seed) if seed is not None else {f.id for f in skeleton.fibers}
        if not chosen or not chosen.issubset({f.id for f in skeleton.fibers}):
            raise ValueError("requested seed missing from the verified NML")
        dest = Path(tmp) / "fibers"
        dest.mkdir()
        points = 0
        for f in skeleton.fibers:
            if f.id not in chosen:
                continue
            obj = record(f, skeleton.scale_um[0])
            path = dest / (obj["uuid"] + ".json")
            with path.open("x", encoding="utf-8") as stream:
                json.dump(obj, stream, allow_nan=False)
            parsed = parse_vc3d_fiber_format(json.loads(path.read_text()), path=path)
            expected = tuple((x, y, z) for z, y, x in f.coords)
            if (parsed.version != 4 or parsed.control_points_xyz != expected
                    or parsed.line_points_xyz != expected or parsed.metadata["uuid"] != path.stem):
                raise ValueError(f"VC3D round-trip mismatch for seed {f.id}")
            points += len(f)
        if out.exists():
            raise FileExistsError(out)
        dest.rename(out)
    return dict(fibers=len(chosen), control_points=points, bound=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cube", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("nml", type=Path, help="unedited NML produced by to_nml.py")
    p.add_argument("out", type=Path, help="new directory for transfer JSON files")
    p.add_argument("--dataset", required=True, help="dataset name used for the NML")
    p.add_argument("--seed", type=int, nargs="+", help="export only these tree IDs")
    print(json.dumps(convert(**vars(p.parse_args())), indent=2))
