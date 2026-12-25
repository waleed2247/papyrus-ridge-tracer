"""Unwrap local CT ribbons for review, with no reference mesh or skeletons."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import numpy as np

from auto import automatic, AUTO_MODES
from track import unwrap


def flag(heights, modes=AUTO_MODES):
    """Detect sustained disagreement without deciding which path is correct."""
    selected = [modes.index(key) for key in ("ct_only", "straight", "refined")]
    spread = np.ptp(heights[selected], axis=0)
    return bool(np.any(np.lib.stride_tricks.sliding_window_view(spread >= 8, 8).all(axis=1)))


def read_scan(doc, source):
    m = re.fullmatch(r"s\d+_(\d+)_(\d+)_(\d+)_([0-9]+)", doc["cube"])
    if (doc["status"] != "UNREVIEWED" or doc["frame"] != "cube_local_zyx" or
            doc["method"] != "combined" or doc["voxel_size_um"] != 7.91 or not m or
            list(map(int, m.groups()[:3])) != doc["origin_zyx"]):
        raise ValueError("unexpected frame or path status")
    side = int(m[4])
    if not 0 < side <= 512:
        raise ValueError("unsupported side")
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != doc["ct_sha256"]:
            raise ValueError("CT digest mismatch")
    if source.suffix == ".npy":
        data = np.load(source, mmap_mode="r", allow_pickle=False)
        if (data.shape != (side,)*3 or data.dtype not in (np.uint8, np.uint16)
                or not data.flags.c_contiguous):
            raise ValueError("expected C-order uint8 or uint16 ZYX")
        return data if data.dtype == np.uint8 else (data // 257).astype(np.uint8)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from fetch_ct import load_ct
    return load_ct(source, doc["cube"])


def render(centers, source, out):
    if out.exists():
        raise FileExistsError(out)
    doc = json.loads(centers.read_text())
    ct = read_scan(doc, source)
    seen, records = set(), []
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        stage = Path(d) / "strips"
        stage.mkdir()
        for item in doc["paths"]:
            seed = item["seed"]
            p, q = [np.asarray(item[k+"_zyx"], float) for k in ("original", "proposed")]
            if (type(seed) is not int or seed < 1 or seed in seen or p.shape != q.shape or
                    p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or
                    not np.isfinite(q).all() or not np.array_equal(np.rint(q), p) or
                    (q < 0).any() or (q > np.array(ct.shape)-1).any() or
                    np.linalg.norm(p[0]-p[-1]) < 50):
                raise ValueError("invalid proposed centerline")
            seen.add(seed)
            for sign in (1, -1):
                path = p[::sign]
                frame, fits = automatic(ct, path, q[::sign])
                rec = dict(seed=seed, direction=sign)
                records.append(rec)
                if fits is None:
                    rec.update(status="no_local_plane" if frame is None else "edge_or_no_contrast")
                    continue
                heights, _, used = fits
                coords, pixels = zip(*(unwrap(ct, path[0], frame, h) for h in heights))
                dest = stage / f"{seed}_{sign}.npz"
                np.savez_compressed(dest, coords_zyx=np.stack(coords), flat=np.stack(pixels),
                                    modes=AUTO_MODES, origin_zyx=doc["origin_zyx"],
                                    frame=frame, start=path[0], heights=heights)
                rec.update(status="UNREVIEWED", file=dest.name, disagreement=flag(heights),
                           refined_steps=used)
        if not records:
            raise ValueError("no paths")
        meta = {k: doc[k] for k in ("status", "cube", "origin_zyx", "frame", "ct_sha256",
                                    "nml_sha256", "voxel_size_um")}
        meta.update(trials=records, modes=AUTO_MODES,
                    centers_sha256=hashlib.sha256(centers.read_bytes()).hexdigest())
        (stage / "index.json").write_text(json.dumps(meta, indent=2, allow_nan=False)+"\n")
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return dict(attempted=len(records), fitted=sum("file" in r for r in records),
                disagreements=sum(r.get("disagreement", False) for r in records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("centers", "source", "out"):
        parser.add_argument(arg, type=Path)
    print(render(**vars(parser.parse_args())))
