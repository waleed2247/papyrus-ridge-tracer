"""Validate local responses. Export display marks only, never a mesh or a patch."""
import csv
import json
import math
from pathlib import Path
from .build import masked

PITCH = 2.399
MODES = {'ridge','bend','sampled','original'}
ISSUES = {'','none','switch','split','offset','join','support','other'}


def _require(ok):
    if not ok:
        raise ValueError("Malformed feedback or mismatched study")


def _keys(obj, fields):
    _require(type(obj) is dict and set(obj) == set(fields.split()))


def _number(n):
    return type(n) in (int,float) and math.isfinite(n)


def _unique(pairs):
    _require(len(dict(pairs)) == len(pairs))
    return dict(pairs)


def load(path):
    with Path(path).open('rb') as stream:
        raw=stream.read(1000001)
    _require(len(raw)<=1000000)
    return json.loads(raw.decode('utf-8'),object_pairs_hook=_unique)


def validate(raw, data):
    """Check exact site coverage, methods, pixel indices and scanner coordinates."""
    _keys(raw, 'schema kit scan assistance answers')
    _require(type(raw['schema']) is int and raw['schema']==2 and raw['kit']==data['kit']
             and raw['scan']==data['scan'] and raw['assistance'] in ('none','unspecified','person','ai','both'))
    _require(type(raw['answers']) is list and len(raw['answers'])==len(data['cases']))
    trace=data['trace']
    for a,site in zip(raw['answers'],data['cases']):
        _keys(a,'site decision issue minutes note pins seen')
        _require(type(a['site']) is int and a['site']==site['site'])
        frames=site['frames']
        choices=set() if trace else MODES.intersection(*(f['paths'] for f in frames))
        outcomes={'','marked','unclear'} if trace else {'','manual','unsure'}|choices
        _require(type(a['decision']) is str and a['decision'] in outcomes
                 and type(a['issue']) is str and a['issue'] in ISSUES
                 and type(a['note']) is str and len(a['note'].encode('utf-16-le'))<=2400)
        m=a['minutes']
        _require(m is None or (_number(m) and 0<=m<=1440))
        shown={f'{i}/{k}' for k in choices|{'ct'} for i in range(len(frames))}
        seen=a['seen']
        _require(type(seen) is list and all(type(v) is str and v in shown for v in seen)
                 and len(set(seen))==len(seen))
        if a['decision'] in choices:
            _require(any(v.endswith('/'+a['decision']) for v in seen))
        _require(type(a['pins']) is list and len(a['pins'])<=24)
        if a['decision']=='marked':
            _require(bool(a['pins']))
        markers=set()
        for q in a['pins']:
            _keys(q,'frame pixel xyz')
            ix=q['frame']
            _require(type(ix) is int and 0<=ix<len(frames) and any(v.startswith(str(ix)+'/') for v in seen))
            _require(type(q['pixel']) is list and len(q['pixel'])==2 and
                     all(type(v) is int and 0<=v<397 for v in q['pixel']))
            _require(type(q['xyz']) is list and len(q['xyz'])==3 and all(_number(v) for v in q['xyz']))
            x,y=[v-198 for v in q['pixel']]
            f=frames[ix]
            expected=[o+x*u+y*v for o,u,v in zip(f['f'],f['u'],f['v'],strict=True)]
            _require(all(abs(a-b)<1e-6 for a,b in zip(expected,q['xyz'],strict=True)))
            _require((ix,x,y) not in markers)
            markers.add((ix,x,y))


def nearest(lines,x,y):
    """Distance in microns to the closest point of the finite in-plane segments."""
    best=math.inf
    for a,b,c,d in lines:
        dx,dy=c-a,d-b
        t=max(0,min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy or 1)))
        best=min(best,math.hypot(a+t*dx-x,b+t*dy-y))
    return round(best*PITCH,4) if math.isfinite(best) else None


def convert(raw, full, out, *, trace=False):
    """Use the trusted comparison file for the matching key and reference paths."""
    _require(full.get('trace') is False)
    validate(raw,masked(full) if trace else full)
    cases,marks,groups=[],[],{}
    n=0
    for a,s in zip(raw['answers'],full['cases']):
        method=a['decision'] or 'unanswered'
        cases.append([s['site'],s['turn'],*s['center_rc'],method,a['issue'],a['minutes'],len(a['pins'])])
        for pin in a['pins']:
            n+=1
            i=pin['frame']
            f=s['frames'][i]
            x,y=[v-198 for v in pin['pixel']]
            pt=[o+x*u+y*v for o,u,v in zip(f['f'],f['u'],f['v'],strict=True)]
            marks.append([s['site'],i,f['sha256'],*pin['pixel'],*pt,
                          *(nearest(f['paths'].get(k,[]),x,y) for k in ('original','ridge','bend','sampled'))])
            groups.setdefault(str(s['site']),dict(name=f"Review only w{s['turn']:03} site {s['site']}",
                              points={}))['points'][str(n)]=dict(p=pt,wind_a=float(s['turn']),creation_time=0)
    output=Path(out)
    output.mkdir(exist_ok=False)
    def table(name,cols,rows):
        with (output/name).open('x',newline='',encoding='utf-8') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(cols.split())
            w.writerows(rows)
    table('cases.csv','site winding row column decision issue minutes marks',cases)
    table('marks.csv','site frame_index pixel_digest x_pixel y_pixel x y z original_um ridge_um bend_um sampled_um',marks)
    def write(name,content):
        with (output/name).open('x',encoding='utf8') as f:
            json.dump(content,f,allow_nan=False,indent=2)
            f.write('\n')
    if n:
        write('review-points.json',dict(vc_pointcollections_json_version='1',collections=groups))
    write('summary.json',dict(scan=full['scan'],kit=raw['kit'],trace=trace,
          assistance=raw['assistance'],sites=len(cases),
          answered=sum(bool(a['decision']) for a in raw['answers']),pins=n,automatic_write=False))
