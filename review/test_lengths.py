"""Small geometry, pairing and accounting checks. Use the pinned ScrollGT environment."""
from pathlib import Path
import unittest

import numpy as np

from length_evaluate import geometry, pair_geometry
from length_tables import pair_table, summary, read
from scan_windows import Choice


class LengthTests(unittest.TestCase):
    def test_arc_and_span(self):
        points=np.array([[1.,2.,0.],[1.,2.,3.],[1.,6.,3.]])
        self.assertEqual(geometry(points),(5.,7.))
        self.assertEqual(geometry(points[::-1]),(5.,7.))

    def test_dual_caliper(self):
        a=Choice(1,1,0,2,False,50.,2.)
        b=Choice(1,1,1,3,False,50.,1.)
        c=Choice(1,1,2,4,False,50.,0.)
        d=Choice(2,2,0,3,False,54.,0.)
        opts=[a,b,c,d]
        lengths={a:np.array([50.,60.]),b:np.array([50.,64.]),
                 c:np.array([51.,63.]),d:np.array([54.,60.])}
        self.assertEqual(pair_geometry([a],opts,lengths,'same_parent',[a]),[(1,c)])
        self.assertEqual(pair_geometry([a],opts,lengths,'unused',[a]),[])
        self.assertEqual(pair_geometry([a],opts,lengths,'baseline_crop',[a]),[(1,a)])

    def test_cardinality(self):
        a=Choice(1,1,0,3,True,53.,1.)
        b=Choice(2,2,0,3,True,55.,1.)
        c=Choice(3,3,0,3,True,54.,1.)
        d=Choice(4,4,0,3,True,51.,1.)
        opts=[a,b,c,d]
        lengths={q:np.array([q.span,q.span]) for q in opts}
        self.assertEqual(pair_geometry([a,b],opts,lengths,'unused',[a,b]),[(1,d),(2,c)])

    def test_no_strict_matches(self):
        item=dict(cube='x',reference_id=-1,strict=0,wide=0,arc=55,span=51,
                  integer_arc=55,integer_span=51)
        row=summary([item])
        self.assertEqual(row['hit_arc_sum'],0)
        self.assertEqual(row['hit_arc_p50'],'')
        self.assertEqual(pair_table([])['n'],0)

    def test_release_totals(self):
        path=Path(__file__).resolve().parents[1]/'scores/lengths/length_paths.csv'
        rows=read(path)
        pool=[r for r in rows if r['detector']=='native' and not r['cohort'].endswith('_dev')]
        for method,hits,arc in [('whole',227,22738),('scan',335,18255)]:
            s=summary([r for r in pool if r['method']==method])
            self.assertEqual((s['n'],s['strict']),(735,hits))
            self.assertEqual(round(s['hit_arc_sum']),arc)


if __name__=='__main__':
    unittest.main()
