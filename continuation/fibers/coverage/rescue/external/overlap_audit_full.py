"""Compare source point identities in the central and two adjacent PHerc0332 windows."""

import argparse
import json
from pathlib import Path

import numpy as np


def inputs(folder):
    root = folder / "tracks.dbm.vctracks"
    return (
        np.fromfile(root / "source_ids.u64", "<u8").astype(np.int64),
        np.fromfile(root / "offsets.i64", "<i8"),
    )


def selected(folder, active):
    src, at = inputs(folder)
    with np.load(folder / "windings" / "wind.npz", allow_pickle=False) as f:
        wind = np.asarray(f["wind"])
    if len(at) != len(src) + 1 or at[-1] != len(wind) or np.any(np.diff(src) <= 0):
        raise ValueError("Unexpected source order")
    # Keep the global modulo-3 phase of the entire solved window, not every third
    # vertex of each track. Use source track and offset as an immutable point ID.
    index = np.flatnonzero(wind > -30000)[::3]
    row = np.searchsorted(at, index, side="right") - 1
    keep = np.isin(src[row], active)
    original = src[row[keep]]
    offset = index[keep] - at[row[keep]]
    if offset.max() >= 2**32:
        raise ValueError("Offset exceeds point ID range")
    return (original << 32) + offset


def shared_numbered(folder, active):
    """Align all track points by original track ID and within-track offset, including zero support."""
    source, at = inputs(folder)
    with np.load(folder / "windings" / "wind.npz", allow_pickle=False) as f:
        mask = f["wind"] > -30000
    return {int(source[i]): mask[at[i] : at[i + 1]] for i in np.flatnonzero(np.isin(source, active))}


def compare(left, right, middle):
    a, b, c = [inputs(folder) for folder in (left, right, middle)]
    if np.intersect1d(a[0], b[0]).size:
        raise ValueError("Expected disjoint primary bands")
    common = np.intersect1d(np.union1d(a[0], b[0]), c[0])
    extra = ~np.isin(c[0], common)
    first = np.concatenate([selected(folder, common) for folder in (left, right)])
    first.sort()
    last = selected(middle, common)
    where = np.searchsorted(first, last)
    same = int(np.count_nonzero(first[np.clip(where, 0, len(first) - 1)] == last))
    x = shared_numbered(left, common)
    x.update(shared_numbered(right, common))
    y = shared_numbered(middle, common)
    if x.keys() != y.keys() or any(len(x[i]) != len(y[i]) for i in x):
        raise ValueError("Inconsistent source track lengths")
    first_mask = np.concatenate([x[i] for i in x])
    last_mask = np.concatenate([y[i] for i in x])
    return {
        "common_tracks": len(common),
        "overlap_only_tracks": int(extra.sum()),
        "overlap_only_points": int(np.diff(c[1])[extra].sum()),
        "common_points": len(first_mask),
        "primary_numbered_on_common": int(first_mask.sum()),
        "overlap_numbered_on_common": int(last_mask.sum()),
        "numbered_in_both": int((first_mask & last_mask).sum()),
        "primary_selected_on_common": len(first),
        "overlap_selected_on_common": len(last),
        "identical_source_points": same,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("left", "right", "overlap"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.left, args.right, args.overlap), indent=2))
