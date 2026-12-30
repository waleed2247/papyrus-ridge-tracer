"""End-to-end guards and behaviour on constructed planes, including a wrong sheet."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from . import Grid, review, isolated
from .core import _expand, digest
from .__main__ import save


def fixture(scan='20250728140407', displacement=0, shift=0):
    n,pitch,sep = (31,20,50) if scan=='20260102150214' else (11,16,12)
    def sheet(turn):
        # Each adjacent winding has its own indexing and a different origin.
        extra = shift if turn != 60 else 0
        r,c = np.indices((n+extra,n+extra),dtype='f4')
        x = np.stack((500+c*pitch-extra*7,600+r*pitch-extra*5,
                      np.full_like(r,500+(turn-60)*sep)),axis=-1)
        if turn==60:
            x[n//2,n//2,2] += displacement
        m = np.ones_like(r,dtype=bool)
        return Grid(x,m,m.copy(),~m,scan,turn)
    return sheet(60),sheet(59),sheet(61),(n//2,n//2)


class TestReview(unittest.TestCase):
    def test_unchanged(self):
        v = review(*fixture(shift=4))
        self.assertEqual(v.report['decision'],'KEEP')
        np.testing.assert_array_equal(v.original,v.selected_copy())
        self.assertFalse(v.report['automatic_write'])
        json.dumps(v.report,allow_nan=False)

    def test_repair_is_local_and_reversible(self):
        for scan,d in [('20250728140407',5),('20260102150214',18)]:
            g = fixture(scan,d,shift=5)
            before = g[0].xyz.tobytes()
            v = review(*g)
            self.assertEqual(v.report['selection'],'point')
            self.assertEqual(v.report['decision'],'REDRAW')
            self.assertEqual(len(v.deltas('point')),1)
            fresh = v.selected_copy()
            self.assertEqual(fresh[g[3]][2],500)
            self.assertEqual(fresh.dtype,np.float32)
            for p in v.deltas('point'):
                fresh[p['row'],p['column']] = p['before']
            self.assertEqual(fresh.tobytes(),before)
            fresh[:] = 0
            self.assertEqual(g[0].xyz.tobytes(),before)
            self.assertEqual(digest(v.original),v.report['window_sha256'])

    def test_out_of_scope_volumes(self):
        a = fixture()[0]
        for scan in ('20250521151220', '20261223155235'):
            with self.assertRaises(ValueError):
                replace(a, scan=scan)

    def test_bounded_multi_vertex_preview(self):
        a,b,c,k = fixture(shift=6)
        a.xyz[4:6,4:6,2] += 5
        v = review(a,b,c,k)
        self.assertEqual(v.report['decision'], 'REDRAW')
        self.assertIn(v.report['selection'], ('bend', 'ridge'))
        np.testing.assert_allclose(v.selected_copy()[...,2], 500, atol=.001)
        np.testing.assert_array_equal(a.xyz[4:6,4:6,2], 505)

    def test_point_mode(self):
        self.assertEqual(isolated(*fixture(),isolated_site=True).report['decision'],'KEEP')
        self.assertEqual(isolated(*fixture(displacement=5),isolated_site=True).report['decision'],'REDRAW')
        for flag in [False,1,np.bool_(True)]:
            with self.assertRaises(ValueError):
                isolated(*fixture(),isolated_site=flag)

    def test_nonplanar_native_extension(self):
        a = fixture('20260102150214')[0].xyz.copy()
        a[...,2] += np.linspace(0,3,len(a))[:,None]**2
        z = a[::3,::3].copy()
        z[2:9,2:9,2] -= 3
        q = _expand(a,z,3)
        self.assertTrue(np.array_equal(q[::3,::3],z))
        self.assertTrue(np.array_equal(q[:4],a[:4]))
        self.assertTrue(np.array_equal(q[:,-4:],a[:,-4:]))
        self.assertLess(np.max(abs(q-a)),3.1)

    def test_both_neighbours_required(self):
        a,b,c,k = fixture(displacement=5)
        for bad in [replace(c, trusted=c.trusted & False),replace(c,xyz=b.xyz),
                    replace(c, xyz=c.xyz+200)]:
            self.assertEqual(review(a,b,bad,k).report['decision'],'HOLD')
            self.assertEqual(isolated(a,b,bad,k,isolated_site=True).report['decision'],'HOLD')
        with self.assertRaises(ValueError):
            review(a,c,b,k)
        with self.assertRaises(ValueError):
            review(a,b,replace(c,scan='20251217075048'),k)
        with self.assertRaises(ValueError):
            replace(a,scan='unknown')

    def test_on_or_through_another_turn(self):
        for z in [10,12,15,-12,-14]:
            g=fixture(displacement=z)
            v=review(*g)
            self.assertEqual(v.report['decision'],'HOLD')
            self.assertEqual(isolated(*g,isolated_site=True).report['decision'],'HOLD')
            self.assertTrue(np.array_equal(v.selected_copy(),g[0].xyz))

    def test_rim_and_interior(self):
        g=fixture('20260102150214',18)
        g[0].trusted[1,7] = False
        v=review(*g)
        self.assertEqual(v.report['unchecked_anchors'],0)
        self.assertEqual(v.report['unchecked_rim'],1)
        self.assertEqual(v.report['decision'],'HOLD')
        g[0].protected[14,14]=True
        self.assertFalse(review(*g).previews)
        self.assertFalse(isolated(*g,isolated_site=True).previews)

    def test_cut_missing_or_incomplete(self):
        a,b,c,k=fixture()
        self.assertFalse(review(a,b,c,k,tear=True).previews)
        for flag in [0,1,None,np.bool_(True)]:
            with self.assertRaises(ValueError):
                review(a,b,c,k,tear=flag)
        for point in [(0,0),(-1,5),(5,True),(5,5.0)]:
            with self.assertRaises(ValueError):
                review(a,b,c,point)
        a.valid[k]=False
        a.trusted[k]=False
        self.assertFalse(review(a,b,c,k).previews)

    def test_output_paths_and_page(self):
        v=review(*fixture())
        with TemporaryDirectory() as temp:
            d=Path(temp)
            src=d/'mesh'
            src.mkdir()
            with self.assertRaises(ValueError):
                save(src/'bad',[(1,v)],[src])
            out=d/'ok'
            save(out,[(1,v)],[src])
            with self.assertRaises(ValueError):
                save(out,[(1,v)],[src])
            self.assertEqual({p.name for p in out.iterdir()},
                             {'report.json','diagnostics.json','review.html'})
            self.assertEqual(list(src.iterdir()),[])


if __name__=='__main__':
    unittest.main()
