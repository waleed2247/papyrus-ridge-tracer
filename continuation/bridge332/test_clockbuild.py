"""Synthetic input and allocation tests. No participant records."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import clockbuild
import local_editor
import clockscore
from test_clockscore import fixture

class PacketTests(unittest.TestCase):
    def test_counterbalance(self):
        a,b=[list(clockbuild.schedule(v)) for v in (1,2)]
        self.assertEqual(len(a),26)
        self.assertEqual(len({(r['line'],r['side']) for r in a}),26)
        self.assertEqual(sum(r['practice'] for r in a),2)
        for u,v in zip(a,b):
            for name in ['id','line','side','practice']:
                self.assertEqual(u[name],v[name])
            self.assertNotEqual(u['method'],v['method'])
        for start in (2,14):
            block=a[start:start+12]
            self.assertEqual(len({r['line'] for r in block}),12)
            for side in 'HI':
                for m in ('guided','straight'):
                    self.assertEqual(sum(r['method']==m and r['side']==side for r in block),3)
        for x,y in zip(a[2:14],a[14:]):
            self.assertEqual(x['line'],y['line'])
            self.assertNotEqual(x['method'],y['method'])
            self.assertNotEqual(x['side'],y['side'])

    def test_public_fields_and_fallback(self):
        pair=np.array([[100.,90,100],[350,90,100]])
        def blank(cache,grid,pins):
            return np.zeros(grid.shape[:-1],dtype='f')
        with patch('volume.sample',side_effect=blank),patch('clockbuild.hybrid',side_effect=ValueError('insufficient CT support')):
            fits=clockbuild.make_item(pair,None,None)
        self.assertEqual(fits['guided'][0],fits['straight'][0])
        self.assertTrue(fits['guided'][1]['fallback'])
        self.assertEqual(set(fits['guided'][0]),{'image','points','width','scale'})
        with patch('volume.sample',side_effect=blank),patch('clockbuild.hybrid',side_effect=ValueError('changed data')):
            with self.assertRaises(ValueError):
                clockbuild.make_item(pair,None,None)

    def test_preset_threshold(self):
        key,r=fixture()
        for row in r['records']:
            row['ms']=1100 if int(row['id'])%2 else 1000
        self.assertEqual(clockscore.score(key,r)[0]['primary_decision'],'met')
        r['records'][3]['ms']=1001
        self.assertEqual(clockscore.score(key,r)[0]['primary_decision'],'missed')
        for row in r['records']:
            row['status']='skip'
        self.assertEqual(clockscore.score(key,r)[0]['primary_decision'],'undefined_zero_control')

    def test_editor_input(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'p.csv'
            for body in ['x,y,z\n2,3,4\n','x,y,z\n2,3,4\n3,4,inf\n','y,x,z\n2,3,4\n3,4,5\n','x,y,z\n'+'1,2,3\n'*34]:
                p.write_text(body)
                with self.assertRaises(ValueError):
                    local_editor.read(p)
            p.write_text('x,y,z\n10,20,30\n100,100,105\n')
            self.assertEqual(local_editor.read(p).shape,(2,3))
