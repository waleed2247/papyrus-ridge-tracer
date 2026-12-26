import unittest
import numpy as np
from diverge332 import place, common


class Placement(unittest.TestCase):
    def setUp(self):
        i,j = np.indices((40,80),dtype=float)
        self.q = np.stack((i+1,j+1,np.ones_like(i)),axis=2)

    def test_earliest_and_ties(self):
        p = self.q.copy()
        p[:,51:,2] += 7
        p[:,62:,2] += 7
        self.assertEqual(place(self.q,p),dict(row=5,col=51,gap=7.,crossed=1))

    def test_fallback_and_tangent(self):
        p = self.q.copy()
        p[:,40:,1] += 55
        p[:,64:,2] += 5
        self.assertEqual(place(self.q,p),dict(row=5,col=64,gap=5.,crossed=0))

    def test_invalid(self):
        for value in (0.,np.nan,2.):
            p = self.q.copy()
            p[0,0,2] = value
            with self.assertRaises(ValueError):
                place(self.q,p)

    def test_masks(self):
        self.assertEqual(common(20,69).sum(),1479)
        self.assertEqual(common(5,45).sum(),1358)
        self.assertEqual(common(34,74).sum(),1358)


class Replay(unittest.TestCase):
    def test_tables(self):
        from diverge332 import HERE, load, summarize
        rows = load(HERE/'decisions.csv')
        points = load(HERE/'points.csv')
        for r,p in zip(rows,points,strict=True):
            self.assertEqual({k:r[k] for k in p},p)
            self.assertEqual(int(r['sites']),common(int(p['row']),int(p['col'])).sum())
        self.assertEqual([{k:str(v) for k,v in r.items()} for r in summarize(rows)],
                         load(HERE/'comparison.csv'))
