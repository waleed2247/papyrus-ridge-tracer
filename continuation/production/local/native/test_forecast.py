"""Synthetic planes and local cache tests. No real CT or network requests."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import forecast as f


def plane(m=12,pitch=9.596):
    step=47.46/pitch
    i,j=np.mgrid[:m,1-m:1+m]
    xyz=np.stack((610+j*step,610+i*step,np.full_like(i,640)),axis=-1).astype('<f4')
    z=np.arange(128)*2+.5+512
    values=np.rint(180*np.exp(-.5*((z-640)/3.)**2)).astype(np.uint8)
    ct=np.broadcast_to(values[:,None,None],(128,128,128)).copy()
    return xyz,ct


def header(scan):
    meta=dict(shape=list(f.SCANS[scan][1]),chunks=[128]*3,dtype='|u1',fill_value=0,
              order='C',filters=None,dimension_separator='/',compressor=None,zarr_format=2)
    return json.dumps(meta,indent=2).encode()


class Forecast(unittest.TestCase):
    def test_pitch(self):
        old=f.edge.CELL
        for scan in ('139','332'):
            pitch=f.SCANS[scan][0]
            xyz,ct=plane(pitch=pitch)
            seed=xyz[:,:12].copy()
            for q in f.forecast(seed,ct,[256]*3,2,pitch):
                self.assertEqual(q.dtype,xyz.dtype)
                np.testing.assert_array_equal(q[:,:12],seed)
                np.testing.assert_allclose(q,xyz,atol=.01,rtol=0)
            self.assertEqual(f.edge.CELL,old)

    def test_abstentions(self):
        xyz,ct=plane()
        for q in f.forecast(xyz[:,:12],ct,[1000]*3,2,9.596):
            self.assertTrue((q[:,12:]==-1).all())

    def test_inputs(self):
        xyz,ct=plane()
        s=xyz[:,:12]
        for v in (s.astype(int),s[:,:11],np.ones_like(s),s*np.nan):
            with self.assertRaises(ValueError):
                f.forecast(v,ct,[256]*3,2,9.596)
        with self.assertRaises(ValueError):
            f.required(s,'other')

    def test_footprints(self):
        for m in (36,38,40):
            q=plane(m)[0][:,:m]
            for scan in ('332','139'):
                keys=f.required(q,scan)
                self.assertEqual(keys[0],f.HEADER)
                self.assertGreater(len(keys),1)
                self.assertEqual(len(set(keys)),len(keys))

    def test_pins_and_wrong_scan(self):
        xyz,ct=plane()
        seed=xyz[:,:12]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            key='1_2_2_2'
            self.assertEqual(f.required(seed,'332'),[f.HEADER,key])
            with patch.object(f,'fetch',side_effect=AssertionError('offline')):
                with self.assertRaises(FileNotFoundError):
                    f.stage(seed,d,None,'332')
            (d/f.HEADER).write_bytes(header('332'))
            (d/key).write_bytes(ct.tobytes())
            pins=f.stage(seed,d,None,'332')
            self.assertEqual(pins[key],sha256(ct).hexdigest())
            for q in f.from_cache(seed,d,pins,'332'):
                np.testing.assert_allclose(q,xyz,atol=.01,rtol=0)
            with self.assertRaises(ValueError):
                f.stage(seed,d,None,'139')
            with self.assertRaises(ValueError):
                f.stage(seed,d,{},'332')
            (d/key).write_bytes(bytes(ct.size))
            with self.assertRaises(ValueError):
                f.stage(seed,d,pins,'332')
            (d/key).write_bytes(b'truncated')
            with self.assertRaises(ValueError):
                f.stage(seed,d,None,'332')

    def test_opt_in(self):
        xyz,ct=plane()
        with tempfile.TemporaryDirectory() as tmp:
            def fake(scan,key):
                return header(scan) if key==f.HEADER else ct.tobytes()
            with patch.object(f,'fetch',side_effect=fake):
                p=f.stage(xyz[:,:12],tmp,None,'332',download=True)
            self.assertEqual(p,f.stage(xyz[:,:12],tmp,p,'332'))


if __name__=='__main__':
    unittest.main()
