"""Synthetic tests, with an optional local six-site timing and equivalence check.

From the project root, run each separately with OPENBLAS_NUM_THREADS=1.
    python -m continuation.patch_fill.neighbours.test_session reference SEGMENTS
    python -m continuation.patch_fill.neighbours.test_session session SEGMENTS
Use --host-diagonal on both for the spiral-fit-repair triangle convention.
Compare the fingerprint across the two processes, keeping both reports.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from . import session
from .core import Grid, review
from .distance import distances
from .loader import MANIFEST, _hashes, verified


class TestSession(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        artificial = {}
        r,c = np.indices((31,31), dtype='f4')
        for n in (69,70,71):
            p = self.root / f'w{n:03}'
            p.mkdir()
            y = 7200 + 50 * (n-70)
            meta = dict(format='tifxyz', type='seg', scale=[.05,.05], area_cm2=1,
                        bbox=[[5000,y,3700],[5600,y,4300]],
                        volume='20260102150214-2.399um-0.2m-78keV-masked', winding=n,
                        grid='flat', grid_orientation={'z_direction_is_top_to_bottom': True},
                        name=f'PHerc0139 w{n:03} slices 900-10700', area_vx2=1,
                        uuid=f'PHerc0139_w{n:03}_start_c47428d3',
                        source='villa spiral fit corrected by spiral-fit-repair')
            (p/'meta.json').write_text(json.dumps(meta), encoding='utf8')
            for name, v in [('x',5000+c*20),('y',r*0+y),('z',3700+r*20),
                            ('support',np.ones_like(r)),('others_agree',np.ones_like(r))]:
                Image.fromarray(v.astype('f4')).save(p/f'{name}.tif')
            artificial[p.name] = _hashes(p)
        self.enterContext(patch.dict(MANIFEST['files'],artificial))
        self.s = self.enterContext(session.SiteSession(self.root))

    def test_replay(self):
        for diagonal in (False, True):
            grids = [verified(self.root / f'w{n:03}') for n in (70,69,71)]
            full = review(*grids, (15,15), host_diagonal=diagonal)
            v = self.s.inspect(70,15,15,host_diagonal=diagonal)
            self.assertEqual(v.report,full.report)
            for name in full.previews:
                np.testing.assert_array_equal(v.previews[name],full.previews[name])
            with patch.object(session,'review',side_effect=AssertionError):
                v2 = self.s.inspect(70,15,15,host_diagonal=diagonal)
            v2.report['input_files'][0].clear()
            v2.previews['ridge'][10,10,0] += 1
            self.assertEqual(self.s.inspect(70,15,15,host_diagonal=diagonal).report,full.report)
            self.assertRaises(ValueError,self.s.overlay,v2,'ridge',diagnostic=True)
            self.assertRaises(ValueError,self.s.overlay,v,'ridge')
            self.s.overlay(v,'ridge',diagnostic=True)

    def test_tear_invalidates_previous_view(self):
        v = self.s.inspect(70,15,15)
        cut = self.s.inspect(70,15,15,tear=True)
        self.assertEqual(cut.report['decision'],'HOLD')
        self.assertFalse(cut.previews)
        self.assertRaises(ValueError,self.s.overlay,v,'ridge',diagnostic=True)
        self.assertRaises(ValueError,self.s.overlay,cut,'ridge',diagnostic=True)

    def test_content_changed_same_size_and_time(self):
        self.s.inspect(70,15,15,tear=True)
        p = self.root/'w069'/'support.tif'
        stat = p.stat()
        data = bytearray(p.read_bytes())
        data[-1] ^= 1
        p.write_bytes(data)
        os.utime(p,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        self.assertRaisesRegex(ValueError,'Changed source',self.s.inspect,70,15,15,tear=True)
        self.assertRaisesRegex(ValueError,'Session closed',self.s.inspect,70,15,15)

    def test_overlay_rechecks_neighbour(self):
        v = self.s.inspect(70,15,15)
        (self.root/'w071'/'others_agree.tif').unlink()
        self.assertRaises(ValueError,self.s.overlay,v,'ridge',diagnostic=True)

    def test_arguments(self):
        for val in [0,1,None,np.bool_(True)]:
            self.assertRaises(ValueError,self.s.inspect,70,15,15,tear=val)
            self.assertRaises(ValueError,self.s.inspect,70,15,15,host_diagonal=val)
        for args in [(68,15,15),(72,15,15),(70,14,15),(70,15,15.0),(True,15,15)]:
            self.assertRaises(ValueError,self.s.inspect,*args)
        self.s.close()
        self.assertRaises(ValueError,self.s.inspect,70,15,15)

    def test_wide_preview_restarts_full(self):
        q = np.zeros((31,31,3),'f4')
        fake = SimpleNamespace(previews={'ridge':q})
        with patch.object(session,'review',side_effect=[fake,'full']) as spy:
            value = session._inspect(*self.s._grids(70),(15,15),False,True)
            self.assertEqual(value,'full')
            self.assertEqual(spy.call_count,2)
            self.assertTrue(spy.call_args.kwargs['host_diagonal'])

    def test_long_face_straddles_slab(self):
        # The long crossing cell lies on the boundary of a 512-cell strip.
        r,c = np.indices((1100,256),dtype='f4')
        xyz = np.stack((c,r*0+10,r+(r>=512)*1000),axis=-1).astype('f4')
        mask = np.ones_like(r,dtype=bool)
        grid = Grid(xyz,mask,mask,~mask,'20260102150214',71)
        crop = session._RowIndex(grid).crop(950,1050)
        self.assertEqual(len(crop.xyz),513)
        for order in (1,-1):
            def nearest(g):
                return distances([[5.5,20,1000]],g.xyz[:,::order],g.valid[:,::order],
                                 g.trusted[:,::order],radius=50)
            for x,y in zip(nearest(grid),nearest(crop)):
                np.testing.assert_array_equal(x,y)
            self.assertEqual(nearest(crop)[0][0],10)


def benchmark(mode, segments, host_diagonal=False):
    """Compare the same geometry and verify matching reports and XYZ."""
    sites = [(70,876,1329), (71,1992,1761), (71,1707,1032), (71,2091,552),
             (71,1944,1908), (71,525,933)]

    def baseline():
        # Match the original six-site loader's reuse within each winding.
        for turn in (70,71):
            grids = [verified(segments/f'w{n:03}') for n in (turn,turn-1,turn+1)]
            for n,row,col in sites:
                if turn == n:
                    yield review(*grids,(row,col),host_diagonal=host_diagonal)
            del grids

    with session.SiteSession(segments) as cache:
        for attempt in (1,2):
            stamp = hashlib.sha256()
            t = perf_counter()
            views = (baseline() if mode == 'reference' else
                     (cache.inspect(*args,host_diagonal=host_diagonal) for args in sites))
            for v in views:
                stamp.update(json.dumps(v.report,sort_keys=True,allow_nan=False).encode())
                stamp.update(v.original.tobytes())
                for name,q in sorted(v.previews.items()):
                    stamp.update(name.encode())
                    stamp.update(q.tobytes())
            info = dict(mode=mode,pass_number=attempt,host_diagonal=host_diagonal,
                        seconds=round(perf_counter()-t,4),sha256=stamp.hexdigest())
            if sys.platform.startswith('linux'):
                import resource
                info['peak_rss_mib'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)
            print(json.dumps(info),flush=True)


if __name__ == '__main__':
    if len(sys.argv)==1:
        unittest.main()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('mode',choices=('reference','session'))
        parser.add_argument('segments',type=Path)
        parser.add_argument('--host-diagonal',action='store_true')
        args = parser.parse_args()
        benchmark(args.mode,args.segments,args.host_diagonal)
