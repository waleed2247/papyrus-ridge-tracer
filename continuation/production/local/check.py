"""Check all counts and edit footprints without scans, geometry downloads or torch."""
from argparse import ArgumentParser
from base64 import b64decode,b64encode
import csv
from decimal import Decimal as D
from pathlib import Path
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
ARMS=('growpatch','smooth','local')
WARNING=('new_folds','reversals','new_collapsed_edges','new_degenerate_faces',
         'touched_degenerate_faces','severe_strain')


def require(test,thing):
    if not test:
        raise ValueError(thing)


def rows(folder,file):
    with (folder/file).open(newline='') as f:
        return list(csv.DictReader(f))


def encode(file):
    # Only pass/fail, edit and boundary masks. No input scan, labels or XYZ.
    with np.load(file,allow_pickle=False) as data:
        for t in data.files:
            a=data[t]
            require(a.dtype==bool and a.shape==(5,320,320),t)
            yield t+' '+b64encode(zlib.compress(np.packbits(a).tobytes(),9)).decode('ascii')


def masks(folder):
    answers={}
    for line in (folder/'masks.txt').read_text().splitlines():
        name,value=line.split()
        require(name not in answers,name)
        data=zlib.decompress(b64decode(value,validate=True))
        answers[name]=np.unpackbits(np.frombuffer(data,dtype='u1')).reshape(5,320,320).astype(bool)
    return answers


def verify(folder,trials):
    panels=masks(folder)
    pairs=rows(folder,'paired.csv')
    bands=rows(folder,'bands.csv')
    scores=rows(folder,'scores.csv')
    checks=rows(folder,'geometry.csv')
    require(''.join(panels)==trials and len(bands)==5*len(trials) and
            len(scores)==3*len(trials), 'inventory')
    prior=rows(folder,'predictions.csv')
    for t,p,q,r in zip(trials,pairs,checks,prior,strict=True):
        require(t==p['trial']==q['trial']==r['trial'] and p['case']==q['case']==r['case'],t)
        planes=panels[t]
        gp,sm,loc,moved,edge=planes
        padded=np.pad(moved,((1,1),(1,1)),mode='edge')
        padded[:,0]=False
        expected=np.zeros_like(edge)
        for a,b in ((0,1),(1,0),(2,1),(1,2)):
            expected|=moved!=padded[a:a+320,b:b+320]
        require(np.array_equal(expected,edge) and not moved[:,96:].any(),t+' boundary')
        require(int(moved.sum())==int(p['changed'])==int(q['changed'])==int(r['changed']),t+' edit')
        require(int(edge.sum())==int(p['seam_sites']) and
                int(p['seam_before'])==sm[edge].sum() and int(p['seam_after'])==loc[edge].sum() and
                int(p['seam_fixed'])==(edge&sm&~loc).sum() and
                int(p['seam_damaged'])==(edge&~sm&loc).sum(),t+' seam')
        patch=[a for a in scores if a['trial']==t]
        require(D(r['max_shift'])==D(q['max_shift_vox']) and len(patch)==3 and
                q['xyz_sha256']==patch[-1]['xyz_sha256']==r['xyz_sha256'],t+' output')
        for a,k,m in zip(patch,ARMS,planes[:3],strict=True):
            require(a['case']==p['case'] and a['method']==k and
                    int(a['bad'])==m.sum()==int(p[k+'_bad'])==int(a['uncovered'])+int(a['distant'])
                    and int(a['valid_nodes'])==m.size and int(a['failed'])==(m.sum()>10240)
                    and 0<=D(a['score'])<=100 and 0<=D(a['connected_mm2'])<=D(a['passing_mm2'])<=D(a['total_mm2'])
                    and len(bytes.fromhex(a['xyz_sha256']))==32,t+' '+k)
            for field in ('failed','score','connected_mm2'):
                require(D(p[k+'_'+field])==D(a[field]),t+' '+field)
        for low,high in ((0,40),(40,80),(80,160),(160,240),(240,320),(0,320)):
            b=p
            if high-low<320:
                b,=[a for a in bands if a['trial']==t and int(a['start'])==low and int(a['stop'])==high]
                require(b['case']==p['case'] and int(b['sites'])==320*(high-low),'bin')
            region=np.s_[:,low:high]
            for k,m in zip(ARMS,planes[:3],strict=True):
                require(int(b[k+'_bad'])==m[region].sum(),t+' count')
                if k!='local':
                    require(int(b['fixed_vs_'+k])==(m&~loc)[region].sum() and
                            int(b['damaged_vs_'+k])==(~m&loc)[region].sum(),t+' flips')
    geometry_ok=not any(int(c[k]) for c in checks for k in WARNING)
    summary=rows(folder,'summary.csv')
    def total(arm,key):
        return sum(D(row[key]) for row in scores if row['method']==arm)
    for arm,rec in zip(ARMS,summary,strict=True):
        require(rec['method']==arm and int(rec['cases'])==len(trials) and
            D(rec['score'])==round(total(arm,'score')/len(trials),6),arm)
        for key in ('valid_nodes','bad','uncovered','distant','failed','connected_mm2'):
            require(D(rec[key])==total(arm,key),key)
    print(trials,'geometry', 'pass' if geometry_ok else 'fail')
    for k in ARMS[:2]:
        failed=[p['trial'] for p in pairs if int(p['local_failed'])>int(p[k+'_failed'])]
        win=geometry_ok and not failed and total('local','score')>total(k,'score') and (
            total('local','bad')<total(k,'bad') and total('local','connected_mm2')>total(k,'connected_mm2'))
        print('vs',k,'pass' if win else 'did not pass','net errors removed',total(k,'bad')-total('local','bad'),
              'area change',total('local','connected_mm2')-total(k,'connected_mm2'),'new failures',failed)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--encode',type=Path,help='print categorical masks from local masks.npz')
    p.add_argument('--primary-only',action='store_true')
    a=p.parse_args()
    if a.encode:
        print(*encode(a.encode),sep='\n')
    else:
        verify(HERE/'original','ABCDE')
        if not a.primary_only:
            verify(HERE/'additional','FGH')
