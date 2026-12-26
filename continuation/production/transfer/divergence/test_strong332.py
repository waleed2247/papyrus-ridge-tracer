import unittest
from decimal import Decimal
from diverge332 import HERE, load
from strong332 import summarize


class Strong(unittest.TestCase):
    def test_switches(self):
        rows=load(HERE/'decisions.csv')
        points={r['case']:int(r['crossed']) for r in rows}
        self.assertEqual(sum(points.values()),18)
        records=load(HERE/'switches.csv')
        self.assertEqual(len(records),43*6)
        for r in records:
            requested=points[r['case']]
            self.assertEqual(int(r['requested']),requested)
            if requested:
                d=Decimal(r['smooth_distance'])-Decimal(r['wide_distance'])
                self.assertGreater(abs(d-3),Decimal('1e-8'))
                self.assertEqual(r['selected'],'wide' if d>3 else 'smooth')
            else:
                self.assertFalse(r['smooth_distance'] or r['wide_distance'])
                self.assertEqual(r['selected'],'smooth')
        self.assertEqual([{k:str(v) for k,v in r.items()} for r in summarize(rows,records)],
                         load(HERE/'strong.csv'))

    def test_budget(self):
        control=load(HERE/'strong.csv')
        self.assertEqual([int(r['requests']) for r in control[1:7]],[18]*6)
        ceiling=Decimal(control[-1]['area'])
        for r in control:
            self.assertLessEqual(Decimal(r['area']),ceiling)
