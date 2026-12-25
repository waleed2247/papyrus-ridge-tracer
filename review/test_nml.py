"""Network-free regression tests with synthetic labels and no reference skeleton."""
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np

from to_nml import export, paths


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.labels = np.zeros((64,) * 3, np.int32)
        self.labels[1, 2, 2:62] = 8
        self.labels[4, 5:55, 6] = 9
        self.labels[7:57, 9, 11] = 10
        self.unknown = np.zeros_like(self.labels, bool)
        self.unknown[1, 2, 33] = True
        self.out = self.root / "sample.nml"
        self.meta = self.root / "meta.json"
        self.meta.write_text(json.dumps(dict(cube="s5_00300_00200_00100_64",
                                 origin_zyx=[300, 200, 100], shape=[64] * 3,
                                 voxel_size_um=7.91)))

    def save(self):
        np.save(self.root / "labels.npy", self.labels)
        for stem, mask in (("mask", self.labels > 0), ("unresolved", self.unknown)):
            np.savez(self.root / (stem + ".npz"), packed=np.packbits(mask), shape=mask.shape)

    def run_export(self):
        return export(self.root, self.root, self.out, "Demo & test")

    def test_axes_split_and_no_overwrite(self):
        self.save()
        stats = self.run_export()
        self.assertEqual(stats["source_ids"], 3)
        self.assertEqual(stats["trees"], 4)
        xml = ET.parse(self.out)
        self.assertEqual(xml.find("parameters/experiment").get("name"), "Demo & test")
        self.assertEqual(xml.find("parameters/scale").get("unit"), "micrometer")
        ends = []
        for tree in xml.findall("thing"):
            nodes = tree.findall("nodes/node")
            ends.append([tuple(int(n.get(k)) for k in "xyz") for n in (nodes[0], nodes[-1])])
        self.assertEqual(ends, [[(102, 202, 301), (132, 202, 301)],
                                [(134, 202, 301), (161, 202, 301)],
                                [(106, 205, 304), (106, 254, 304)],
                                [(111, 209, 307), (111, 209, 356)]])
        with self.assertRaises(FileExistsError):
            self.run_export()
        self.out.unlink()
        self.assertEqual(stats, self.run_export())

    def test_branched_sections_are_omitted(self):
        a = np.zeros((64, 4, 1), bool)
        a[:, 0, 0] = a[26:38, 3, 0] = a[26, :, 0] = True
        lines = list(paths(a, 24))
        self.assertEqual(len(lines), 2)
        self.assertLess(lines[0][-1, 0], 27)
        self.assertGreater(lines[1][0, 0], 37)

    def test_invalid_inputs_and_empty_result(self):
        self.unknown[:] = self.labels > 0
        self.save()
        with self.assertRaisesRegex(ValueError, "no qualifying seeds"):
            self.run_export()
        self.assertFalse(self.out.exists())
        self.unknown[0, 0, 0] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "uncertainty"):
            self.run_export()
        self.unknown[:] = False
        self.save()
        self.labels[2, 3, 4] = 20
        np.save(self.root / "labels.npy", self.labels)
        with self.assertRaisesRegex(ValueError, "foreground"):
            self.run_export()
        self.save()
        self.meta.write_text(self.meta.read_text().replace("00300", "00400"))
        with self.assertRaisesRegex(ValueError, "frame"):
            self.run_export()
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
