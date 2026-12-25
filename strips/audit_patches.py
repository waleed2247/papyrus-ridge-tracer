"""Cross-check locally saved maps against CT, sweep scores and neighboring windings."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

from patch_summary import read
from patch_study import CUBES, BAND, SIDE, MODES, mesh, load_ct


def audit(cache, mesh_dir, runs):
    docs, rows = read(runs)
    z,x = np.indices((SIDE,SIDE))
    tested = 0
    for name, doc in zip(CUBES, docs):
        heights, ids, origin, digest = mesh(mesh_dir/(name+".npz"))
        if digest != doc["mesh_sha256"]:
            raise ValueError("mesh digest mismatch")
        ct = load_ct(cache,name)
        for row in rows:
            if row["cube"] != name:
                continue
            w, z0, x0, axis = (row[k] for k in ("winding","z0","x0","axis"))
            with np.load(runs/f"{name}_w{w:03d}_z{z0:03d}_x{x0:03d}_{axis}.npz") as f:
                np.testing.assert_array_equal(f["origin_zyx"],origin)
                np.testing.assert_array_equal(f["modes"],MODES)
                np.testing.assert_equal(str(f["cube"]),name)
                np.testing.assert_equal(int(np.isfinite(f["cues"]).sum()),row["placements"])
                a = heights[:,z0:z0+SIDE,x0:x0+SIDE]
                target = a[ids==w][0]
                other = a[ids!=w]
                np.testing.assert_array_equal(f["target"],target)
                gap = abs(other-target).min(0)
                test = (z if axis=="z" else x)>=BAND
                visible = test & (gap>=10) & (gap<=36)
                np.testing.assert_array_equal(f["visible"],visible)
                np.testing.assert_equal(int(visible.sum()),row["visible"])
                for m,h,bad,flat in zip(MODES,f["heights"],f["wrong"],f["flat"]):
                    metric = row["metrics"][m]
                    np.testing.assert_array_equal(h[~test],target[~test])
                    ct_plane = map_coordinates(ct,[z+z0,h,x+x0],order=1,output=np.float64)
                    np.testing.assert_array_equal(flat,np.rint(ct_plane).astype("u1"))
                    error = abs(h-target)
                    wrong = visible & np.any((abs(other-h)<=7) & (abs(other-h)+2<=error),axis=0)
                    np.testing.assert_array_equal(bad,wrong)
                    np.testing.assert_equal(metric["wrong"],int(wrong.sum()))
                    np.testing.assert_equal(metric["near"],int((error[test]<=6).sum()))
                    np.testing.assert_equal(metric["mae"],round(float(error[test].mean(dtype=float)),6))
                    tested += 1
    print(tested, "fitted surfaces validated")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cache","mesh_dir","runs"):
        p.add_argument(key,type=Path)
    audit(**vars(p.parse_args()))
