"""Small native-grid fixtures for all three supported metadata conventions."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from . import loader


class TestLoader(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()

    def save(self, name, array, **kwargs):
        Image.fromarray(array).save(self.folder / name, **kwargs)

    def fixture(self, source="start"):
        step = {"start": 20, "139": 16, "1667": 64}[source]
        r, c = np.indices((31, 31), dtype="f4")
        xyz = np.stack([5000 + c * step, 7200 + c * 0, 3700 + r * step], -1)
        xyz[0, 0] = -1
        for k, axis in enumerate("xyz"):
            self.save(axis + ".tif", xyz[:, :, k])
        meta = dict(format="tifxyz", type="seg", scale=[1 / step] * 2, area_cm2=1,
                    bbox=[[5000, 7200, 3700], [5000 + step*30, 7200, 3700 + step*30]])
        if source == "start":
            meta.update(volume="20260102150214-2.399um-0.2m-78keV-masked", winding=71,
                        grid="flat", grid_orientation={"z_direction_is_top_to_bottom": True},
                        name="PHerc0139 w071 slices 900-10700", area_vx2=1,
                        uuid="PHerc0139_w071_start_c47428d3",
                        source="villa spiral fit corrected by spiral-fit-repair")
            support, votes = np.ones_like(r), np.ones_like(r)
            support[0, 1:3] = [.04, .05]
            votes[0, 2:4] = [2, 0]
            self.save("support.tif", support)
            self.save("others_agree.tif", votes)
        else:
            mark = np.ones(r.shape, np.uint8)
            mark[0, :5] = np.arange(5)
            self.save("mark.tif", mark)
            if source == "139":
                meta.update(scroll="PHerc0139", layer="a", turn=64, uuid="PHerc0139_t064",
                            voxel_um=9.362, volume="20250728140407", steps_cm2=0, read_cm2=0,
                            in_doubt_cm2=0, over_holes_cm2=0)
            else:
                meta.update(scroll="PHerc1667", layer="a", turn=36, name="PHerc1667_t036",
                            uuid="test", voxel_um=2.399, volume="20251217075048",
                            marks={"1": "papyrus is near", "2": "over a hole",
                                   "3": "stretched", "4": "the number may be wrong"})
        (self.folder / "meta.json").write_text(json.dumps(meta))
        return meta, xyz

    def test_source_and_anchors(self):
        _, xyz = self.fixture()
        expected = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in self.folder.iterdir()}
        g = loader.load_grid(self.folder)
        self.assertEqual((g.turn, g.scan), (71, "20260102150214"))
        self.assertEqual(g.hashes, expected)
        np.testing.assert_array_equal(g.xyz, xyz)
        np.testing.assert_array_equal(g.valid[0, :4], [False, True, True, True])
        np.testing.assert_array_equal(g.trusted[0, :4], [False, False, True, False])
        np.testing.assert_array_equal(g.protected, ~g.valid)
        for a in (g.xyz, g.valid, g.trusted, g.protected):
            self.assertFalse(a.flags.writeable)

    def test_voluta(self):
        for key, scan in [("1667", "20251217075048"), ("139", "20250728140407")]:
            self.fixture(key)
            g = loader.load_grid(self.folder)
            self.assertEqual(g.scan, scan)
            np.testing.assert_array_equal(g.trusted[0, :5], [False, True, False, False, False])
            np.testing.assert_array_equal(g.protected, ~g.trusted)
        mark = np.ones((31, 31), np.uint8)
        for value in (1, 5):
            mark[0, 0] = value
            self.save("mark.tif", mark)
            self.assertRaises(ValueError, loader.load_grid, self.folder)

    def test_metadata(self):
        meta, _ = self.fixture()
        for key, bad in [("scale", [.05, .06]), ("winding", 70), ("level", 2),
                         ("volume", "20250728140407"), ("bbox", None),
                         ("grid_orientation", {"z_direction_is_top_to_bottom": 1})]:
            with self.subTest(key=key):
                (self.folder / "meta.json").write_text(json.dumps({**meta, key: bad}))
                self.assertRaises(ValueError, loader.load_grid, self.folder)

    def test_planes(self):
        for filename, bad in [("support.tif", -1), ("others_agree.tif", .5),
                              ("x.tif", -1), ("y.tif", np.inf), ("z.tif", np.nan)]:
            self.fixture()
            plane = np.ones((31, 31), np.float32)
            plane[2, 2] = bad
            self.save(filename, plane)
            self.assertRaises(ValueError, loader.load_grid, self.folder)
        _, xyz = self.fixture()
        for plane in [xyz[::-1, :, 2], xyz[1:, :, 2], xyz[:, :, 2].astype(np.int32)]:
            self.save("z.tif", plane)
            self.assertRaises(ValueError, loader.load_grid, self.folder)
        self.save("z.tif", xyz[:, :, 2], tiffinfo={274: 2})
        self.assertRaises(ValueError, loader.load_grid, self.folder)

    def test_directory(self):
        self.fixture()
        other = self.folder / "new.tif"
        other.touch()
        self.assertRaises(ValueError, loader.load_grid, self.folder)
        other.unlink()
        s = self.folder / "support.tif"
        s.unlink()
        self.assertRaises(ValueError, loader.load_grid, self.folder)
        s.symlink_to("others_agree.tif")
        self.assertRaises(ValueError, loader.load_grid, self.folder)

    def test_changed_while_reading(self):
        self.fixture()
        hashes = loader._hashes(self.folder)
        with patch.object(loader, "_hashes", side_effect=[hashes, {**hashes, "x.tif": "new"}]):
            self.assertRaisesRegex(ValueError, "changed", loader.load_grid, self.folder)


if __name__ == "__main__":
    unittest.main()
