import unittest

import numpy as np

from transfer import extent, s, branch
from transfer_score import count, tally


class TransferTests(unittest.TestCase):
    def test_fixed_and_long(self):
        pts = np.array([[100,100,100],[100,300,90],[100,300,110]])
        self.assertEqual(extent(pts),300)
        pts[1:,1] = 401
        with self.assertRaises(ValueError):
            s.frame(pts)
        self.assertEqual(extent(pts),376)
        _,_,uv = s.frame(pts,376)
        self.assertTrue(np.allclose(uv[1:,0],325))
        self.assertEqual(extent(np.ones((3,3))),0)
        for bad in [299,301,300.0,902]:
            with self.assertRaises(ValueError):
                s.frame(pts,bad)

    def test_longer_keeps_scale(self):
        z,x,y=np.ogrid[:25,:377,:161]
        image = 60+0*z+0*x+80*np.exp(-((y-80)/4)**2)
        points=np.array([[24,80],[325,80],[325,104]])
        fit=branch.predict(image,points,376)
        self.assertTrue(fit['strong'])
        self.assertEqual(fit['vote'],branch.NAMES[0])
        self.assertEqual(fit['trace'][-1][0],376)
        with self.assertRaises(ValueError):
            branch.predict(image,points)

    def test_matched_baselines(self):
        a,b = branch.NAMES
        r = [dict(scan='0139',fixed=m,longer=m,key=m) for m in (a,b)]
        r.append(dict(scan='1451',fixed='none',longer=b,key=b))
        summary=tally(r)
        self.assertTrue(summary['0139']['fixed']['beats_both'])
        self.assertFalse(summary['primary'])
        self.assertTrue(summary['secondary'])
        self.assertEqual(count(r,'fixed')['always_on_called'][b],1)
        self.assertEqual(count(r,'fixed')['always_on_all'][b],2)
        self.assertEqual(count(r,'fixed')['open'],1)
