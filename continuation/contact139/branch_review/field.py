"""Review OneSheet outputs or open CT-only tasks on PHerc. 139."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from branch import NAMES
from pack import item
from rank import ordered, rank
from sections import rows, PIN, sample
from lock import verify
from rank import parse
import numpy as np

def check_surface(patch,points,record):
    # Check full-resolution coordinates against the actual output, not the folder name alone.
    import tifffile
    from scipy.ndimage import zoom
    from scipy.spatial import cKDTree
    xyz=np.stack([tifffile.imread(patch/(k+'.tif')) for k in 'zyx'],-1)
    n,m=xyz.shape[:2]
    good=(xyz>0).all(-1)
    if n!=m or n%2!=1 or not good[n//2,m//2] or not np.isfinite(xyz).all():
        raise ValueError('expected a centred square patch')
    if np.linalg.norm(xyz[n//2,m//2]-(points[0]*2+.5))>2.:
        raise ValueError('wrong start or frame')
    valid=zoom(good.astype(float),2,order=1)>.999
    dense=np.stack([zoom(a.astype(float),2,order=1)[valid] for a in xyz.transpose(2,0,1)],1)
    distances=cKDTree(dense).query(points[1:]*2+.5)[0]*2.399
    expected=parse(record['um_from_the_sheet'])
    if max(abs(expected[k]-v) for k,v in zip(NAMES,distances))>.60:
        raise ValueError('distance mismatch')
    choice=record['goes_with']
    if ((choice=='none' and distances.min()<42.03) or
        (choice!='none' and (distances.min()>42.23 or distances[NAMES.index(choice)]>distances.min()+.1))):
        raise ValueError('inconsistent decision')

def observable(source,answers,folder,dest):
    groups=dict(rows(source,False))
    # Only for the standard OneSheet --places outputs for this volume.
    raw=[]
    with answers.open() as f:
        for r in csv.DictReader(f):
            key=r['place']
            if not key.isdigit() or len(key)>8:
                raise ValueError('numeric place ID required')
            patch=folder/f'place_{key}.tifxyz'
            meta=json.loads((patch/'meta.json').read_text())
            check_surface(patch,groups[key],r)
            raw.append({'nr':key,'goes with':r['goes_with'],
                        'um from the sheet':r['um_from_the_sheet'],
                        'agreement within 1 mm':meta['agreement']['1 mm'], 'input_sha256':sha256(source.read_bytes()).hexdigest()})
    if len(groups)!=len(raw) or not raw or len({r['nr'] for r in raw})!=len(raw):
        raise ValueError('missing or duplicate site')
    with dest.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=raw[0],lineterminator='\n')
        w.writeheader()
        w.writerows(raw)

def letter(decision):
    return {NAMES[0]:'A',NAMES[1]:'B','none':'?'}[decision]

def render(source,folder,predictions,out,observed=None,short=False):
    fits=json.loads(predictions.read_text())
    groups=dict(rows(source,False))
    if groups.keys()!=fits.keys():
        raise ValueError('different places')
    pinned=(observed is not None and observed.resolve()==(folder/'observed.csv').resolve()
            and (folder/'queue.csv').exists() and sha256(source.read_bytes()).hexdigest()==PIN)
    if pinned:
        verify(folder)
        list(rows(source,True))
        if predictions.read_bytes()!=(folder/'ct.json').read_bytes():
            raise ValueError('wrong prediction file')
    else:
        pins=json.loads((folder/'pins.json').read_text())
        for k,pts in groups.items():
            img,v=sample(pts,folder/'chunks',pins)
            if sha256(img.astype('<f4').tobytes()).hexdigest()!=fits[k]['section_sha256']:
                raise ValueError('wrong CT input')
            with np.load(folder/(k+'.npz'),allow_pickle=False) as data:
                if not np.allclose(v,data['points']):
                    raise ValueError('different mark coordinates')
    if observed is not None:
        with observed.open() as f:
            inputs=list(csv.DictReader(f))
            if not pinned and any(r.get('input_sha256')!=sha256(source.read_bytes()).hexdigest() for r in inputs):
                raise ValueError('different places file')
            tab=rank(fits,inputs)
        priority=ordered(tab)
        rest=[r for r in tab if r['decision']=='none']
        work=[(r['id'],i+1,r['decision']) for i,r in enumerate(priority[:20])]
        work+=[(r['id'],None,'none') for r in rest if fits[r['id']]['strong']]
        if not short:
            work+=[(r['id'],None,'none') for r in rest if not fits[r['id']]['strong']]
            work+=[(r['id'],i+21,r['decision']) for i,r in enumerate(priority[20:])]
    else:
        if short:
            raise ValueError('short mode needs OneSheet observations')
        work=[(k,None,'none') for k in groups]
    cases=[]
    for key,pos,one in work:
        fit=fits[key]
        task=dict(id=key,key=key,flip=False,swap=False,arm='cue')
        c=item(folder,fit,task)
        # Report coordinates in full-resolution XYZ. Inputs are ZYX at level one.
        seed,a,b=(groups[key][:,::-1]*2+.5).round(5).tolist()
        c.update(priority=pos,one=letter(one),ridge=letter(fit['vote']) if fit['strong'] else '?',
                 seed=seed,a=a,b=b)
        cases.append(c)
    if not cases or len({c['id'] for c in cases})!=len(cases):
        raise ValueError('expected unique tasks')
    template=Path(__file__).with_name('field.html').read_text()
    digest=sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest()[:18]
    obj=dict(id='pr139-field-'+digest,cases=cases)
    payload=json.dumps(obj,separators=(',',':'))
    if template.count('__PACK__')!=1 or '<' in payload:
        raise ValueError('invalid template or data')
    with out.open('x') as f:
        f.write(template.replace('__PACK__',payload))
    print(len(cases),'places',out.stat().st_size,'bytes')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(required=True)
    for fun,fields in ((observable,'source answers folder dest'),(render,'source folder predictions out')):
        p=sub.add_parser(fun.__name__)
        for arg in fields.split():
            p.add_argument(arg,type=Path)
        p.set_defaults(fun=fun)
    p.add_argument('--observed',type=Path)
    p.add_argument('--short',action='store_true')
    args=vars(cli.parse_args())
    args.pop('fun')(**args)
