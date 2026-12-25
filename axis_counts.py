"""Audit the native transverse choice and reference bounding-box axes on public cubes."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scrollgt.fibers.target import load_fiber_target

sys.path.insert(0, str(Path.cwd()))
from reproduce import verify


def count(gt, name, row):
    target = gt / "data" / ("fibers_" + name)
    for f, sha in row["inputs"].items():
        verify(target / f, sha)
    skeleton, mask, _ = load_fiber_target(target)
    density = gaussian_filter(mask.astype(np.float32), 1.75)
    peaks = []
    for axis in (1, 2):
        block = [3, 3, 3]
        block[axis] = 1
        high = density == maximum_filter(density,block)
        peaks.append(int((high & mask & (density>.14)).sum()))
    transverse = "X" if peaks[1] > peaks[0] else "Y"
    boxes = [np.ptp(f.coords[f.in_bounds_mask(mask.shape)],axis=0) for f in skeleton.fibers]
    major = [np.argmax(b) for b in boxes if np.linalg.norm(b) >= 50]
    return [name,*peaks,transverse,*np.bincount(major,minlength=3)]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt",type=Path)
    args = p.parse_args()
    index = json.loads(Path("manifest.json").read_text())["cubes"]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["cube","peaks_y","peaks_x","native_transverse","ref_box_z","ref_box_y","ref_box_x"])
    for name, row in index.items():
        if row["side"] == 256:
            writer.writerow(count(args.gt,name,row))
