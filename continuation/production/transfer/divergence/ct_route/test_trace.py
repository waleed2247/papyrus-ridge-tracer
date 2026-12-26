import unittest
import numpy as np
from trace import predict,ribbon,walk
from catalog import start


class TestTrace(unittest.TestCase):
    def test_flat(self):
        z,x,y=np.ogrid[-8:9,0:385,-128:129]
        a=0*z+0*x+20+120*np.exp(-(y/3)**2)+175*np.exp(-((y-16)/3)**2)
        p=np.array([3000,4500,500])
        q=predict(a,p,0,'1451')
        self.assertEqual(q.shape,(5,193,3))
        self.assertTrue(np.array_equal(q[2,0],p))
        self.assertTrue(np.all(q[:,:,1]==4500))
        self.assertEqual(ribbon(q,'1451').shape[1],193)
        q[0,12,1]+=50
        self.assertEqual(ribbon(q,'1451').shape[1],12)

    def test_bend(self):
        x,y=np.ogrid[0:385,-128:129]
        v=19*np.sin(x/55)
        a=10+120*np.exp(-((y-v)/3)**2)
        track=walk(a)
        self.assertLess(np.max(abs(track-128-v[::2,0])),3)

    def test_independent_of_other_mark(self):
        p=np.array([100.,300,400])
        self.assertEqual(start([p,p+[50,2,0],p+120])[1],0)
        self.assertEqual(start([p,p+[50,2,0],p-300])[1],0)

    def test_margin_and_holes(self):
        from experiment import assess
        line=np.array([[0,0,0],[60,0,0],[90,0,0]])
        for a,b,target in [(2,5,'source'),(5,2,'other'),(4,2,'open'),(50,120,'open')]:
            ans=assess(line,np.array([[0,0,0],[70,a,0],[70,b,0]]),1.)
            self.assertEqual(ans[0],target)
        line[1]=-1
        self.assertEqual(assess(line,np.array([[0,0,0],[90,1,0],[90,15,0]]),1.)[0],'open')
