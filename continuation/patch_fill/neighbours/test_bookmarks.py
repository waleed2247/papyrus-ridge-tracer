import unittest
from .bookmarks import collections


class TestBookmarks(unittest.TestCase):
    def test_all(self):
        d=collections()
        self.assertEqual(d['vc_pointcollections_json_version'],'1')
        self.assertEqual(len(d['collections']),30)
        for i,g in d['collections'].items():
            self.assertEqual(list(g['points']),[i])
            self.assertEqual(set(g['points'][i]),{'p','wind_a','creation_time'})
            self.assertTrue(all(x>=0 for x in g['points'][i]['p']))
            self.assertIn(g['points'][i]['wind_a'],(69.,70.,71.))

    def test_first_example(self):
        g=collections(290)['collections']
        self.assertEqual(len(g),3)
        self.assertEqual([x['points'][i]['p'] for i,x in g.items()],
                         [[7606.125,16159.375,7483.25],[7584.5,16083.5,7477.0],
                          [7557.0,15968.375,7468.375]])
        self.assertRaises(ValueError,collections,121)
