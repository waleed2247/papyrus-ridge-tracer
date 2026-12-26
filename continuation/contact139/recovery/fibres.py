"""Read native PHerc0139 v22 line points and apply the official r2 registration in XYZ."""
from pathlib import Path
import hashlib
import json
import sqlite3
import numpy as np
from scipy.spatial.distance import cdist

DB = '707f4060f83272addcfec94e5475ea3640e5e1274dddc3862fd7bc8b450304c9'
AFFINE = '07879b588bd883d45722d11a1d7fabd291938eef9e7a96da45adba8e6d749db2'


def check(path, expected):
    with Path(path).open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError('Data hash mismatch')


def load_lines(path, affine):
    check(path, DB)
    check(affine, AFFINE)
    tr = json.loads(Path(affine).read_bytes())
    t = np.array(tr['transformation_matrix'])
    d = tr['deformation']
    if d['kernel'] != '-r':
        raise ValueError('Unexpected deformation')
    c = np.array(d['control_points'])
    w = np.array(d['weights'])
    b = np.array(d['affine'])
    db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
    sql = """SELECT uuid,coordinate_scale,geometry_manifest FROM objects
             WHERE state=0 AND kind='fiber' AND approval_state!='rejected'
             AND coordinate_volume='20260102150214' ORDER BY uuid"""
    try:
        for uid, scale, manifest in db.execute(sql):
            a = json.loads(manifest)['arrays'].get('line_points')
            if a is None or a['shape'][0]<2:
                continue
            if a['dtype'] != '<f8' or a['shape'][1:] != [3]:
                raise ValueError('Unknown line encoding')
            chunks = []
            for i, k in enumerate(a['chunks']):
                key = bytes.fromhex(k)
                row = db.execute('SELECT data FROM geometry_chunks WHERE hash=?', (key,)).fetchone()
                if row is None:
                    row = db.execute("SELECT data FROM geometry_current_chunks WHERE object_uuid=? "
                                     "AND array_name='line_points' AND chunk_index=? AND hash=?",
                                     (uid, i, key)).fetchone()
                if row is None:
                    raise ValueError('Missing chunk')
                chunks.append(row[0])
            q = np.frombuffer(b''.join(chunks), '<f8').reshape(a['shape'])
            s = float(scale)
            if not (np.isfinite(s) and s > 0 and np.isfinite(q).all()):
                continue
            x = q/s
            y = x@t[:, :3].T+t[:, 3]
            u = (x-d['centre'])/d['scale']
            offset = b[0]+u@b[1:]-(cdist(x, c)/d['scale'])@w
            yield uid.hex(), y+offset
    finally:
        db.close()
