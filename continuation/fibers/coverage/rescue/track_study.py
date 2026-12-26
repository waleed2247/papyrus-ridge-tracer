"""Audit the returned PHerc. 139 counts without assigning any unobserved vertex."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
import tifffile

import returned
from alternate import read
from cards import save
from rescue import Inputs, decisions, scores
from track_overlay import dimensions, inputs, labels, PINS

HERE = Path(__file__).resolve().parent


def checks(r, cutoff=500):
    """Threshold in thousandths. Never use an outcome, fit ID or reference coordinate."""
    hits, vertices = int(r['seen']), int(r['vertices'])
    if not 0 <= hits <= vertices or vertices < 1 or not 0 <= cutoff <= 1000:
        raise ValueError('Invalid denominator or cutoff')
    sparse = hits*1000 < cutoff*vertices
    x = Inputs(int(r['size']),True,r['target_cut'],r['winding'],float(r['agreement']),
               int(r['local6']),int(r['seed6']))
    d = decisions(x)
    cutter = r['cutter']!='pass'
    either = cutter or d['winding']
    return dict(cutter_full=cutter,cut_growth=d['cutter'],count=d['winding'],either=either,
                growth_or_count=d['either'],sparse=sparse,full_plus_sparse=either or sparse,
                review=either or d['cutter'] or sparse,
                fiber_first=sparse or d['drop_supported'],
                length_first=sparse or d['drop_short_eligible'],
                long_or_sparse=x.size==80 or sparse)


def collected(results):
    folder = results/'extension-changed'
    reference = labels(results/'extension-changed.csv')
    for win, (_,pin) in PINS.items():
        path = folder/win/'linked/patches.csv'
        if sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=pin:
            raise ValueError('Unexpected track counts in '+win)
    joined = returned.match(folder,results/'extension-check.json')
    fits,cut,reg = [read(HERE/name) for name in ('stress_fits.csv','cutter.csv','cutter_regions.csv')]
    if len(joined)!=52 or {r['patch'] for r in joined}!=reference.keys():
        raise ValueError('Unexpected patch list')
    for r in joined:
        j = reference[r['patch']]
        name = r['case'], r['mode']
        f,c,g = fits[name], cut[name], reg[name]
        fields = ['window','patch','case','mode','cutter','seen','failed']
        if (any(str(r[k])!=j[k] for k in fields) or int(j['control'])!=r['selected']
                or j['count']!=r['winding'] or float(j['agree'])!=r['agreement']
                or float(j['wrong_pct'])!=float(f['wrong_pct'])
                or f['usable']!=f['requested'] or c['decision']!=g['all_decision']
                or c['decision']!=r['cutter'] or g['target_decision'] not in ('pass','flag')
                or (5*int(g['target_kept']) < 4*int(g['target_quads']))!=(g['target_decision']=='flag')):
            raise ValueError('Cross-check failed for '+r['patch'])
        _,k,s = dimensions(r['case'])
        n = int(c['vertices'])
        if (k+s)*s!=n or 4*s!=int(f['size']):
            raise ValueError('Unexpected grid size')
        r.update(vertices=n,coverage=round(int(r['seen'])/n,6),seed_width=k*4,size=s*4,
                 target_cut=g['target_decision'],local6=f['local6'],seed6=f['seed6'],
                 wrong_pct=f['wrong_pct'],geometry_sha256=f['geometry_sha256'])
        d = checks(r)
        if d['either']!=r['either'] or (d['either'] and not d['growth_or_count']):
            raise ValueError('Check whether any previous alert would be removed')
        for key in ('sparse','review','fiber_first','length_first'):
            r[key] = int(d[key])
    return joined


def variants(controls):
    """Only transfer fixed-grid decisions within the archived same-sample perturbations."""
    by_case = {r['case']:r for r in controls if r['size']==40}
    with (HERE/'between_samples.csv').open() as f:
        archived = list(csv.DictReader(f))
    if len(by_case)!=9 or len(archived)!=72:
        raise ValueError('Expected nine groups of eight fits')
    for name,base in by_case.items():
        group = [r for r in archived if r['case']==name]
        if (len({r['sampled_sha256'] for r in group})!=1 or
                len({r['variant'] for r in group})!=8 or base['cutter']!=base['target_cut']):
            raise ValueError('Inconsistent perturbation set')
        for r in group:
            if (base['cutter'],base['winding'])!=(r['cutter'],r['winding']):
                raise ValueError('Changed fixed-grid decision')
            if r['variant']=='original':
                continue
            yield {**base,**{k:r[k] for k in ('local6','seed6','failed','wrong_pct','variant')}}


def verify_grids(grids, results, rows):
    """Optional direct check of shared starts and archived stride-four samples."""
    for w in PINS:
        inputs(grids/w,results/'extension-changed'/w/'linked/patches.csv')
    with (HERE/'between_samples.csv').open() as f:
        archive = {r['case']:r['sampled_sha256'] for r in csv.DictReader(f)}
    seeds, families = {},defaultdict(list)
    for r in rows:
        p = grids/r['window']/'patches'/r['patch']
        q = np.stack([tifffile.imread(p/(a+'.tif')) for a in 'xyz'],-1).astype('<f4')
        if r['selected'] and r['size']==40 and sha256(q.tobytes()).hexdigest()!=archive[r['case']]:
            raise ValueError('Sample mismatch')
        _,k,s = dimensions(r['case'])
        valid = (q>0).all(-1)
        a,b = np.argwhere(valid).min(axis=0)
        grid = q[a:a+s,b:b+k+s]
        if not (grid>0).all() or valid.sum()!=r['vertices']:
            raise ValueError('Nonrectangular grid')
        seed = grid[:,:k].tobytes()
        if seeds.setdefault(r['case'],seed)!=seed:
            raise ValueError('Changed starting strip')
        families[r['geometry_sha256']].append((r,grid))
    pairs = 0
    for group in families.values():
        if len(group)==1:
            continue
        (thin,small),(wide,large) = sorted(group,key=lambda v:v[0]['vertices'])
        if thin['window']!=wide['window'] or small.tobytes()!=large[:,6:].tobytes():
            raise ValueError('Shared vertices differ')
        pairs += 1
        print(thin['case'],thin['mode'],'additional votes on 60 starting vertices',
              int(wide['seen'])-int(thin['seen']))
    if (pairs,len(seeds))!=(8,13):
        raise ValueError('Unexpected overlap')


def metrics(group, rows):
    truth = [bool(int(r['failed'])) for r in rows]
    choices = [checks(r) for r in rows]
    for name in choices[0]:
        yield dict(group=group,rule=name,**scores(truth,[r[name] for r in choices]))
    if group=='changed':
        for name in ('fiber','length','spatial'):
            yield dict(group=group,rule='prior_'+name,**scores(truth,[bool(r[name]) for r in rows]))


def run(results, out, grids=None):
    rows = collected(results)
    if grids is not None:
        verify_grids(grids,results,rows)
    controls = [r for r in rows if r['selected']]
    changed = [r for r in rows if not r['selected']]
    groups = defaultdict(list)
    for r in changed:
        groups[r['geometry_sha256']].append(r)
    if (len(changed),len(groups))!=(39,33) or any(len({r['failed'] for r in g})!=1 for g in groups.values()):
        raise ValueError('Inconsistent geometry groups')
    cohorts = dict(changed=changed,controls=controls,perturbations=list(variants(controls)))
    for label,choose in [('narrow_start',min),('wide_start',max)]:
        cohorts[label] = [choose(g,key=lambda r:r['seed_width']) for g in groups.values()]
    for size in (40,80):
        cohorts['size_'+str(size)] = [r for r in changed if r['size']==size]
    totals = [row for key,subset in cohorts.items() for row in metrics(key,subset)]
    sweep = []
    for k in (0,350,400,450,475,480,500,510,525,550,600):
        for rule in ('review','fiber_first','length_first'):
            counts = scores([bool(int(r['failed'])) for r in changed],[checks(r,k)[rule] for r in changed])
            sweep.append(dict(cutoff=k/1000,rule=rule,**counts))
    out.mkdir()
    for table,items in [('support',rows),('scores',totals),('sweep',sweep)]:
        save(items,out/('track_'+table+'.csv'))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('results',type=Path,help='OneSheet results directory')
    cli.add_argument('out',type=Path)
    cli.add_argument('--grids',type=Path,help='Extracted handoff for paired XYZ checks')
    a = cli.parse_args()
    run(a.results,a.out,a.grids)
