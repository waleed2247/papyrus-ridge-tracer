import unittest
from pathlib import Path
import numpy as np
from branch import predict,NAMES
from sections import frame
from rank import ordered,rank

class Checks(unittest.TestCase):
    def test_frame(self):
        p=np.array([[100,100,100],[100,300,90],[100,300,110]])
        o,b,v=frame(p)
        np.testing.assert_allclose((p-o)@b.T,np.c_[v,[12]*3])
        np.testing.assert_allclose(v[0],[24,80])
        with self.assertRaises(ValueError):
            frame(np.ones((3,3)))

    def test_two_levels(self):
        z,x,y=np.ogrid[:25,:301,:161]
        image=30+0*z+0*x+105*np.exp(-((y-80)/4)**2)+140*np.exp(-((y-101)/4)**2)
        marks=np.array([[24,80],[230,80],[230,101]])
        out=predict(image,marks)
        self.assertTrue(out['strong'])
        self.assertEqual(out['vote'],NAMES[0])
        self.assertEqual(predict(image,marks[[0,2,1]])['vote'],NAMES[1])
        self.assertFalse(predict(image*0,marks)['strong'])
        image[0,0,0]=np.nan
        with self.assertRaises(ValueError):
            predict(image,marks)

    def test_queue_and_missing(self):
        obs=[{'nr':str(i),'goes with':name,'um from the sheet':'AndreasHad04 15; Abd Elilah 60',
              'agreement within 1 mm':1.} for i,name in enumerate([NAMES[0],NAMES[0],'none'])]
        ct={str(i):dict(vote=NAMES[v<0],strong=True,evidence=v) for i,v in enumerate([.95,-.95,.76])}
        r=rank(ct,obs)
        self.assertEqual([x['id'] for x in ordered(r)],['1','0'])
        self.assertEqual(r[1]['combined'],NAMES[0])
        self.assertEqual(r[2]['combined'],NAMES[0])
        with self.assertRaises(ValueError):
            rank(ct,obs[:-1])

if __name__=='__main__':
    unittest.main()
