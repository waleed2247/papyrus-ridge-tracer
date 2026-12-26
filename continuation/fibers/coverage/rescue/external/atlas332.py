"""Build PHerc0332 geometry cases from the MIT-licensed ATLAS-30K release.

No CT, track counts, cutter data, fiber data, fitted surfaces or scores are read.
Use a local Hugging Face shard, --download for the complete file, or
--ranges for a sparse cache of the required row groups and footer.
The sparse file should be used only by this script.
"""
import argparse
from hashlib import sha256
import csv
from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor
from time import sleep
import shutil
import tempfile

import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

REVISION = "b1761069bea4b9aa3fe8f788c8417e5dd18b7fed"
URL = ("https://huggingface.co/datasets/Qualzz20/ATLAS-30K/resolve/" + REVISION +
       "/surfaces/train-00013-of-00059.parquet")
SCAN = ("https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0332/"
        "volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/2")
RANGES = [(45488413,84072015,"f4e935e160cd219d21c0a13688b4fc1911afb095a23bc6214ee14e95a4be1b88"),
          (248139645,248328761,"5bd5e28b2edeb95f2b6cd629d7c43e34b389e695659c3ec14bba22617983493d")]
STEP = 47.46 / 9.596


def fetch_ranges(path):
    ends = [45488413,49450109,54059908,59080981,63640295,68023674,
            71488816,75667996,80244271,84072015]
    spans = list(zip(ends,ends[1:])) + [RANGES[-1][:2]]

    def fetch(span):
        start, stop = span
        req = Request(URL, headers={'Range':f'bytes={start}-{stop-1}'})
        for trial in range(3):
            try:
                with urlopen(req,timeout=60) as reply:
                    if reply.status != 206:
                        raise ValueError('Byte ranges unavailable. Try --download instead.')
                    data = reply.read(stop-start+1)
                    if len(data) != stop-start:
                        raise IOError('Short range read')
                return start, data
            except OSError:
                if trial==2:
                    raise
                sleep(2**trial)

    with ThreadPoolExecutor(5) as pool:
        parts = list(pool.map(fetch, spans))
    if (sha256(b''.join(data for _,data in parts[:-1])).hexdigest()!=RANGES[0][2] or
            sha256(parts[-1][1]).hexdigest()!=RANGES[1][2]):
        raise ValueError('Unexpected range response')
    with path.open('xb') as f:
        f.write(b'PAR1')
        for start, data in parts:
            f.seek(start)
            f.write(data)


def surfaces(path):
    # Verify all bytes used, including the metadata. Row groups 9..17 hold
    # the 97 PHerc0332 surfaces in this release ordered by ID.
    if path.stat().st_size!=RANGES[-1][1]:
        raise ValueError('Unexpected file size')
    with path.open('rb') as src:
        if src.read(4)!=b'PAR1':
            raise ValueError('Expected Parquet')
        for start, stop, expected in RANGES:
            src.seek(start)
            if sha256(src.read(stop-start)).hexdigest() != expected:
                raise ValueError('Unexpected atlas shard')
    table = pq.ParquetFile(path)
    fields = ['id','scroll','scan','scan_level','voxel_um','x','y','z','triangles','group_uuid']
    ids = []
    for group in range(9,18):
        for row in table.read_row_group(group,columns=fields).to_pylist():
            if row['scroll'] != 'PHerc0332':
                continue
            if row['scan'] != SCAN or row['scan_level']!=2 or abs(row['voxel_um']-9.596)>1.e-5:
                raise ValueError('Unexpected scan')
            ids.append(row['id'])
            yield row
    if ids != sorted(set(ids)) or len(ids)!=97:
        raise ValueError('Unexpected patch IDs')


def pitch(xyz, valid):
    keep = valid[1:] & valid[:-1]
    return float(np.median(np.linalg.norm(xyz[1:]-xyz[:-1],axis=2)[keep]))


def grid(row):
    p = np.stack([row[k] for k in 'xyz'],-1).astype(float)
    valid = (p>0).all(2)
    dr = pitch(p, valid)
    dc = pitch(p.swapaxes(0,1), valid.T)
    # Both faces of every source cell crossed by a sampled window must exist.
    good = ((np.array(row['triangles'])==3) & valid[1:,1:] & valid[1:,:-1] &
            valid[:-1,1:] & valid[:-1,:-1])
    bad = np.pad((~good).cumsum(0).cumsum(1),((1,0),(1,0)))
    r,c = [np.arange(0,n-1,STEP/d) for n,d in zip(valid.shape,(dr,dc))]
    i,j = r.astype(int)[:,None], c.astype(int)[None,:]
    a,b = (r[:,None]-i)[...,None], (c[None,:]-j)[...,None]
    # Barycentric interpolation along ATLAS's top-right to bottom-left diagonal.
    q = np.where(a+b<=1, (1-a-b)*p[i,j]+a*p[i+1,j]+b*p[i,j+1],
                 (a+b-1)*p[i+1,j+1]+(1-b)*p[i+1,j]+(1-a)*p[i,j+1])
    return q.astype('<f4'), bad, r, c, dr, dc


def windows(row, lo, hi, prev):
    q, integral, rr, cc, dr, dc = grid(row)
    for trans in (False,True):
        matrix, bad, r, c = (q.swapaxes(0,1),integral.T,cc,rr) if trans else (q, integral, rr, cc)
        nr,nc = matrix.shape[:2]
        count = 0
        for a in range(nr-39):
            for b in range(nc-79):
                i,j = int(r[a]), int(c[b])
                u,v = int(np.ceil(r[a+39])), int(np.ceil(c[b+79]))
                if bad[u,v]+bad[i,j]-bad[u,j]-bad[i,v]:
                    continue
                p = np.ascontiguousarray(matrix[a:a+40,b:b+80])
                if not (np.isfinite(p).all() and (p>0).all() and lo<=p[...,2].min() and p[...,2].max()<hi):
                    continue
                # Avoid same 3D vertices even across separate ATLAS patches.
                if any(np.isfinite(tree.query(p.reshape(-1,3), distance_upper_bound=STEP)[0]).any()
                       for tree in prev):
                    continue
                prev.append(cKDTree(p.reshape(-1,3)))
                count += 1
                yield p, dict(source=row['id'],group=row['group_uuid'],transpose=int(trans),
                              row=a,col=b,dr=dr,dc=dc,zmin=float(p[...,2].min()),zmax=float(p[...,2].max()),
                              digest=sha256(p.tobytes()).hexdigest())
                if count>=12:
                    return
        if count:
            return


def build(path, out, lo, hi):
    rows, prev = [], []
    for row in surfaces(path):
        for p, info in windows(row,lo,hi,prev):
            if len(rows)<24:
                rows.append((p,info))
    if not rows:
        print(f'No complete cases for [{lo},{hi})')
        return
    out.mkdir(parents=True)
    k = np.zeros((40,80),bool)
    k[:,:40] = True
    manifest = []
    for n,(p,info) in enumerate(rows):
        case = f'atlas_{lo}_{n:03d}'
        dest = out/case
        dest.mkdir()
        np.savez(dest/'arrays.npz',P=p,K=k,S=~k,V=np.ones_like(k))
        manifest.append(dict(case=case,**info))
        print(case,info['source'],info['transpose'],info['zmin'],info['zmax'])
    with (out/'manifest.csv').open('x',newline='') as f:
        w = csv.DictWriter(f,fieldnames=manifest[0],lineterminator='\n')
        w.writeheader()
        w.writerows(manifest)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('shard',type=Path)
    cli.add_argument('out',type=Path)
    source = cli.add_mutually_exclusive_group()
    source.add_argument('--download',action='store_true')
    source.add_argument('--ranges',action='store_true')
    cli.add_argument('--band',type=int,nargs=2,default=(5500,6500))
    a = cli.parse_args()
    if a.ranges:
        fetch_ranges(a.shard)
    if a.download:
        with tempfile.TemporaryFile() as tmp:
            with urlopen(URL,timeout=120) as response:
                shutil.copyfileobj(response,tmp)
            tmp.seek(0)
            with a.shard.open('xb') as f:
                shutil.copyfileobj(tmp,f)
    build(a.shard,a.out,*a.band)
