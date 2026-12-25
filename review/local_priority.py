"""Trace and rank a new registered 7.91 µm crop without benchmark targets or annotations."""
import argparse
import json
from pathlib import Path
import re
from shutil import copyfile
import tempfile

import numpy as np
from center_inputs import trace, export, check, packed_mask, parse_nml, proposals
from export_centers import sidecar, transfer
from priority import MODEL, features, rank, save_queue
from reproduce import digest


def local(mask, ct, out, *, name, dataset, voxel_um, confirm_aligned, count=10, vc3d=False):
    m = re.fullmatch(r"s\d+_(\d+)_(\d+)_(\d+)_(\d+)", name)
    if not m or not confirm_aligned or voxel_um != 7.91 or count < 1:
        raise ValueError("confirm a registered 7.91 µm ScrollGT-style crop and a positive count")
    z, y, x, side = map(int, m.groups())
    if side < 1 or side > 512 or out.exists():
        raise ValueError("use a cube up to 512 voxels per side and a fresh directory")
    volume = np.load(ct, mmap_mode="r", allow_pickle=False)
    if volume.shape != (side,)*3 or volume.dtype not in (np.uint8, np.uint16) or not volume.flags.c_contiguous:
        raise ValueError("expected a C-order, ZYX uint8 or uint16 CT array")
    if volume.dtype == np.uint16:
        volume = (volume // 257).astype(np.uint8)
    frame = dict(cube=name, shape=[side]*3, origin_zyx=[z, y, x], voxel_size_um=voxel_um)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        stage, run, path = work / "result", work / "run", work / "full.nml"
        stage.mkdir()
        copyfile(mask, work / "mask.npz")
        (work / "meta.json").write_text(json.dumps(frame))
        trace(work / "mask.npz", run, "ridge")
        export(work, run, path, dataset)
        check(work, run, path, dataset)
        seeds = parse_nml(path, origin_zyx=(z, y, x))
        data = features(path, work, volume)
        choices = rank(data, json.loads(MODEL.read_text())["ct"], count)
        ids = [row["seed"] for row in choices]
        binary = packed_mask(work / "mask.npz", tuple(frame["shape"])).view("u1")
        opts = proposals(seeds, binary, volume, name)
        if set(opts) != set(data["seed"]):
            raise ValueError("inconsistent eligibility")
        frame.update(sha256=digest(ct), nml_sha256=digest(path), mask_sha256=digest(work / "mask.npz"),
                     dataset=dataset, model_sha256=digest(MODEL))
        doc = sidecar(name, seeds, opts, ids, frame=frame)
        by_id = {p["seed"]: p for p in doc["paths"]}
        doc["paths"] = [by_id[i] for i in ids]
        save_queue(path, choices, stage / "queue.nml")
        copyfile(path, stage / "full.nml")
        for filename, value in (("centers.json", doc), ("choices.json", choices), ("frame.json", frame)):
            (stage / filename).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
        if vc3d:
            transfer(doc, stage / "vc3d")
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return ids


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("mask", "ct", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--name", required=True, help="sN_Z_Y_X_SIDE with full-scroll voxel origin")
    p.add_argument("--dataset", required=True, help="exact full-scroll dataset name")
    p.add_argument("--voxel-um", required=True, type=float)
    p.add_argument("--confirm-aligned", required=True, action="store_true")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--vc3d", action="store_true")
    print("UNREVIEWED seeds", local(**vars(p.parse_args())))
