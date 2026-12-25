"""No network, external datasets or permission to overwrite inputs needed."""
import hashlib
import itertools
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from auto import automatic, AUTO_MODES
from local import flag, render
from mesh import measure, Surface
from track import DEPTH, STEPS, solve, displacements, unwrap


class Ribbons(unittest.TestCase):
    def test_global_minimum(self):
        rng = np.random.default_rng(47)
        for _ in range(6):
            cost = rng.uniform(size=(49, 65))
            cost[5:] = np.inf
            cost[5:, 32] = 0.
            h = rng.uniform(-4., 4., 49)
            used = rng.random(49) > .25
            cases = [(h, used, 0.), (h, used, .6)]
            result = solve(cost, cases)
            for x, (_, _, w) in zip(result, cases):
                def energy(z):
                    d = abs(np.diff(z))
                    return (cost[STEPS, z+32].sum() + (.12*d+.15*d**2).sum()
                            + w*(used * np.minimum(1., ((z-h)/6.)**2)).sum())
                best = np.inf
                for changes in itertools.product(range(-2, 3), repeat=4):
                    path = np.r_[0, np.cumsum(changes), np.zeros(44, dtype=int)]
                    if abs(path[4]) <= 2:
                        best = min(best, energy(path))
                self.assertAlmostEqual(best, energy(x), places=9)

    def test_seed_reversal(self):
        path = np.array([[0,0,0],[20,1,2],[18,1,5],[48,0,5]])
        z, ok = displacements(path, np.eye(3))
        self.assertEqual(ok.sum(), 21)
        self.assertEqual(z[20], 2.)

    def test_separable(self):
        # Two flat patches, first and second triangle sharing a diagonal.
        quad = np.array([[-5.,-5.,0.],[55.,-5.,0.],[-5.,5.,0.],[55.,5.,0.]])
        t = quad[[[0,1,2],[1,2,3]]]
        surface = Surface(np.concatenate((t, t+[0,0,16])), [4,4,5,5])
        anchor = surface.anchor(np.array([0.,0.,1.]))
        self.assertEqual(anchor[2], 4)
        truth = surface.scan(anchor[0], np.eye(3), anchor[2])
        self.assertIsNotNone(truth)
        self.assertTrue(truth[2].all())
        for length in (0, 7, 8, 48):
            pred = np.where(STEPS > 48-length, 16., 0.)
            self.assertEqual(measure(pred, *truth)["jump"], int(length >= 8))
        visible = truth[-1].copy()
        visible[-3] = False
        self.assertEqual(measure(np.where(STEPS > 40, 16., 0.), *truth[:2], visible)["jump"], 0)
        self.assertIsNone(surface.scan(np.array([0,0,1.]), np.eye(3), 4))
        self.assertIsNotNone(surface.scan(np.array([0,0,1.]), np.eye(3), 4, initial_limit=6))
        self.assertIsNone(surface.anchor(np.array([0.,0.,8.])))

    def test_review_flag(self):
        h = np.zeros((len(AUTO_MODES), 49))
        h[4, :7] = 8
        self.assertFalse(flag(h))
        h[4, 7] = 8
        self.assertTrue(flag(h))

    def test_local_roundtrip(self):
        ct = np.broadcast_to((np.abs(np.arange(96)-48)<3)[:,None,None], (96,)*3).astype("u1")*200
        p = np.array([[48.,48.,x] for x in (20, 32, 52, 72)])
        frame, (pred, _, _) = automatic(ct, p, p)
        self.assertEqual(pred.shape, (len(AUTO_MODES),49))
        self.assertFalse(pred.any())
        coords, pixels = unwrap(ct, p[0], frame, pred[0])
        self.assertTrue(np.allclose(pixels, 200))
        self.assertTrue(np.allclose(coords[:,4,2], 20+STEPS))
        self.assertIsNone(automatic(np.zeros_like(ct), p, p)[1])
        with tempfile.TemporaryDirectory() as root:
            src, doc, out = [Path(root)/k for k in ("ct.npy","centers.json","out")]
            np.save(src, ct)
            info = dict(cube="s5_3_2_1_96", origin_zyx=[3,2,1], method="combined",
                        status="UNREVIEWED", frame="cube_local_zyx", voxel_size_um=7.91,
                        nml_sha256="0"*64, ct_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                        paths=[dict(seed=12, original_zyx=p.tolist(), proposed_zyx=p.tolist())])
            doc.write_text(json.dumps(info))
            self.assertEqual(render(doc, src, out), dict(attempted=2, fitted=2, disagreements=0))
            with self.assertRaises(FileExistsError):
                render(doc, src, out)
            for key, value in (("ct_sha256","0"*64), ("origin_zyx",[1,2,3]), ("voxel_size_um",1.)):
                doc.write_text(json.dumps(dict(info, **{key:value})))
                with self.assertRaises(ValueError):
                    render(doc, src, Path(root)/"bad")
                self.assertFalse((Path(root)/"bad").exists())


if __name__ == "__main__":
    unittest.main()
