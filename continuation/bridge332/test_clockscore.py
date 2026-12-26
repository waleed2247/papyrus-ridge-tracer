"""Synthetic checks for the clock trial. No packets, scans or real answers."""
import csv
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import clockscore as cs


def fixture():
    cases, records = [], []
    for j in range(26):
        p = [[1000 + 250*i, 600, 200 + 10*j] for i in range(5)]
        spans = [dict(pair=[a,b], initial=[a,b]) for a,b in zip(p,p[1:])]
        site = f'{j+1:02}'
        cases.append(dict(id=site, practice=j < 2, method=cs.METHODS[j % 2],
                          line=f'L{j+1 if j<2 else 2+j//2:02}', side='HI'[j%2],
                          ref=p, spans=spans))
        records.append(dict(id=site, status='done', ms=1000, hidden_ms=0,
                            events=[], final=[[],[],[],[]]))
    header = dict(packet='abc012', protocol=cs.PROTOCOL)
    return dict(**header, cases=cases), dict(**header, records=records)


def add(t, y, span=0, ms=30):
    return dict(ms=ms, op='add', span=span, t=t, y=y)


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.key, self.result = fixture()
        self.case = self.key['cases'][2]
        self.rec = self.result['records'][2]

    def test_full_score_timeout_skip_and_hidden(self):
        self.result['records'][0].update(ms=89000, status='skip')
        self.rec.update(status='timeout', ms=90000, events=[dict(op='hide', ms=500)],
                        hidden_ms=89500)
        self.result['records'][4]['status'] = 'skip'
        self.result['records'][3].update(events=[dict(op='hide',ms=30),dict(op='show',ms=230)],
                                        hidden_ms=200)
        summary, rows, paths = cs.score(self.key,self.result)
        a,b = summary['arms']['straight'],summary['arms']['guided']
        self.assertEqual((a['assigned'],a['skip'],a['done'],a['timeout']), (12,1,10,1))
        self.assertEqual(a['visible_ms'],11500)
        self.assertEqual(a['elapsed_ms'],101000)
        self.assertEqual((a['windows_passed'],a['spans_passed']), (10,40))
        self.assertAlmostEqual(a['window_mm_h'], 10*2.399*3600/101)
        self.assertEqual(b['elapsed_ms'],12000)
        self.assertEqual(b['visible_ms'],11800)
        self.assertEqual(b['windows_passed_fine'],12)
        self.assertAlmostEqual(b['span_mm_h'], 2.399*3600)
        self.assertEqual(len(rows),26)
        self.assertEqual(len(paths),23)
        self.assertNotIn('03', paths)

    def test_order_clear_undo_and_transverse_geometry(self):
        events = [add(.75,3),add(.50,11),add(.25,0,2),
                  dict(ms=80,op='clear',span=0),dict(ms=100,op='undo'),dict(ms=120,op='undo')]
        self.rec.update(events=events,final=[[[.50,11],[.75,3]],[],[],[]])
        row,path = cs.score_one(self.case,self.rec)
        self.assertEqual(row['final_points'],2)
        self.assertEqual((row['window_pass'],row['spans_pass']), (0,3))
        self.assertEqual((row['add'],row['undo'],row['clear']), (3,2,1))
        np.testing.assert_allclose(path[1], [1125,644,220])
        np.testing.assert_allclose(path[2], [1187.5,612,220])
        self.assertEqual(len(path),7)

    def test_rotated_oblique_span(self):
        a,b=[1000.,600.,220.],[1000.,850.,230.]
        self.case['spans'][0].update(pair=[a,b], initial=[a,b])
        self.case['ref'][1] = b
        _,path = next(cs.geometry(self.case,[[[.4,-3]],[],[],[]]))
        np.testing.assert_allclose(path[1], [1012,700,224])

    def test_clear_restores_exact_initial(self):
        self.case['spans'][0]['initial'] = [[1000,600,220],[1100,672,220],[1250,600,220]]
        self.rec.update(events=[add(.25,7),dict(ms=50,op='clear',span=0)])
        row,path = cs.score_one(self.case,self.rec)
        self.assertEqual(row['window_pass'],0)
        np.testing.assert_equal(path[1],[1100,672,220])

    def test_reject_history_corruption(self):
        for events in (
                [add(0,0)], [add(1,0)], [add(True,0)], [add(.1,float('nan'))],
                [add(.2,45)], [add(.2,0,4)], [add(.25,2),add(.25,-1)],
                [dict(op='undo',ms=0)], [dict(op='clear',ms=10,span=0)],
                [dict(op='show',ms=1)], [dict(op='hide',ms=30),add(.25,0)],
                [add(.25,0,ms=1001)], [add(.25,0,ms=60),dict(op='undo',ms=20)],
                [dict(op='other',ms=30)], [add(.1,3)]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                cs.replay(dict(self.rec,events=events))
        for changes in [dict(hidden_ms=123),dict(ms=-1),dict(ms=True),dict(status='pending'),
                        dict(status='timeout'),dict(ms=90000),dict(final=[[[]],[],[],[]])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                cs.replay(dict(self.rec,**changes))

    def test_invalid_packets(self):
        for changes in [dict(protocol='v2'),dict(packet='000'),dict(records=[]),
                        dict(records=self.result['records'][::-1])]:
            with self.assertRaises(ValueError):
                cs.score(self.key,dict(self.result,**changes))
        key = deepcopy(self.key)
        key['cases'][0]['ref'][1] = [1,2,3]
        with self.assertRaises(ValueError):
            cs.score(key,self.result)
        with TemporaryDirectory() as d:
            path = Path(d)/'bad.json'
            path.write_text('{"a":2,"a":3}')
            with self.assertRaises(ValueError):
                cs.load(path)

    def test_local_output_and_no_overwrite(self):
        with TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            root=Path(d)
            key, result, out = [root/x for x in ('key.json','return.json','out')]
            key.write_text(json.dumps(self.key))
            result.write_text(json.dumps(self.result))
            cs.run(key,result,out)
            self.assertEqual(json.loads((out/'summary.json').read_text())['scored'],24)
            with (out/'cases.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),26)
            xyz=np.loadtxt(out/'traces/03.csv',delimiter=',',skiprows=1)
            np.testing.assert_array_equal(xyz,self.case['ref'])
            with self.assertRaises(FileExistsError):
                cs.run(key,result,out)


if __name__=='__main__':
    unittest.main()
