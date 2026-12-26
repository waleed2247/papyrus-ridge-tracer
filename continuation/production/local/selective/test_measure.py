import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from evaluate import blocks
from predict_review import queue
from trial_meshes import confirmed,weights


class Measures(unittest.TestCase):
    def test_no_credit_across_gap(self):
        arr=np.ones((4,6),np.uint8)
        arr[:,2]=0
        self.assertEqual(confirmed(arr,np.ones((3,5))),3)
        arr[:,0]=0
        self.assertEqual(confirmed(arr,np.ones((3,5))),0)
        with self.assertRaises(ValueError):
            confirmed(arr+1,np.ones((3,5)))

    def test_area_units(self):
        y,x=np.mgrid[:4,:6]
        q=np.stack([x*2,y*3,x*0],-1)
        np.testing.assert_allclose(weights(q),np.ones((3,5))*6*.009362**2)

    def test_interpolation_spill(self):
        raw=np.ones((46,1078,3))
        q=raw.copy()
        q[1,79*3:79*3+2,0]+=1
        self.assertEqual(blocks(q,raw,3),(2,2))
        q[0,39*3,1]+=1
        with self.assertRaises(ValueError):
            blocks(q,raw,3)

    def test_coordinates(self):
        raw=np.ones((16,360,3))
        q=raw.copy()
        q[8,135,2]+=1
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            queue(path,raw,q,dict(selected=[[False,False,True]],energy=[[0,0,1]]))
            with (path/'review.csv').open() as f:
                row,=csv.DictReader(f)
            self.assertEqual((row['column'],row['peak_column'],row['peak_row']),('120','135','8'))
