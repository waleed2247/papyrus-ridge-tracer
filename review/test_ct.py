"""Offline tests for intensity views using a synthetic coordinate ramp only."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from inspect_ct import inspect, sections
from to_nml import export


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cube = p = Path(tmp.name)
        self.meta = dict(cube="s5_00300_00200_00100_64", origin_zyx=[300, 200, 100],
                         shape=[64]*3, voxel_size_um=7.91)
        (p / "meta.json").write_text(json.dumps(self.meta))
        self.labels = a = np.zeros((64,)*3, np.int32)
        a[32, 31, 2:62] = 5
        a[33, 31, 32] = 7
        np.save(p / "labels.npy", a)
        self.pack("mask", a > 0)
        self.pack("unresolved", a == 7)
        self.nml = p / "test.nml"
        export(p, p, self.nml, "synthetic")
        self.ct = p / "synthetic.npy"
        z, y, x = np.ogrid[:64, :64, :64]
        np.save(self.ct, (10000*z + 100*y + x).astype(np.int32))
        self.args = dict(cube=p, run=p, nml=self.nml, ct=self.ct, out=p / "test.html",
                         volume="synthetic", seed=1, origin_zyx=[300, 200, 100],
                         voxel_um=7.91, source="synthetic", confirm_aligned=True)

    def pack(self, stem, mask):
        np.savez(self.cube / (stem + ".npz"), packed=np.packbits(mask), shape=mask.shape)

    def test_orthogonal_pixels(self):
        p = self.cube
        raw, states = sections(p, p, self.ct, self.labels.shape, 5,
                               np.array([[32, 31, 2], [32, 31, 61]]), np.array([[32, 31, 32]]))
        self.assertEqual(raw[0, :, 32, 32].tolist(), [323132]*3)
        self.assertEqual(raw[0, :, 33, 33].tolist(), [323233, 333133, 333232])
        self.assertEqual(states[0, :, 33, 32].tolist(), [0, 3, 3])
        self.assertEqual(states[0, :, 0, 0].tolist(), [4, 0, 4])
        inspect(**self.args)
        html = self.args["out"].read_text()
        self.assertIn('"source": "synthetic"', html)
        self.assertIn("SYNTHETIC INTENSITY FIXTURE", html)
        with self.assertRaises(FileExistsError):
            inspect(**self.args)

    def test_reject_misregistration_and_unsafe_path(self):
        for changes in [dict(volume="other"), dict(origin_zyx=[100, 200, 300]),
                        dict(voxel_um=8), dict(confirm_aligned=False), dict(seed=99)]:
            with self.assertRaises(ValueError):
                inspect(**(self.args | changes))
        self.pack("unresolved", self.labels > 0)
        with self.assertRaisesRegex(ValueError, "edge"):
            inspect(**self.args)
        np.save(self.ct, np.zeros((64, 64, 63)))
        with self.assertRaisesRegex(ValueError, "full matching"):
            inspect(**self.args)
        self.assertFalse(self.args["out"].exists())


if __name__ == "__main__":
    unittest.main()
