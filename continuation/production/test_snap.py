import unittest
import numpy as np
from snap import snap


class Update(unittest.TestCase):
    def setUp(self):
        y,x=np.indices((24,50))
        self.q=(np.stack((x,y,x*0),-1)+100).astype('<f4')

    def test_fixed_and_eligible(self):
        q,b=snap(self.q,16,lambda xyz: (abs(xyz[:,2]-101)<=.8).astype(float))
        self.assertEqual(b,1)
        np.testing.assert_array_equal(q,self.q)
        def shifted(xyz):
            z=xyz[:,2]
            return (abs(z-100-3*(xyz[:,0]>=116))<=.8).astype(float)
        q,b=snap(self.q,16,shifted)
        np.testing.assert_array_equal(q[:,:16],self.q[:,:16])
        self.assertGreater(q[12,25,2],101.9)
        self.assertLessEqual(q[12,25,2],102.)

    def test_contacts(self):
        def contacts(xyz):
            z=xyz[:,2]
            return ((abs(z-100)<=.8)|((xyz[:,0]>116)&(abs(z-103)<=.8))).astype(float)
        q,b=snap(self.q,16,contacts)
        np.testing.assert_array_equal(q,self.q)
        with self.assertRaises(ValueError):
            snap(self.q,16,lambda xyz: np.zeros(len(xyz)))


if __name__=='__main__':
    unittest.main()
