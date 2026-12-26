"""Known planar counterfactuals for the locked local repair."""
import unittest
import numpy as np
from repair import proposal
from verify import inspect


class Proposal(unittest.TestCase):
    def setUp(self):
        i,j=np.indices((48,160))
        self.flat=np.stack((20+5*i,20+5*j,100+0*i),axis=2).astype('<f4')
        self.drift=self.flat.copy()
        self.drift[:,40:,2]+=12*np.clip((j[:,40:]-39)/5,0,1)

    def test_joint_support(self):
        p,data=proposal(self.drift,self.flat,self.flat)
        self.assertGreater(data['changed'],0)
        self.assertLess(abs(p[24,60,2]-100),1)
        self.assertTrue(np.array_equal(p[:,:40],self.drift[:,:40]))
        self.assertTrue(np.array_equal(p[:,136:],self.drift[:,136:]))
        report=inspect(self.drift,p)
        for key in ('new_folds','severe_strain','reversals','new_collapsed_edges'):
            self.assertEqual(report[key],0)

    def test_one_tracker_disagrees(self):
        for a,b in ((self.drift,self.flat),(self.flat,self.drift),(self.drift,self.drift)):
            p,_=proposal(self.drift,a,b)
            np.testing.assert_array_equal(p,self.drift)

    def test_missing(self):
        incomplete=self.flat.copy()
        incomplete[:,40:]=-1
        candidate,_=proposal(self.drift,incomplete,self.flat)
        np.testing.assert_array_equal(candidate,self.drift)
        incomplete[0,42,2]=5
        with self.assertRaises(ValueError):
            proposal(self.drift,incomplete,self.flat)

    def test_late_split(self):
        later=self.flat.copy()
        later[:,66:,2]+=12
        p,_=proposal(later,self.flat,self.flat)
        np.testing.assert_array_equal(p,later)

    def test_tangential_offset(self):
        shifted=self.flat.copy()
        shifted[:,40:,0]+=18
        p,_=proposal(self.flat,shifted,shifted)
        np.testing.assert_array_equal(p,self.flat)

    def test_seed_changed(self):
        changed=self.flat.copy()
        changed[10,39,1]+=1
        with self.assertRaises(ValueError):
            proposal(self.drift,changed,self.flat)

    def test_disconnected(self):
        band=self.drift.copy()
        band[:,60:88,2]=100
        p,_=proposal(band,self.flat,self.flat)
        self.assertGreater(np.max(abs(band[:,:60]-p[:,:60])),0)
        np.testing.assert_array_equal(p[:,88:],band[:,88:])
