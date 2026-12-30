"""No downloads. A v1.3 replay can be requested with RIDGE_START_PACK."""
from dataclasses import replace
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np

if __package__:
    from . import markers
else:
    import markers


def plane():
    r,c = np.indices((41,41), dtype='f4')
    xyz = np.stack((200+c*20, 900+r*3, 100+r*20+c*2), -1)
    mask = np.ones(r.shape, dtype=bool)
    return SimpleNamespace(xyz=xyz, valid=mask, trusted=mask.copy())


class Markers(unittest.TestCase):
    def marker(self, mesh, *, place=7, turn=70, point=(600,960,540), seen=None):
        return markers._locate(mesh, markers._bounds(mesh), (place, turn, 'leaves too', point),
                               {} if seen is None else seen)

    def test_search(self):
        mesh = plane()
        bounds = markers._bounds(mesh)
        rng = np.random.default_rng(139)
        for _ in range(50):
            ij = tuple(rng.integers(0,41,2))
            p = mesh.xyz[ij] + rng.uniform(-10,10,3)
            dist = np.linalg.norm(mesh.xyz-p,axis=-1)
            i,j,d,_ = markers._nearest(mesh,bounds,p)
            self.assertEqual((i,j),np.unravel_index(dist.argmin(),dist.shape))
            self.assertAlmostEqual(d,dist.min())
        self.assertIsNone(markers._nearest(mesh,bounds,(10,10,10)))
        self.assertEqual(self.marker(mesh,point=(10,10,10)).reasons,'marker_too_far')
        # Marker coordinates are XYZ, not the raw ordering of the CSV.
        swapped = self.marker(mesh,point=(540,960,600))
        self.assertNotEqual((swapped.row,swapped.column), (20,20))

    def test_skips_and_rim(self):
        mesh = plane()
        seen = {}
        first = self.marker(mesh, seen=seen)
        self.assertTrue(first.eligible)
        self.assertEqual((first.row, first.column), (20,20))
        repeat = self.marker(mesh, place=33, seen=seen)
        self.assertEqual(repeat.same_vertex_as, first.place)
        self.assertFalse(repeat.eligible)
        with self.assertRaises(ValueError):
            repeat.inspect(Mock())
        self.assertEqual(self.marker(mesh,turn=68).reasons,'missing_adjacent_winding')
        self.assertEqual(self.marker(mesh,point=(200,900,100)).reasons,'window_crosses_edge')
        mesh.trusted[6,6] = False
        self.assertEqual(self.marker(mesh).weak_rim_points,1)
        mesh.valid[6,6] = False
        self.assertEqual(self.marker(mesh).reasons,'incomplete_window')

    def test_other_sheet_and_missing(self):
        mesh = plane()
        mesh.xyz[0,0] = mesh.xyz[20,20] + [1,0,0]
        self.assertEqual(self.marker(mesh).reasons,'ambiguous_location')
        mesh.valid[0,0] = False
        self.assertTrue(self.marker(mesh).eligible)
        mesh.valid[:] = False
        self.assertEqual(self.marker(mesh).reasons,'marker_too_far')

    def test_source_changes(self):
        with TemporaryDirectory() as temp:
            f = Path(temp)/'places_to_check.csv'
            f.write_bytes(b'abc')
            pinned = sha256(b'abc').hexdigest()
            self.assertEqual(markers._read(f,pinned),'abc')
            f.write_bytes(b'abd')
            with self.assertRaises(ValueError):
                markers._read(f,pinned)
            with self.assertRaises(ValueError):
                markers.locate(temp)

    def test_native_session(self):
        row = self.marker(plane())
        session = Mock()
        report = dict(scan='20260102150214',turn=70,center_rc=[20,20],
                      triangulation='top_right_to_bottom_left',
                      automatic_write=False, window_sha256=row.window_sha256,
                      unchecked_rim=0, decision='HOLD', reasons=['missing'])
        session.inspect.return_value = SimpleNamespace(report=report)
        row.inspect(session,tear=True)
        session.inspect.assert_called_with(70,20,20,tear=True,host_diagonal=True)
        blocked = replace(row,place=44,eligible=False,reasons='duplicate_vertex')
        self.assertEqual(markers._batch([blocked,row],session),
                         [(44,'SKIP','duplicate_vertex',None),(7,'HOLD','missing',None)])
        for k in ['scan','turn','center_rc','window_sha256','triangulation','automatic_write']:
            session.inspect.return_value = SimpleNamespace(report={**report,k:None})
            with self.assertRaises(ValueError):
                row.inspect(session)

    @unittest.skipUnless(os.environ.get('RIDGE_START_PACK'), 'Set RIDGE_START_PACK for pack replay')
    def test_pack(self):
        rows = markers.locate(os.environ['RIDGE_START_PACK'])
        self.assertEqual(len(rows),197)
        self.assertEqual(len({(r.winding,r.row,r.column) for r in rows}),189)
        self.assertEqual(sum(r.eligible for r in rows),104)
        self.assertEqual([r.place for r in rows if r.eligible and r.weak_rim_points==0],[4020])
        seven = next(r for r in rows if r.place==7)
        self.assertEqual((seven.x,seven.y,seven.z),(19342,13332,3840))
        self.assertEqual((seven.row,seven.column),(128,1082))
        self.assertEqual(seven.reasons,'incomplete_window')


if __name__ == '__main__':
    unittest.main()
