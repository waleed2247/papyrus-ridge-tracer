"""Locate the v1.3 PHerc. 139 check points for review on native winding meshes.

Pass the unpacked five-winding pack root. Print a full CSV to stdout. No writes.
"""
import argparse
import csv
from dataclasses import asdict, dataclass, fields
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np

from continuation.patch_fill.neighbours.loader import verified
from continuation.patch_fill.neighbours.core import digest


_CSV = '027d40fd20e001db02267ad575fc08bfbe8826fe472855a2cd0195599d9bef39'
_JSON = '909cfadf6ab9cd511e0adf98be15d7f2fec147fd21985d11d846dd9fc87a0527'
_GROUPS = {'1': 'leaves too', '2': "can't tell", '3': 'stays'}
_SCAN = '20260102150214'
_UM = 2.399
_STEP = 20  # one native grid pitch, only a search bound for placing a marker
_RADIUS = 15  # native 31 by 31 comparison window
_RIM = np.ones((31, 31), dtype=bool)
_RIM[4:-4, 4:-4] = False


def _read(path, checksum):
    if (path.is_symlink() or any(p.is_symlink() for p in path.parents)
            or not path.is_file() or path.stat().st_size > 65536):
        raise ValueError(f'Expected an original v1.3 {path.name} file')
    data = path.read_bytes()
    if sha256(data).hexdigest() != checksum:
        raise ValueError(f'Wrong marker file or version: {path.name}')
    return data.decode('utf-8')


def _records(root):
    raw = _read(root / 'places_to_check.csv', _CSV)
    vc = json.loads(_read(root / 'places_to_check.json', _JSON))
    if vc['vc_pointcollections_json_version'] != '1':
        raise ValueError('Unexpected VC3D point collection')
    groups = vc['collections']
    points = {int(key): (item, _GROUPS[group])
              for group, entries in groups.items()
              for key, item in entries['points'].items()}
    if len(points) != 197:
        raise ValueError('Expected all 197 points')
    out = []
    for row in csv.DictReader(io.StringIO(raw)):
        place, winding = int(row['place']), int(row['winding'])
        # The CSV lists z, y, x. The VC3D point is the unsuffixed triplet.
        # *_ours and *_AndreasHad04 are other positions in the comparison.
        xyz = tuple(int(row[k]) for k in 'xyz')
        pt, group = points.pop(place)
        if (tuple(pt['p']) != xyz or pt['wind_a'] != winding
                or row['second_unroll'] != group or not 68 <= winding <= 72):
            raise ValueError(f'Inconsistent CSV and VC3D marker {place}')
        out.append((place, winding, group, xyz))
    if points:
        raise ValueError('Marker list is incomplete')
    return out


@dataclass(frozen=True)
class Marker:
    """Locator on the unmodified grid. Eligible means inspectable, never accepted."""
    place: int
    winding: int
    second_unroll: str
    x: int
    y: int
    z: int
    row: int | None
    column: int | None
    vertex_x: float | None
    vertex_y: float | None
    vertex_z: float | None
    distance_um: float | None
    same_vertex_as: int | None
    weak_rim_points: int | None
    window_sha256: str | None
    eligible: bool
    reasons: str

    def inspect(self, session, *, tear=False):
        if not self.eligible or self.reasons or not self.window_sha256:
            raise ValueError(f'Cannot inspect marker {self.place}: {self.reasons}')
        result = session.inspect(self.winding, self.row, self.column, tear=tear, host_diagonal=True)
        r = result.report
        if (r.get('scan') != _SCAN or r.get('turn') != self.winding
                or r.get('center_rc') != [self.row, self.column]
                or r.get('window_sha256') != self.window_sha256
                or r.get('triangulation') != 'top_right_to_bottom_left'
                or r.get('automatic_write') is not False):
            raise ValueError('Session does not match this native marker')
        return result


def _bounds(mesh):
    z = mesh.xyz[..., 2]
    return (z.min(axis=1, where=mesh.valid, initial=np.inf),
            z.max(axis=1, where=mesh.valid, initial=-np.inf))


def _nearest(mesh, bounds, xyz):
    """Bounded exact search in 3D. Flat mesh rows need not be constant-Z."""
    # Whole-voxel markers have up to sqrt(3)/2 voxels of rounding per distance.
    # A remote competitor can exchange rank within twice that error.
    margin = float(np.sqrt(3))
    reach = _STEP + margin
    low, high = bounds
    rows, = np.nonzero((low <= xyz[2] + reach) & (high >= xyz[2] - reach))
    i, j = np.nonzero(mesh.valid[rows] & (abs(mesh.xyz[rows, :, 2] - xyz[2]) <= reach))
    if not len(i):
        return None
    i = rows[i]
    distances = np.linalg.norm(mesh.xyz[i, j].astype(float) - xyz, axis=-1)
    k = int(distances.argmin())
    d = float(distances[k])
    if d > _STEP:
        return None
    far = (abs(i-i[k]) > 1) | (abs(j-j[k]) > 1)
    ambiguous = (np.count_nonzero(distances == d) != 1
                 or np.any(far & (distances <= d + margin)))
    return int(i[k]), int(j[k]), d, bool(ambiguous)


def _locate(mesh, bounds, record, seen):
    place, winding, group, xyz = record
    reasons = []
    if winding in (68,72):
        reasons.append('missing_adjacent_winding')
    hit = _nearest(mesh, bounds, xyz)
    r = c = offset = duplicate = rim = fingerprint = None
    vertex = (None, None, None)
    if hit is None:
        reasons.append('marker_too_far')
    else:
        r, c, d, ambiguous = hit
        offset = round(d * _UM, 5)
        vertex = tuple(map(float, mesh.xyz[r,c]))
        if ambiguous:
            reasons.append('ambiguous_location')
        key = winding, r, c
        if key in seen:
            duplicate = seen[key]
            reasons.append('duplicate_vertex')
        elif not ambiguous:
            seen[key] = place
        k = _RADIUS
        if (min(r,c) < k or r+k >= mesh.valid.shape[0] or c+k >= mesh.valid.shape[1]):
            reasons.append('window_crosses_edge')
        else:
            sl = np.s_[r-k:r+k+1, c-k:c+k+1]
            if not mesh.valid[sl].all():
                reasons.append('incomplete_window')
            else:
                rim = int((~mesh.trusted[sl] & _RIM).sum())
                fingerprint = digest(mesh.xyz[sl])
    return Marker(place, winding, group, *xyz, r, c, *vertex, offset, duplicate, rim,
                  fingerprint, not reasons, ' '.join(reasons))


def locate(pack_root):
    """Validate both marker files and five complete windings. Preserve CSV order."""
    root = Path(pack_root)
    records = _records(root)
    seen, out = {}, {}
    for winding in range(68,73):
        mesh = verified(root / 'segments' / f'w{winding:03}')
        if mesh.scan != _SCAN or mesh.turn != winding:
            raise ValueError('Unexpected source frame or winding')
        bounds = _bounds(mesh)
        for rec in records:
            if rec[1] == winding:
                out[rec[0]] = _locate(mesh, bounds, rec, seen)
        del mesh
    return [out[row[0]] for row in records]


def _batch(rows, session):
    results = {}
    for row in sorted(rows, key=lambda m: (m.winding, m.place)):
        if not row.eligible:
            results[row.place] = ('SKIP', row.reasons, None)
            continue
        report = row.inspect(session).report
        if report['unchecked_rim'] != row.weak_rim_points:
            raise ValueError('Marker rim mismatch')
        events = report.get('metrics', {}).get('original', {}).get('events')
        results[row.place] = (report['decision'], ' '.join(report['reasons']),
                              len(events) if events is not None else None)
    return [(row.place, *results[row.place]) for row in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack_root', type=Path)
    parser.add_argument('--inspect-all', action='store_true',
                        help='Report decisions instead of locations, including every skip')
    args = parser.parse_args()
    rows = locate(args.pack_root)
    if args.inspect_all:
        from continuation.patch_fill.neighbours.session import SiteSession
        with SiteSession(args.pack_root / 'segments') as session:
            decisions = _batch(rows, session)
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['place', 'decision', 'reasons', 'original_events'])
        writer.writerows(decisions)
        return
    writer = csv.DictWriter(sys.stdout, fieldnames=[f.name for f in fields(Marker)],
                            lineterminator='\n')
    writer.writeheader()
    writer.writerows(map(asdict, rows))


if __name__ == '__main__':
    main()
