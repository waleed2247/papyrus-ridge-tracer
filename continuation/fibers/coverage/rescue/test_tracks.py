"""Run with the pinned OneSheet link_windings.py and optionally the original handoff and return roots."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import tifffile

import track_overlay as ex

LINK, ROOTS = None, []


def cache(root, points, winds):
    axis = root/'axis.json'
    axis.write_text(json.dumps({'control_points':[{'z':0,'y':100,'x':100}]}))
    w = root/'windings'
    w.mkdir()
    # OneSheet samples every third numbered point.
    np.savez(w/'band_test.npz', zyx=np.repeat(points,3,axis=0))
    np.savez(w/'wind.npz', wind=np.repeat(winds,3), sense=1)
    return axis


def grid(root, key, pts):
    folder = root/'patches'/key
    folder.mkdir(parents=True)
    (folder/'meta.json').write_text('{}')
    for i,k in enumerate('zyx'):
        tifffile.imwrite(folder/(k+'.tif'), np.array(pts,dtype='f4')[:,i][None,:])


class TestCoverage(unittest.TestCase):
    def test_region(self):
        key = dict(case='0139_w058__04_extend_side_k40_s40__L0',patch='demo',mode='test')
        items = []
        for i in range(10):
            for j in range(20):
                state,vote = ('agree',-1) if j<10 else ('miss','')
                if j>=10 and i<3:
                    state,vote = 'dissent',-2
                items.append(('demo',13+i,3+j,state,vote,-1))
        whole,seed,growth = ex.regions(items,key)
        self.assertEqual((whole['seen'],seed['seen'],growth['seen']),(130,100,30))
        self.assertEqual((whole['used'],growth['used'],growth['sparse']),(0,1,1))
        self.assertEqual((growth['winding'],growth['agree_with_patch']),(-2,0))
        with self.assertRaises(ValueError):
            list(ex.regions(items[:-1],key))

    def test_cutoff(self):
        from track_study import checks
        r = dict(vertices=200,seen=100,target_cut='pass',winding='pass',agreement=1,
                 local6=120,seed6=40,cutter='pass',size=40)
        self.assertFalse(checks(r)['review'])
        self.assertTrue(checks(dict(r,seen=99))['review'])
        self.assertTrue(checks(dict(r,target_cut='flag'))['review'])
        self.assertTrue(checks(dict(r,cutter='flag'))['review'])
        with self.assertRaises(ValueError):
            checks(dict(r,seen=210))


class TestExport(unittest.TestCase):
    def setUp(self):
        if LINK is None:
            self.skipTest("run with link_windings.py")

    def test_votes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            xyz = [[100+10*i, 101, 80] for i in range(40)]
            xyz[1][1] = 99  # crosses the angle seam, raw winding 6 maps to 5
            extra = [[90,100,80], [500,100,80], [520,100,80], [-1,-1,-1]]
            grid(root,'a',xyz+extra)
            grid(root,'b',[[110,100,300]])
            grid(root,'c',xyz[37:39])
            grid(root,'d',xyz[:29])
            axis = cache(root, xyz+[[500,100,84],[515,100,300]],
                         [5,6]+[5]*36+[4,4,1,1])
            rows, reports = ex.replay(LINK,root,axis)
            self.assertEqual(reports,[('a',.95,5,1,40),('b',0.,0,0,0),
                                      ('c',.5,4,0,2),('d',1.,5,0,29)])
            self.assertEqual(rows[1],('a',0,1,'agree',5,5))
            self.assertEqual(rows[38],('a',0,38,'dissent',4,5))
            self.assertEqual(rows[40:44],[('a',0,40,'outside','',5),
                                           ('a',0,41,'miss','',5),
                                           ('a',0,42,'outside','',5),
                                           ('b',0,0,'miss','','')])

    def test_handoff_with_synthetic_tracks(self):
        if len(ROOTS)!=2:
            self.skipTest('provide both the handoff root and returned table root to test real grids')
        grids, returned = ROOTS
        total = 0
        all_rows = []
        with tempfile.TemporaryDirectory() as tmp:
            for window in ex.PINS:
                table = returned/window/'linked/patches.csv'
                expected = ex.inputs(grids/window,table)
                root = Path(tmp)/window
                root.mkdir()
                (root/'patches').symlink_to((grids/window/'patches').resolve(),target_is_directory=True)
                patches = sorted((root/'patches').iterdir())
                pts = np.concatenate([LINK.vertices(p,1,99999) for p in patches])
                axis = cache(root,pts[::13],np.arange(len(pts[::13])) % 3)
                rows, summary = ex.replay(LINK,root,axis)
                self.assertEqual([r[0] for r in summary],[r['patch'] for r in expected])
                self.assertEqual(len(set(r[:3] for r in rows)),len(pts))
                total += len(rows)
                all_rows.extend(rows)
                # Synthetic data do not reproduce the real returns. No export should be accepted.
                with self.assertRaisesRegex(ValueError,'mismatch'):
                    ex.checked(LINK,root,table,axis)
            out = Path(tmp)/'synthetic-only'
            keys = ex.labels(returned.with_suffix('.csv'))
            ex.write_outputs(all_rows,keys,out)
            page = (out/'index.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('<article>'),52)
            self.assertEqual(page.count('<rect '),18960)
            self.assertEqual(len((out/'regions.csv').read_text().splitlines()),157)
        self.assertEqual(total,18960)


if __name__ == '__main__':
    if len(sys.argv)>1:
        LINK = ex.upstream(Path(sys.argv[1]))
    ROOTS = list(map(Path,sys.argv[2:]))
    unittest.main(argv=sys.argv[:1],verbosity=2)
