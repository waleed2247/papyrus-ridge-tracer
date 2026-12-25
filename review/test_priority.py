"""Small deterministic checks of path order, model inputs and CT frame guards."""
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np
from fit_profiles import MASK_COLS, train
from local_priority import local
from priority import MODEL
from profile_rank import rank, features, sections, save_queue


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.shape = (64,)*3
        meta = dict(shape=self.shape, cube="s1_0_0_0_64", origin_zyx=[0, 0, 0])
        (self.root/"meta.json").write_text(json.dumps(meta))
        mask = np.zeros(self.shape, bool)
        mask[29:36, 29:36] = True
        self.ct = np.indices(self.shape)[2].astype("u1")
        np.savez(self.root/"mask.npz", packed=np.packbits(mask), shape=mask.shape)
        r = ET.Element("things")
        for i, label in enumerate((12, 12, 4), 1):
            t = ET.SubElement(r, "thing", id=str(i),
                              name=f"UNREVIEWED s1_0_0_0_64 id={label} seed={i}")
            nodes = ET.SubElement(t, "nodes")
            for x in range(0, 57, 8):
                ET.SubElement(nodes, "node", z="32", y=str(30 + i), x=str(x))
        self.path = self.root/"full.nml"
        ET.ElementTree(r).write(self.path)

    def test_modalities(self):
        a = features(self.path, self.root)
        b = features(self.path, self.root, self.ct)
        np.testing.assert_array_equal(a["X"], b["X"][:, :MASK_COLS])
        self.assertEqual(b["X"].shape, (3, 142))
        for mode, data in [("mask", a), ("ct", b)]:
            choices = rank(data, json.loads(MODEL.read_text())[mode])
            self.assertEqual({c["label"] for c in choices}, {12, 4})

    def test_orthogonal(self):
        p = np.array([[0., 0., 0.], [0., 0., 25.], [0., 0., 50.]])
        grid, _ = sections(p)
        rays = grid[:, 1:] - grid[:, :1]
        np.testing.assert_allclose(rays[:, :, 2], 0.)
        np.testing.assert_allclose(np.linalg.norm(rays[8], axis=1), np.repeat([1.5, 3, 5, 8], 12))

    def test_ties_and_identities(self):
        data = features(self.path, self.root)
        model = dict(weights=[0.]*MASK_COLS, mean=0., scale=1., intercept=0.)
        items = rank(data, model)
        self.assertEqual([r["seed"] for r in items], [1, 3])
        out = self.root/"selected.nml"
        save_queue(self.path, items[::-1], out)
        self.assertEqual([t.get("id") for t in ET.parse(out).findall("thing")], ["3", "1"])
        with self.assertRaises(FileExistsError):
            save_queue(self.path, items, out)

    def test_reject(self):
        with self.assertRaises(ValueError):
            train({"extra": None})
        for wrong in [self.ct[:-1], self.ct.astype("f4"), np.zeros_like(self.ct)]:
            with self.assertRaises(ValueError):
                features(self.path, self.root, wrong)
        with self.assertRaises(ValueError):
            local(None, None, self.root, name="s1_0_0_0_64", dataset="sample", voxel_um=1.,
                  confirm_aligned=True)


if __name__ == "__main__":
    unittest.main()
