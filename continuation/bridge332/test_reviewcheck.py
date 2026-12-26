"""Synthetic response fixtures. No human review files required."""
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from reviewcheck import audit


def panel(level):
    stream = BytesIO()
    Image.new('L', (4, 3), level).save(stream, 'PNG')
    return b64encode(stream.getvalue()).decode('ascii')


class ReviewCheck(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.response = self.base/'synthetic.csv'
        self.key = self.base/'key.csv'
        self.sites = [f'R{i:03}' for i in range(31, 36)]
        self.keys = [f'{k},{p}' for k, p in zip(self.sites, 'BABBA')]
        self.rows = [f'{k},{v},{int(i==3)},{i+1}.00' for i, (k,v) in
                     enumerate(zip(self.sites, ['B', 'B', 'Both', 'Neither', 'Uncertain']))]
        edge = [[0., 0.], [1., 1.]]
        self.cases = [dict(site=k, surface=[panel(22), panel(66)],
                           paths=[[[edge, edge]]*3, [[edge]]*3]) for k in self.sites]

    def run_audit(self):
        (self.base/'review.html').write_text(
            '<script>const cases='+json.dumps(self.cases)+', later=1;</script>')
        self.key.write_text('site,papyrus\n'+'\n'.join(self.keys)+'\n')
        self.response.write_text('site,choice,possible_face_drift,visible_s\n'+'\n'.join(self.rows)+'\n')
        return audit(self.base, self.response, 'synthetic')

    def test_decodes_independently_of_response_order(self):
        expected = self.run_audit()
        self.rows.reverse()
        self.assertEqual(expected, self.run_audit())
        a = expected['all']
        self.assertEqual(a['sites'], 5)
        self.assertEqual(a['exclusive_preferences'], {'papyrus_only': 1, 'sheetstack_only': 1})
        self.assertEqual(a['choices'], {'A': 0, 'B': 2, 'Both': 1, 'Neither': 1, 'Uncertain': 1})
        self.assertEqual(a['possible_face_drift_flags'], 1)
        self.assertEqual(a['visible_seconds'], {'total': 15, 'median': 3, 'below_5_seconds_count': 4})
        self.assertEqual(a['choices_by_papyrus_side']['A']['B'], 1)
        sensitivity = expected['excluding_first_three_displayed']
        self.assertEqual(sensitivity['sites'], 2)
        self.assertEqual(sensitivity['visible_seconds']['total'], 9)
        self.assertTrue(all(k not in json.dumps(expected) for k in self.sites))

    def test_cues_ties_and_packaged_key(self):
        (self.base/'coordinator').mkdir()
        self.key = self.base/'coordinator'/'key.csv'
        self.cases[0]['surface'] = [panel(2)]*2
        result = self.run_audit()['exploratory_method_cues']
        self.assertEqual(result['mean_grayscale_of_flat_render'],
                         {'papyrus_greater': 2, 'sheetstack_greater': 2, 'equal': 1})
        self.assertEqual(result['number_of_mesh_segments_across_three_XY_cuts'],
                         {'papyrus_greater': 2, 'sheetstack_greater': 3, 'equal': 0})

    def test_incomplete_demo_sensitivity(self):
        self.cases, self.rows, self.keys = self.cases[:3], self.rows[:3], self.keys[:3]
        sensitivity = self.run_audit()['excluding_first_three_displayed']
        self.assertEqual(sensitivity['sites'], 0)
        self.assertIsNone(sensitivity['visible_seconds']['median'])

    def test_bad_response(self):
        original = self.rows[:]
        for bad in ('R031,X,0,2', 'R031,Pending,0,2', 'R031,B,2,2', 'R031,B,0,NaN',
                    'R031,B,0,-1', 'R031,B,0,0.00', 'R031,B,0,2,extra', 'R031,B,0',
                    'R032,B,0,2', 'R099,B,0,2', 'R200,B,0,2'):
            self.rows = [bad]+original[1:]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_audit()
        self.rows = original[1:]
        with self.assertRaises(ValueError):
            self.run_audit()

    def test_tampered_key_or_viewer(self):
        self.keys[0] = 'R031,A'
        with self.assertRaises(ValueError):
            self.run_audit()
        self.keys[0] = 'R031,B'
        self.cases.reverse()
        with self.assertRaises(ValueError):
            self.run_audit()
        self.cases.reverse()
        self.cases[0]['paths'][1] = [[[[0, 1], [2, float('nan')]]]]*3
        with self.assertRaises(ValueError):
            self.run_audit()
