"""Render a proposed repair against a public CT scan, before any acceptance."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from gallery import pack, HERE
from panels import panels
from propose import grow_io,candidate
from ct_sample import SCAN,PITCH_UM


def preview(mesh,review,cache):
    rec=json.loads((review/'review.json').read_text(),object_pairs_hook=grow_io._object)
    scroll=next((k for k,v in SCAN.items() if v==rec['scan']),None)
    if scroll is None or rec['level']!=0 or not np.isclose(rec['um_per_voxel'],PITCH_UM[scroll]):
        raise ValueError('public CT preview supports the two native example scans only')
    paths=[mesh,review/'candidate.tifxyz']
    src,patch=[grow_io.read(f,volume=SCAN[scroll],level=0,pitch_um=PITCH_UM[scroll]) for f in paths]
    if src.files!=rec['source_files_sha256'] or patch.sha256!=rec['candidate_xyz_sha256']:
        raise ValueError('changed input or proposal')
    r,c=rec['source_center_rc']
    if type(r)!=int or type(c)!=int or not (5<=r<len(src.xyz)-5 and 5<=c<src.xyz.shape[1]-5):
        raise ValueError('bad centre')
    for folder in paths:
        if cache.resolve().is_relative_to(folder.resolve()):
            raise ValueError('cache must be outside surfaces')
    tile=src.xyz[r-5:r+6,c-5:c+6]
    if not np.array_equal(candidate(tile,rec['um_per_voxel'],rec['guide_xyz'],rec.get('gaps_only',False))[0],patch.xyz):
        raise ValueError('cannot reproduce proposal')
    original=np.full((27,27,3),np.nan,dtype=np.float32)
    a,b=max(0,r-13),max(0,c-13)
    crop=src.xyz[a:r+14,b:c+14]
    i,j=a-r+13,b-c+13
    original[i:i+len(crop),j:j+crop.shape[1]]=crop
    original[(original<0).any(-1)]=np.nan
    proposed=original.copy()
    proposed[8:19,8:19]=patch.xyz
    # The central scan is deliberately shown without a line, alongside input and output.
    raw=panels(scroll,[original,proposed],patch.xyz[5,5].astype(float),cache)
    raw['surf2']=raw['surf1']
    raw['surf1']=np.abs(np.nan_to_num(raw['surf2'])-np.nan_to_num(raw['surf0']))
    for i in range(3):
        raw[f'l2_{i}']=raw[f'l1_{i}']
        raw[f'l1_{i}']=np.empty((0,2,2))
    site={'row':r-5,'column':c-5,'segment':'local'}
    with TemporaryDirectory() as tmp:
        data=Path(tmp)/'ct.npz'
        np.savez(data,errors=np.array([]),**raw)
        case=pack(data,site,scroll,'local')
    template=(HERE/'viewer.template.html').read_text()
    if rec.get('gaps_only',False):
        rows,cols=np.where((tile==-1).all(-1))
        x,y=16*(7+cols.min()),16*(7+rows.min())
        w,h=16*(2+np.ptp(cols)),16*(2+np.ptp(rows))
        template=template.replace('strokeRect(144,144,128,128)',f'strokeRect({x},{y},{w},{h})')
        template=template.replace("Top row shows input",f"Gap preview · {len(rows)} missing. Box includes adjacent joins. Top row shows input")
    html=template.replace('/*RECORDS*/[]',json.dumps([case],allow_nan=False,separators=(',',':')))
    with (review/'preview.html').open('x',encoding='utf-8') as f:
        f.write(html)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('mesh','review','cache'):
        p.add_argument(name,type=Path)
    preview(**vars(p.parse_args()))
