"""Check CT reader geometry, eligibility, order and exclusion of hidden columns."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import reader


class ReaderTests(unittest.TestCase):
    def test_click(self):
        # Draw one valid point on a rotated section and emulate the CSV rounding.
        a = .83
        basis = np.array([[np.cos(a), np.sin(a), 0], [0, 0, 1],
                          [-np.sin(a),np.cos(a),0]])
        origin = np.array([600, 770, 580])
        routine = (None,origin,basis,None,None)
        ct = np.ones((1,reader.HEIGHT,reader.WIDTH))
        ct[0,reader.Y0,reader.X0+144] = np.nan
        with patch.object(reader,'_inputs',return_value=routine),patch.object(reader,'_slices',return_value=ct):
            for uvw in [(140,0,0), (155,0,0), (0,147,0), (135,52,0)]:
                pos = np.round(origin+uvw@basis,6)
                self.assertTrue(reader.validate_mark('.', '.', 'example', pos))
            for uvw in [(139,0,0), (156,0,0), (-143,0,0), (144,0,0),
                        (146.01,0,0), (145,0,4), (145,0,.01)]:
                with self.assertRaises(ValueError):
                    reader.validate_mark('.', '.', 'example', np.round(origin+uvw@basis,6))

    def test_order(self):
        def data(work,pred,patch):
            return dict(patch=patch)
        with TemporaryDirectory() as d,patch.object(reader,'panel',side_effect=data):
            dest = Path(d)/'one.html'
            second = Path(d)/'two.html'
            ids = ['example_a','example_b','example_c']
            reader.build('.', '.', ids, dest, 123)
            reader.build('.', '.', ids[::-1], second, 123)
            self.assertEqual(dest.read_bytes(),second.read_bytes())
            with self.assertRaises(ValueError):
                reader.build('.', '.', ids+ids, Path(d)/'three.html', 1)
            with self.assertRaises(FileExistsError):
                reader.build('.', '.', ids, dest, 123)

    def test_approved_only(self):
        with TemporaryDirectory() as d,patch.object(reader,'EXT',Path(d)):
            row,col=np.indices((40,80))
            q = np.stack((col*5+100,row*5+100,row*0+600),axis=-1).astype('<f4')
            pin=sha256(q[:,:40].tobytes()).hexdigest()
            (Path(d)/'pilot4500.csv').write_text('patch,start_sha256\nsample,'+pin+'\n')
            (Path(d)/'ct4500.json').write_text('{}')
            view=np.indices((reader.HEIGHT,reader.WIDTH))[1].astype(float)
            def slices(*args):
                return np.stack([view]*len(reader.OFFSETS))
            vals=[]
            with patch.object(reader, '_slices', side_effect=slices):
                for value in (500, np.nan):
                    q[:,40:]=value
                    np.savez(Path(d)/'sample.npz',wide=q)
                    vals.append(reader.panel(d,d,'sample'))
                self.assertEqual(vals[0],vals[1])
                q[:,0]=0
                np.savez(Path(d)/'sample.npz',wide=q)
                with self.assertRaises(ValueError):
                    reader.panel(d,d,'sample')


if __name__=='__main__':
    unittest.main()
