"""Rebuild the PHerc0332 track fingerprints independently of NPZ and TIFF metadata."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def pin(array, dtype):
    return hashlib.sha256(np.ascontiguousarray(array, dtype=dtype)).hexdigest()


def audit(path):
    src = path / "tracks.dbm.vctracks"
    meta = json.loads((src / "metadata.json").read_text())
    lo, hi = meta["z"]
    (band,) = (path / "windings").glob("band_*.npz")
    with np.load(band, allow_pickle=False) as file:
        xyz = file["zyx"]
        if xyz.shape != (meta["point_count"], 3):
            raise ValueError("Unexpected track point grid")
        original = np.memmap(src / "coordinates.i32", dtype="<i4", mode="r").reshape(-1, 3)
        if not np.array_equal(original, xyz):
            raise ValueError("Numbering changed the sampled point order")
        del original
    with np.load(path / "windings" / "wind.npz", allow_pickle=False) as file:
        wind, sense = file["wind"], int(file["sense"])
        if wind.shape != (len(xyz),) or sense not in (-1, 1):
            raise ValueError("Invalid numbering")
    numbered = wind > -30000
    kept = np.flatnonzero(numbered)[::3]
    z = xyz[kept, 0]
    source_ids = np.fromfile(src / "source_ids.u64", "<u8")
    if z.min() < lo or z.max() >= hi or len(source_ids) != meta["track_count"]:
        raise ValueError("Invalid track window")
    return {
        "z0": lo,
        "z1_exclusive": hi,
        "sense": sense,
        "tracks": len(source_ids),
        "points": len(xyz),
        "numbered": int(numbered.sum()),
        "sampled": len(kept),
        "low": int(z.min()),
        "high_exclusive": int(z.max()) + 1,
        "source_ids_sha256": pin(source_ids, "<u8"),
        "zyx_sha256": pin(xyz, "<i4"),
        "wind_sha256": pin(wind, "<i2"),
        "sampled_ids_sha256": pin(kept, "<u8"),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("band", type=Path, nargs="+")
    rows = [audit(p) for p in cli.parse_args().band]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda row: row["z0"]))
