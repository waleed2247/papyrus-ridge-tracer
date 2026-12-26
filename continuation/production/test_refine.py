"""Offline tests with synthetic TIFXYZ surfaces and tiny, sparse M7 fixtures."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numcodecs
import numpy as np
from PIL import Image
import tifffile

import refine
from coherent import smooth
from snap import OFFSETS, samples


def digest(data):
    return hashlib.sha256(data).hexdigest()


class RefineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.level = self.root / '0'
        self.level.mkdir()
        self.codec = numcodecs.Blosc(cname='zstd', clevel=1)
        header = dict(zarr_format=2, shape=[20974, 6621, 6621], chunks=[192]*3,
                      dtype='|u1', compressor=self.codec.get_config(), filters=None,
                      order='C', fill_value=0, dimension_separator='/')
        (self.level / '.zarray').write_text(json.dumps(header))

    def tile(self, key, voxels):
        path = self.level / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.codec.encode(voxels))
        return digest(path.read_bytes())

    def plane(self):
        self.surface = self.root / 'input.tifxyz'
        self.surface.mkdir()
        self.known = self.root / 'known.png'
        self.area = self.root / 'area.png'
        self.out = self.root / 'output'
        self.meta = dict(format='tifxyz', volume='20250728140407', level=0,
                         scale=[9.362/47.46]*2)
        (self.surface / 'meta.json').write_text(json.dumps(self.meta))
        y, x = np.indices((16, 24))
        self.q = np.full((20, 30, 3), -1, dtype='<f4')
        self.q[1:17, 3:27] = np.stack((20+x/refine.SCALE, 40+y/refine.SCALE,
                                       np.full_like(x, 100)), axis=-1)
        for i, name in enumerate('xyz'):
            tifffile.imwrite(self.surface / (name+'.tif'), self.q[..., i])
        self.k = np.zeros(self.q.shape[:2], bool)
        self.k[1:17, 3:11] = True
        self.s = (self.q[..., 0] > 0) & ~self.k
        Image.fromarray(self.k.astype('uint8')*255).save(self.known)
        Image.fromarray(self.s.astype('uint8')).save(self.area)

    def run_cli(self, *args):
        paths = self.surface, self.known, self.area, self.level, self.out
        argv = ['refine.py', *map(str, paths), '--mode', 'smooth', *map(str, args)]
        with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()), \
                patch('fetch_support.urlopen', side_effect=AssertionError('network access')):
            refine.main()

    def test_smooth_round_trip_and_audit(self):
        self.plane()
        # The checked band measures a uniform +1 bias, the rest a +4 offset.
        block = np.zeros((192,)*3, dtype='u1')
        block[101, :, :58] = 255
        block[104, :, 58:] = 255
        pins = {'.zarray': digest((self.level / '.zarray').read_bytes()),
                '0/0/0': self.tile('0/0/0', block)}
        manifest = self.root / 'pins.json'
        manifest.write_text(json.dumps(pins))
        self.run_cli('--pins', manifest)
        out = refine.read(self.out / 'surface.tifxyz')
        report = json.loads((self.out / 'audit.json').read_text())
        foot = self.k | self.s
        np.testing.assert_array_equal(out[~self.s], self.q[~self.s])
        np.testing.assert_array_equal(out[..., :2], self.q[..., :2])
        dz = out[..., 2] - self.q[..., 2]
        self.assertTrue((dz[self.s] > 0).all())
        self.assertLess(dz[8, 11], dz[8, 26])
        self.assertLessEqual(dz.max(), 2)
        self.assertGreater(dz.max(), 1.9)
        self.assertEqual(report['support'], pins)
        self.assertEqual(report['seed_vertices'], self.k.sum())
        self.assertEqual(report['updated'], self.s.sum())
        self.assertEqual(report['bias_voxels'], 1)
        self.assertEqual(report['input_sha256'], digest(self.q[foot].tobytes()))
        self.assertEqual(report['output_sha256'], digest(out[foot].astype('<f4').tobytes()))
        with self.assertRaisesRegex(ValueError, 'fresh output'):
            self.run_cli()

    def test_missing_or_changed_support_leaves_no_output(self):
        self.plane()
        with self.assertRaisesRegex(ValueError, 'tile unavailable'):
            self.run_cli()
        manifest = self.root / 'pins.json'
        pins = {'.zarray': digest((self.level / '.zarray').read_bytes())}
        manifest.write_text(json.dumps(pins))
        with self.assertRaisesRegex(ValueError, 'footprint'):
            self.run_cli('--pins', manifest)
        pins['0/0/0'] = '0'*64
        manifest.write_text(json.dumps(pins))
        self.tile('0/0/0', np.zeros((192,)*3, dtype='u1'))
        with self.assertRaisesRegex(ValueError, 'changed M7 data'):
            self.run_cli('--pins', manifest)
        self.assertFalse(self.out.exists())

    def test_registration_and_masks(self):
        self.plane()
        for change in (dict(level=2), dict(volume='other'), dict(scale=[1, 1])):
            with self.subTest(change=change):
                (self.surface / 'meta.json').write_text(json.dumps(self.meta | change))
                with self.assertRaises(ValueError):
                    refine.read(self.surface)
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            refine.masks(self.known, self.known, self.q)
        with self.assertRaisesRegex(ValueError, 'left'):
            refine.masks(self.area, self.known, self.q)
        self.q[1, 3] = -1
        with self.assertRaisesRegex(ValueError, 'footprint'):
            refine.masks(self.known, self.area, self.q)

    def test_second_scan(self):
        from apply import apply
        self.plane()
        self.meta.update(volume='20251211183505',level=2,scale=[9.596/47.46]*2)
        (self.surface/'meta.json').write_text(json.dumps(self.meta))
        run=self.root/'run'
        run.mkdir()
        for f,dest in [(self.surface,'surface'),(self.known,'known.png'),(self.area,'area.png')]:
            f.rename(run/dest)
        with self.assertRaisesRegex(ValueError,'grid spacing'):
            apply(run,self.out,'139',self.level)
        with self.assertRaisesRegex(ValueError,'wrong M7'):
            apply(run,self.out,'332',self.level)
        zarray=self.level/'.zarray'
        hdr=json.loads(zarray.read_bytes())
        hdr['shape']=[8398,3941,3941]
        zarray.write_text(json.dumps(hdr))
        block=np.zeros((192,)*3,dtype='u1')
        block[101,:,:]=255
        self.tile('0/0/0',block)
        (run/'report.json').write_text(json.dumps(dict(growpatch_failed=None,covered=0)))
        with self.assertRaisesRegex(ValueError,'fully bridged'):
            apply(run,self.out,'332',self.level)
        (run/'report.json').write_text(json.dumps(dict(growpatch_failed=None,covered=1)))
        summary=apply(run,self.out,'332',self.level)
        self.assertEqual(summary['volume'],'20251211183505')
        self.assertEqual(summary['level'],2)
        self.assertEqual(summary['input_sha256'],summary['output_sha256'])
        np.testing.assert_array_equal(refine.read(self.out/'surface.tifxyz','332'),self.q)

    def test_ambiguous_profiles_do_not_vote(self):
        profiles = np.zeros((16, 24, len(OFFSETS)))
        profiles[:, :, abs(OFFSETS-1) <= .5] = 1
        profiles[:, 8:, abs(OFFSETS+3) <= .5] = 1
        delta, bias = smooth(profiles, 8)
        self.assertEqual(bias, 1)
        np.testing.assert_array_equal(delta, 0)
        profiles[:, :8, -1] = 1
        with self.assertRaisesRegex(ValueError, 'too few votes'):
            smooth(profiles, 8)

    def test_m7_xyz_trilinear_across_chunk_boundary(self):
        # Distinct XYZ fractions and two nonzero corners catch axis/order errors.
        block = np.zeros((192,)*3, dtype='u1')
        block[7, 11, 191] = 255
        pins = {'0/0/0': self.tile('0/0/0', block)}
        xyz = np.array([[191.25, 11.5, 7.75], [191., 11., 7.]])
        with self.assertRaises(FileNotFoundError):
            samples(self.level, xyz, {})
        block.fill(0)
        block[8, 11, 0] = 128
        pins['0/0/1'] = self.tile('0/0/1', block)
        used = {}
        expected = .75*.5*.25 + .25*.5*.75*128/255
        np.testing.assert_allclose(samples(self.level, xyz, used), [expected, 1])
        self.assertEqual(used, pins)
        with self.assertRaisesRegex(ValueError, 'outside'):
            samples(self.level, np.array([[-.1, 11., 7.]]), {})


if __name__ == '__main__':
    unittest.main()
