"""Synthetic regression tests. No network, CT archive or study labels required."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import tifffile

import bridge
import volume


PAIR = np.array([[1000., 1000., 1000.], [1480., 1000., 1000.]])


def ridge():
    """A sinusoidal sheet with transverse tilt and a second, separate ridge."""
    phase = np.linspace(0., np.pi, 121)
    y = np.arange(89)
    z = np.arange(-20, 21)
    centre = 44 + 10*np.sin(phase)[None, :, None] + .25*z[:, None, None]
    ct = 3 + 190*np.exp(-.5*((y - centre)/1.8)**2)
    ct += 120*np.exp(-.5*((y - 20)/2)**2)
    return ct.astype('f')


class BridgeTests(unittest.TestCase):
    def test_frame_and_endpoints(self):
        pair = np.array([[500., 600., 700.], [800., 400., 780.]])
        g = bridge.grid(pair)
        np.testing.assert_allclose(g[20, [0, -1], 44], pair)
        u = pair[1] - pair[0]
        v = g[20, 0, 45] - g[20, 0, 44]
        w = g[21, 0, 44] - g[20, 0, 44]
        basis = np.stack((u / np.linalg.norm(u), v/4, w/4))
        np.testing.assert_allclose(basis @ basis.T, np.eye(3), atol=1e-10)
        self.assertAlmostEqual(np.linalg.det(basis), 1.)
        np.testing.assert_allclose(bridge.grid(pair[::-1]), g[:, ::-1, ::-1])

    def test_invalid_geometry(self):
        for end in ([0, 0, 0], [10, 0, 0], [1700, 0, 0], [20, 0, 90], [np.nan, 0, 0]):
            with self.subTest(end=end), self.assertRaises(ValueError):
                bridge.frame([[0, 0, 0], end])

    def test_curved_sheet_with_neighbour_and_tilt(self):
        surface, valid, stable = bridge.predict(ridge(), PAIR)
        self.assertTrue(valid and stable)
        self.assertEqual(surface.shape, (21, 61, 3))
        np.testing.assert_array_equal(surface[10, [0, -1]], PAIR)
        # Known peak expressed in native voxels. The fitted route is discrete.
        expected = 1000 + 40*np.sin(np.linspace(0, np.pi, 61))
        np.testing.assert_allclose(surface[10, :, 1], expected, atol=12, rtol=0)
        np.testing.assert_allclose(surface[-1, :, 1]-surface[0, :, 1], 40, atol=5)
        np.testing.assert_allclose(surface[:, 0, 2], np.arange(920, 1081, 8))
        np.testing.assert_allclose(surface[10, :, 0], np.arange(1000, 1481, 8))

    def test_zero_and_incomplete_ct(self):
        ct = np.zeros((41, 121, 89), dtype='f')
        with self.assertRaises(ValueError):
            bridge.predict(ct[:, :-1], PAIR)
        ct[1, 5, 4] = np.nan
        with self.assertRaises(ValueError):
            bridge.predict(ct, PAIR)
        ct.fill(0)
        _, valid, stable = bridge.predict(ct, PAIR)
        self.assertFalse(valid or stable)

    def test_flat_nonzero_ct_has_no_ridge(self):
        ct = np.full((41, 121, 89), 12, dtype='f')
        _, valid, stable = bridge.predict(ct, PAIR)
        self.assertFalse(valid or stable)

    def test_missing_ct_emits_no_candidate(self):
        ct = np.zeros((41, 121, 89), dtype='f')
        with TemporaryDirectory() as tmp, patch.object(volume, 'preload', return_value={}), \
                patch.object(volume, 'sample', return_value=ct):
            out = Path(tmp)/'result'
            bridge.run(PAIR.ravel(), Path(tmp)/'cache', out)
            report = json.loads((out/'report.json').read_text())
            self.assertFalse(report['valid'] or report['stable'])
            self.assertFalse((out/'candidate.tifxyz').exists())

    def test_tifxyz_roundtrip(self):
        xyz = bridge.grid(PAIR)[::2, ::2, 44].astype('<f4')
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/'example.tifxyz'
            bridge.write_mesh(root, xyz)
            read = np.stack([tifffile.imread(root/(k+'.tif')) for k in 'xyz'], -1)
            np.testing.assert_array_equal(read, xyz)
            self.assertEqual(read.dtype, np.dtype('<f4'))
            meta = json.loads((root/'meta.json').read_text())
            self.assertEqual(meta['scale'], [.125, .125])
            self.assertEqual(meta['volume'], '20251211183505')
            self.assertEqual(meta['level'], 0)
            self.assertEqual(meta['voxel_um'], 2.399)
            self.assertEqual(meta['status'], 'review only')
            self.assertEqual(meta['bbox'], [[1000, 1000, 920], [1480, 1000, 1080]])
            with self.assertRaises(FileExistsError):
                bridge.write_mesh(root, xyz)
            xyz[0, 0, 0] = -1
            with self.assertRaises(ValueError):
                bridge.write_mesh(Path(tmp)/'bad.tifxyz', xyz)


class VolumeTests(unittest.TestCase):
    @patch.object(volume, 'SIDE', 8)
    def test_xyz_to_zyx_and_subvoxel_interpolation_across_chunks(self):
        # The points straddle an X chunk boundary. The containing Z and Y
        # chunks have distinct indices. Intensities encode all three axes.
        low_xyz = np.array([[7.75, 10.25, 17.5], [8.125, 11.5, 18.25]])
        native = low_xyz * 4 + 1.5
        self.assertEqual(volume.keys(native), [(2, 1, 0), (2, 1, 1)])
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            pins = {}
            for i in (0, 1):
                z, y, x = np.indices((8, 8, 8))
                raw = (5*(z+16) + 2*(y+8) + 3*(x+8*i)).astype('u1').tobytes()
                key = f'2_1_{i}'
                (cache/key).write_bytes(raw)
                pins[key] = sha256(raw).hexdigest()
            result = volume.sample(cache, native, pins)
            np.testing.assert_allclose(result, low_xyz @ [3, 2, 5], atol=1e-6)
            (cache/'2_1_1').write_bytes(bytes(8**3))
            with self.assertRaises(ValueError):
                volume.sample(cache, native, pins)

    def test_reject_outside_scan_or_nonfinite(self):
        for p in ([1.49, 20, 50], [8, 8, np.inf], [20, 20, (volume.SHAPE[0]-1)*4+1.5]):
            with self.subTest(p=p), self.assertRaises(ValueError):
                volume.keys(np.array([p]))


if __name__ == '__main__':
    unittest.main()
