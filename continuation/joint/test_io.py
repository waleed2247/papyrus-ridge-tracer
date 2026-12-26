"""Synthetic I/O and guide geometry tests. No network access."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from grow import CELL, read_seed, write_mesh
from guide import distance, choose


class IOTests(unittest.TestCase):
    def test_plane(self):
        y,x = np.indices((40,80))
        q = np.stack((x,y,x*0+5),2)
        d = distance([[40.5,20.5,5],[39,20,7],[36,20,9],[82,43,5]],q)
        np.testing.assert_allclose(d,[0,2,5,5])
        self.assertEqual(choose(dict(joint=q,wide=q),[41,13,5])[0],'wide')
        self.assertEqual(choose(dict(joint=q,wide=q+[0,0,8]),[41,13,5])[0],'joint')
        with self.assertRaises(ValueError):
            distance([[1,1,0]],q*0)
        with self.assertRaises(ValueError):
            choose(dict(joint=q),[0,0,np.nan])

    def test_seed(self):
        y,x = np.indices((40,40))
        q = (np.stack((x,y,x*0),2)*CELL+11).astype('<f4')
        with TemporaryDirectory() as d:
            p = Path(d)/'seed.tifxyz'
            write_mesh(p,q)
            np.testing.assert_array_equal(read_seed(p),q)
            with self.assertRaises(FileExistsError):
                write_mesh(p,q)
            (p/'meta.json').write_text('{}')
            with self.assertRaises(ValueError):
                read_seed(p)
            with self.assertRaises(ValueError):
                write_mesh(Path(d)/'bad',-q)


if __name__=='__main__':
    unittest.main()
