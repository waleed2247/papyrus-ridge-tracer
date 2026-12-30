"""Tests for rim width, radius order, native validity and original-neighbour checks."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
if __package__:
    from . import anchors
else:
    import anchors


def square():
    i,j = np.indices((93,93))
    yes = np.ones_like(i,dtype=bool)
    return SimpleNamespace(xyz=np.stack([i,j,0*i],axis=-1),valid=yes.copy(),trusted=yes.copy())


class TestAnchors(TestCase):
    def test_opening(self):
        mesh = square()
        mesh.trusted[35:58,35:58] = False
        record,pts = anchors._first(mesh,46,46)
        self.assertEqual(record,dict(weak_r15=0,first_radius=15,rim_size=432))
        self.assertEqual(set(np.abs(pts[:,:2]-46).max(axis=1)),{12,13,14,15})

    def test_stop_after_first_target_rim(self):
        mesh = square()
        mesh.trusted[46,61] = False
        mesh.trusted[46,70] = False
        record,pts = anchors._first(mesh,46,46)
        self.assertEqual(record,dict(weak_r15=1,weak_r18=1,weak_r21=0,first_radius=21,
                                     rim_size=43**2-35**2))
        self.assertEqual(set(np.abs(pts[:,:2]-46).max(axis=1)),{18,19,20,21})

    def test_complete_and_bounded(self):
        mesh = square()
        mesh.valid[46,46] = False
        record,pts = anchors._first(mesh,46,46)
        self.assertIsNone(pts)
        self.assertEqual(record['outcome'],'no_target_rim')
        self.assertEqual(record['weak_r45'],'incomplete')
        mesh.valid[:] = True
        mesh.trusted[:] = False
        record,pts = anchors._first(mesh,20,20)
        self.assertIsNone(pts)
        self.assertEqual(record['weak_r21'],'edge')
        self.assertEqual(record['weak_r15'],432)

    def test_tally_union_and_tolerance(self):
        gaps = np.array([[30,60],[45,10],[42,35],[44,32]],float)
        ok = np.array([True,False,False,True])
        opposed = np.array([True,False,True,True])
        with patch.object(anchors,'_measure',return_value=(gaps,ok,opposed)) as check:
            out = anchors._support('points','a','b')
            check.assert_called_once_with('points','a','b',2.399,host_diagonal=True)
            self.assertEqual(out,dict(weak_neighbour=2,not_bracketed=1,below_30um=1,
                                      any_failure=2,min_gap_um=10,outcome='neighbour_hold'))
        with patch.object(anchors,'_measure',return_value=(gaps[:1],ok[:1],opposed[:1])):
            self.assertEqual(anchors._support('points','a','b')['outcome'],'supported_rim')
