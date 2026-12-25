"""Offline checks for native grid coordinates, triangle indexing and input guards."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from fetch_sheets import assemble, crop_grid, fingerprint, source


class TestSheets(unittest.TestCase):
    name = "s5_01000_02000_03000_256"
    first = "20251212105627-w052_20251212105627148_flatboi"

    def setUp(self):
        row, col = np.indices((3, 4))
        self.nodes = np.stack([1007 + 0*row, 2020 + 20*row, 3030 + 20*col], axis=-1).astype("f4")

    def test_frame_index_and_orientation(self):
        part = crop_grid(self.nodes, self.name)
        data = assemble(self.name, {self.first: part})
        self.assertEqual(len(data["mesh_zyx"]), 12)
        self.assertEqual(len(data["faces"]), 12)
        np.testing.assert_array_equal(data["triangles_zyx"][0], [[7,20,30], [7,20,50], [7,40,50]])
        np.testing.assert_array_equal(data["triangles_zyx"], data["mesh_zyx"][data["faces"]])
        np.testing.assert_array_equal(data["normal_zyx"], np.tile([1, 0, 0], (12, 1)))
        self.assertTrue((data["winding"] == 52).all())
        self.assertEqual(fingerprint(data), fingerprint(dict(reversed(list(data.items())))))

    def test_distinct_segments_do_not_share_vertices(self):
        part = crop_grid(self.nodes, self.name)
        other = self.first.replace("-w052", "-w053")
        d = assemble(self.name, {other: part, self.first: part})
        self.assertEqual(len(d["mesh_zyx"]), 24)
        self.assertGreater(d["faces"][12:].min(), d["faces"][:12].max())
        self.assertTrue((d["winding"] == d["segment_index"] + 52).all())

    def test_missing_values_remove_adjacent_cells(self):
        for missing in (-1., np.nan):
            nodes = self.nodes.copy()
            nodes[1, 1, 0] = missing
            points, triangles = crop_grid(nodes, self.name)
            self.assertEqual(len(triangles), 4)
            self.assertEqual(len(points), 6)

    def test_bounds_fold_and_gap_rejection(self):
        for z in (959, 1296):
            self.nodes[:, :, 0] = z
            self.assertIsNone(crop_grid(self.nodes, self.name))
        self.nodes[:, :, 0] = 960
        self.assertIsNotNone(crop_grid(self.nodes, self.name))
        folded = self.nodes[:2, :2].copy()
        folded[1] = folded[1, ::-1]
        self.assertIsNone(crop_grid(folded, self.name))
        self.nodes[:, 1, 2] += 100
        self.assertIsNone(crop_grid(self.nodes[:, :2], self.name))

    @patch("fetch_sheets.urllib.request.urlopen")
    def test_offline_cache_checks(self, net):
        record = {"files": {"meta.json": [2, "0"*64]}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                source(root, self.first, record, True)
            (root / self.first).mkdir()
            (root / self.first / "meta.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                source(root, self.first, record, False)
        net.assert_not_called()


if __name__ == "__main__":
    unittest.main()
