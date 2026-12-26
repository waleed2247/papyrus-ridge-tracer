import unittest
from unittest.mock import patch
import numpy as np

from guides import geometry,route,chain
from cards import section

class TestHands(unittest.TestCase):
    def test_centred(self):
        for n in [5,15,31,63,121]:
            v=np.zeros((n,89))
            v[:,44]=140
            y=route(v)
            self.assertTrue(np.all(y==44))

    def test_anchor_preservation(self):
        a=np.array([[650.,400.,312.],[910.,430.,312.],[1210.,440.,313.]])
        def ridge(cache,p,pins):
            x=np.broadcast_to(np.arange(89),p.shape[:3])
            return (150*np.exp(-.5*(x-44)**2)).astype('f')
        with patch('volume.preload',return_value={}), patch('volume.sample',side_effect=ridge):
            line=chain(a,None)
            for x in a:
                self.assertEqual(int((line==x).all(1).sum()),1)
        with patch('volume.preload',return_value={}),patch('volume.sample',return_value=np.zeros((9,65,89))):
            with self.assertRaises(ValueError):
                chain(a,None)

    def test_cut(self):
        mesh=np.array([[[0,0,0],[4,0,0]],[[0,1,2],[4,1,2]]],float)
        seg=section(mesh,1)
        self.assertEqual(seg.shape,(2,2,3))
        self.assertTrue(np.all(seg[:,:,1]==.5))
        self.assertTrue(np.all(seg[:,:,2]==1))
        self.assertEqual(section(mesh,4).size,0)

    def test_reject(self):
        with self.assertRaises(ValueError):
            geometry([[1.,1.,1.],[1.,1.,35.]])

class ConfirmTests(unittest.TestCase):
    def test_inclusive_threshold(self):
        from confirm import hybrid
        a=np.array([[1000.,1000.,1000.],[1135.,1000.,1000.],[1271.,1000.,1000.]])
        with patch('confirm.chain',return_value=a[1:]) as ct:
            path=hybrid(a,None)
            ct.assert_called_once()
            np.testing.assert_equal(np.array(ct.call_args.args[0]),a[1:])
        for point in a:
            self.assertEqual(int(np.sum(np.all(path==point,axis=1))),1)

    def test_bad_coordinates(self):
        from confirm import hybrid
        for x in [0.,-1.,float('nan'),100.,15761.]:
            with self.assertRaises(ValueError):
                hybrid([[100.,100.,100.],[x,100.,100.]],None)
