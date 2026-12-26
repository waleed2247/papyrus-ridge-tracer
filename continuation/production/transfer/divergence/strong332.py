"""Second, exploratory control. Could a guide improve a refined GrowPatch mesh?"""
from argparse import ArgumentParser
from decimal import Decimal
from pathlib import Path

import numpy as np
from diverge332 import (HERE, EFFORT, FIXED, OFFSETS, load, write, meshes, predict,
                        references, upstream, read_surface, digest, distance, truth, common, area, measure)

def run(work, fits, pairs):
    rows = load(HERE/'decisions.csv')
    records = {r['patch']:r for r in load(EFFORT/'fits43.csv')}
    predictions = list(predict(fits,pairs))
    known = {(r['case'], r['method']):r['xyz_sha256'] for r in load(HERE.parent/'counts.csv')}
    if len(rows)!=43 or sum(int(r['crossed']) for r in rows)!=18:
        raise ValueError('unexpected cases')
    graph = ((a,p) for a,p in references(work) if a['cohort']=='graph')
    for r,point,(info,p) in zip(rows,predictions,graph,strict=True):
        name = info['case']
        if r['case']!=name or any(str(v)!=r[k] for k,v in point.items()):
            raise ValueError('changed split location or geometry')
        q = {'wide':meshes(fits,records[name])['wide'].astype(float),
             'smooth':read_surface(pairs/name/'smooth/surface.tifxyz',p)}
        if digest(q['smooth'])!=known[name,'smooth']:
            raise ValueError('changed refiner')
        ref = truth(p)
        use = common(point['row'],point['col'])
        if use.sum()!=int(r['sites']):
            raise ValueError('changed mask')
        for method,mesh in q.items():
            _,labels = measure(ref,mesh)
            bad = labels!=0
            if ((bad&use).sum()!=int(r[method+'_bad'])
                    or area(ref[-1],bad|~use)!=float(r[method+'_area'])):
                raise ValueError('score mismatch')
        for where,idx in [('fixed',FIXED),('split',(point['row'],point['col']))]:
            if point['crossed']:
                guides = ref[0][idx] + np.asarray(OFFSETS)[:,None]*ref[1][idx]
                before,other = [distance(guides,q[k]) for k in ('smooth','wide')]
            for j,offset in enumerate(OFFSETS):
                requested = point['crossed']
                take = bool(requested and before[j]-other[j]>3)
                yield dict(case=name,placement=where,offset=offset,requested=requested,
                           smooth_distance=round(float(before[j]),9) if requested else '',
                           wide_distance=round(float(other[j]),9) if requested else '',
                           selected='wide' if take else 'smooth')

def summarize(rows, switches):
    rules={(s['case'],s['placement'],int(s['offset'])):s['selected'] for s in switches}
    if len(rules)!=258 or len(rows)!=43:
        raise ValueError('incomplete run')
    for policy,k in [('smooth',0)]+[(w,j) for w in ('fixed','split') for j in OFFSETS]+[('ceiling',0)]:
        up=down=lost=rescued=changed=errors=failed=0
        total=diff=Decimal(0)
        for r in rows:
            baseline = Decimal(r['smooth_area'])
            if policy=='ceiling':
                m = 'wide' if int(r['crossed']) and Decimal(r['wide_area'])>baseline else 'smooth'
            elif policy=='smooth':
                m = 'smooth'
            else:
                m = rules[r['case'],policy,k]
            if m not in ('smooth','wide') or (m=='wide' and not int(r['crossed'])):
                raise ValueError('unrequested substitution')
            val=Decimal(r[m+'_area'])
            bad=int(r[m+'_bad'])
            sites=int(r['sites'])
            start=10*int(r['smooth_bad'])>sites
            end=10*bad>sites
            errors+=bad
            changed+=m=='wide'
            failed+=end
            rescued+=start and not end
            lost+=end and not start
            total+=val
            diff+=val-baseline
            up+=val>baseline
            down+=val<baseline
        yield dict(policy=policy,offset=k,requests=18 if policy in ('fixed','split') else '',
                   switched=changed,area=round(total,9),delta=round(diff,9),bad=errors,failed=failed,
                   gained=up,damaged=down,rescued=rescued,new_failures=lost)

if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('work','up','fits','pairs','out'):
        parser.add_argument(key,type=Path)
    a=parser.parse_args()
    upstream(a.up)
    import torch
    torch.set_num_threads(1)
    a.out.mkdir()
    switches=list(run(a.work,a.fits,a.pairs))
    write(a.out/'switches.csv',switches)
    write(a.out/'strong.csv',list(summarize(load(HERE/'decisions.csv'),switches)))
