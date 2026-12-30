"""Host compatibility and display-only gates, with constructed planes."""
from dataclasses import replace
import unittest
import numpy as np

from . import overlay, review
from .loader import MANIFEST
from .test_review import fixture


class TestOverlay(unittest.TestCase):
    def setUp(self):
        a,b,c,k = fixture('20260102150214',18,shift=5)
        self.target = replace(a, turn=71, hashes=MANIFEST['files']['w071'])
        self.args = self.target, replace(b,turn=70), replace(c,turn=72), k

    def test_draw(self):
        v = review(*self.args)
        q = overlay(self.target, v, 'point')
        np.testing.assert_array_equal(q.rc, [[15,15]])
        np.testing.assert_array_equal(q.before - q.preview, [[0,0,18]])
        self.assertFalse(q.before.flags.writeable)
        self.assertFalse(np.shares_memory(q.before, self.target.xyz))
        self.assertFalse(np.shares_memory(q.preview, v.previews['point']))

    def test_hold(self):
        self.target.trusted[1,0] = False
        v = review(*self.args)
        self.assertEqual(v.report['decision'],'HOLD')
        for flag in [False,1,'yes']:
            self.assertRaises(ValueError, overlay, self.target, v, 'ridge', diagnostic=flag)
        self.assertEqual(overlay(self.target, v, 'ridge', diagnostic=True).decision, 'HOLD')
        self.assertRaises(ValueError, overlay, self.target, review(*self.args, tear=True),
                          'ridge', diagnostic=True)

    def test_changed(self):
        v = review(*self.args)
        self.assertRaises(ValueError, overlay, replace(self.target, hashes={}), v, 'point')
        self.target.xyz[0,0,1] += 1
        self.assertRaises(ValueError, overlay, self.target, v, 'point')
        self.target.xyz[0,0,1] -= 1
        v.previews['point'][10,10,1] += 1
        self.assertRaises(ValueError, overlay, self.target, v, 'point')
