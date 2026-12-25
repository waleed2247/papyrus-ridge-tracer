"""Synthetic invariants for the optional thickness consistency shortlist."""
from pathlib import Path
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np
from consistent import choose_consistent, cost, export_consistent


class ConsistencyTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name)
        self.cube = "s1_00100_00200_00300_080"
        self.shape = (80, 80, 80)
        metadata = dict(cube=self.cube, origin_zyx=[100, 200, 300], shape=self.shape)
        (self.path/"meta.json").write_text(json.dumps(metadata))
        self.root = ET.Element("things")
        self.labels = np.zeros(self.shape, dtype=np.int32)
        for seed, label, z, span in [(1, 1, 12, 50), (2, 2, 28, 50),
                                     (3, 1, 44, 50), (4, 3, 60, 49)]:
            self.labels[z-2:z+3, 18:23, :] = label
            tree = ET.SubElement(self.root, "thing", id=str(seed),
                                 name=f"UNREVIEWED {self.cube} id={label} seed={seed}")
            nodes = ET.SubElement(tree, "nodes")
            for x in [*range(10, 10+span, 5), 10+span]:
                ET.SubElement(nodes, "node", x=str(300+x), y="220", z=str(100+z))
        self.labels[24:33, 16:25, 29:41] = 2
        np.save(self.path/"labels.npy", self.labels)

    def test_threshold_transform_order_and_label_deduplication(self):
        # Uniform thickness wins, exact 50 passes, duplicate ID and span 49 drop.
        rows = choose_consistent(self.root, self.path, self.path)
        self.assertEqual([r["seed"] for r in rows], [1, 2])
        self.assertEqual(rows[0]["span_vox"], 50)
        self.assertEqual(rows[0]["cost"], 0)
        self.assertGreater(rows[1]["cost"], rows[0]["cost"])

    def test_reject_wrong_label_and_zero_length(self):
        p = np.array([[12, 20, 10], [12, 20, 14], [12, 20, 18]])
        with self.assertRaises(ValueError):
            cost(p, 2, self.labels)
        with self.assertRaises(ValueError):
            cost(p[[0, 1, 1]], 1, self.labels)

    def test_export_preserves_identity_and_refuses_overwrite(self):
        source, out = self.path/"all.nml", self.path/"top.nml"
        ET.ElementTree(self.root).write(source)
        export_consistent(source, out, self.path, self.path, 1)
        self.assertEqual([e.get("id") for e in ET.parse(out).findall("thing")], ["1"])
        with self.assertRaises(FileExistsError):
            export_consistent(source, out, self.path, self.path, 1)
        self.assertEqual(len(ET.parse(source).findall("thing")), 4)


if __name__ == "__main__":
    unittest.main()
