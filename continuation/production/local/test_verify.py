"""Generated examples only. No benchmark data required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

import numpy as np
from verify import inspect, load


class Integrity(TestCase):
    def setUp(self):
        x, y = np.indices((7,9))
        self.grid = np.stack((x+1,y+1,1+x*0),axis=-1).astype(float)

    def test_no_change_with_old_fold(self):
        q = self.grid.copy()
        q[5:] = q[3:1:-1]
        r = inspect(q,q)
        self.assertEqual(r['old_folds'],8)
        self.assertEqual(r['new_folds'],0)
        self.assertEqual(r['changed'],0)
        self.assertEqual(r['area_ratio_min'],'')
        self.assertEqual(r['seam_edges'],0)

    def test_new_fold_and_reversals(self):
        q = self.grid.copy()
        q[:,6:] = q[:,4:1:-1]
        r = inspect(self.grid,q)
        self.assertEqual(r['new_folds'],6)
        self.assertEqual(r['reversals'],36)
        self.assertEqual(r['normal_turn_max_deg'],180)
        self.assertEqual(r['severe_strain'],0)

    def test_one_shift(self):
        q = self.grid.copy()
        q[3,4,2] += 1
        r = inspect(self.grid,q)
        self.assertEqual((r['changed'],r['triangles'],r['seam_edges']),(1,6,6))
        self.assertEqual(r['seam_step_vox'],1)
        self.assertAlmostEqual(r['seam_max_ratio'],np.sqrt(2))
        self.assertAlmostEqual(r['area_ratio_max'],np.sqrt(3))
        self.assertEqual((r['new_folds'],r['reversals'],r['severe_strain']),(0,0,0))

    def test_stretch_without_area_change(self):
        q = self.grid * [4,0.25,1]
        r = inspect(self.grid,q)
        self.assertEqual((r['min_stretch'],r['max_stretch']),(0.25,4))
        self.assertEqual((r['area_ratio_min'],r['area_ratio_max']),(1,1))
        self.assertEqual(r['severe_strain'],96)

    def test_new_collapse(self):
        q = self.grid.copy()
        q[2,3] = q[3,3]
        r = inspect(self.grid,q)
        self.assertEqual(r['new_collapsed_edges'],1)
        self.assertEqual(r['new_degenerate_faces'],2)
        self.assertEqual(inspect(q,q)['new_collapsed_edges'],0)
        self.assertEqual(inspect(q,self.grid)['touched_degenerate_faces'],2)

    def test_registration(self):
        q = np.pad(self.grid.astype('<f4'),((1,1),(1,1),(0,0)),constant_values=-1)
        v = q[:,:,0]>0
        k = v.copy()
        k[:,4:] = False
        s = v & ~k
        seed = q[k].reshape(7,3,3)
        with TemporaryDirectory() as d:
            path = Path(d)/'synthetic.npz'
            np.savez(path,Q=q,VQ=v)
            old, pin = load(path,seed,k,s)
            self.assertTrue(np.array_equal(old,self.grid))
            with self.assertRaises(ValueError):
                load(path,seed,k,s,'wrong')
            for key,val in [((1,1,1),2),((0,0,0),1),((2,5,0),np.nan)]:
                new = q.copy()
                new[key] = val
                np.savez(path,Q=new,VQ=v)
                with self.assertRaises(ValueError):
                    load(path,seed,k,s)
            np.savez(path,Q=q,VQ=k)
            with self.assertRaises(ValueError):
                load(path,seed,k,s)


if __name__=='__main__':
    main()
