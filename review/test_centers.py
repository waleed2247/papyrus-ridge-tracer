"""No scan data or server required. Import pinned ScrollGT from PYTHONPATH."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.spatial import cKDTree
from scrollgt.fibers.skeleton_io import Fiber, Skeleton

from evaluate_centers import fixed
from export_centers import sidecar, transfer
from recenter import proposals


class CenterTests(unittest.TestCase):
    def setUp(self):
        self.name = "s5_13497_01497_02497_256"
        p = np.column_stack(([30.] * 8, [31.] * 8, np.arange(1., 58., 8)))
        self.seed = Fiber(1, f"UNREVIEWED {self.name} id=4 seed=1", np.arange(1, 9),
                          p, np.column_stack((np.arange(7), np.arange(1, 8))))
        self.skeleton = Skeleton([self.seed], (7.91,)*3, (13497, 1497, 2497))
        self.mask = np.zeros((64,)*3, dtype=np.uint8)
        self.mask[29:34, 29:34] = 1
        self.ct = self.mask * 160

    def suggest(self):
        return proposals(self.skeleton, self.mask, self.ct, self.name)

    def test_shift_and_guard(self):
        results = self.suggest()[1]
        self.assertTrue((results["combined"][:, 0] > 30.).all())
        for points in results.values():
            np.testing.assert_array_equal(np.rint(points), self.seed.coords)
            self.assertLessEqual(np.max(abs(points - self.seed.coords)), .4900001)
        np.testing.assert_allclose(results["smooth"], self.seed.coords, atol=1e-10)
        self.ct[:] = 5
        results = self.suggest()[1]
        np.testing.assert_allclose(results["combined"], results["mask"])

    def test_reject_bad_frame_id_and_seed(self):
        options = self.suggest()
        with self.assertRaises(ValueError):
            sidecar(self.name, self.skeleton, options, [2])
        self.skeleton.origin_zyx = (0, 0, 0)
        with self.assertRaises(ValueError):
            sidecar(self.name, self.skeleton, options)
        self.seed.name = "approved"
        with self.assertRaises(ValueError):
            self.suggest()

    def test_reject_bad_path_and_missing_foreground(self):
        self.seed.edges[0] = [0, 3]
        with self.assertRaises(ValueError):
            self.suggest()
        self.seed.edges[0] = [0, 1]
        self.mask[:] = 0
        with self.assertRaises(ValueError):
            self.suggest()

    def test_reference_ties_fail(self):
        refs = np.repeat(self.seed.coords, 2, axis=0)
        ids = np.tile([0, 1], len(self.seed))
        self.assertEqual(fixed(cKDTree(refs), ids, self.seed, self.seed.coords),
                         {"fixed_at2": 0, "endpoints_at2": 0})

    def test_vc3d_absolute_xyz(self):
        try:
            import vc3d_fiber_format
        except ImportError:
            self.skipTest("optional Villa parser absent")
        doc = sidecar(self.name, self.skeleton, self.suggest())
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "vc3d"
            transfer(doc, dest)
            record = json.loads(next(dest.glob("*.json")).read_text())
            xyz = np.asarray(record["line_points"])
            np.testing.assert_array_equal(np.rint(xyz[0]), [2498, 1528, 13527])
            self.assertGreater(xyz[0, 2], 13527.)
            with self.assertRaises(FileExistsError):
                transfer(doc, dest)


if __name__ == "__main__":
    unittest.main()
