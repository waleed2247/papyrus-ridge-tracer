"""Check the 53-case table arithmetic and both frozen decisions offline.

Requires only Python. A consistency check cannot independently verify positions
or the underlying reference surfaces. Use score332.py to rerun the geometry.
"""
import argparse
import csv
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES_SHA = '92c230aad4831536571161b43abba83f114dd6c3dd5710bd388b1497268128e1'
GROUPS = {'atlas4500':5, 'atlas5500':5, 'atlas':10, 'graph':43}


def require(ok, why):
    if not ok:
        raise ValueError('inconsistent '+why)


def records(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def check_pair(entry, pair, both):
    name = entry['case']
    base, edited = both
    note = pair['status']
    require(note in ('ok','refused','gp_failed'),name+' status')
    require([v['method'] for v in both] == ['growpatch','smooth'],name+' methods')
    require(0 <= D(pair['coverage']) <= 1 and 0 <= D(pair['max_vox']) <= 2,name+' bounds')
    if note != 'gp_failed':
        require(D(pair['coverage'])>0,name+' coverage')
    for prefix,arm in zip(('g_','smooth_'),both,strict=True):
        require(arm['case']==pair['case']==name and arm['cohort']==entry['cohort']==pair['cohort']
                and arm['status']==note and arm['coverage']==pair['coverage'],name+' identity')
        for key in ('score','bad','failed','connected_mm2'):
            require(D(arm[key])==D(pair[prefix+key]),name+' '+key)
        bad = int(arm['bad'])
        require(0<=int(arm['distant'])<=bad<=1600 and int(arm['uncovered'])==bad-int(arm['distant'])
                and int(arm['failed'])==int(bad>160) and D(arm['error_pct'])==D(bad)/16
                and 0<=D(arm['score'])<=100 and 0<=D(arm['connected_mm2'])<=D(arm['total_mm2']),
                name+' per-arm counts')
        if note=='gp_failed':
            require(bad==int(arm['uncovered'])==1600 and D(arm['score'])==0
                    and D(arm['connected_mm2'])==0 and not arm['xyz_sha256'],name+' failure')
        else:
            require(len(bytes.fromhex(arm['xyz_sha256']))==32,name+' coordinate hash')
    fixed, damaged = int(pair['fixed']), int(pair['damaged'])
    g, s = int(base['bad']), int(edited['bad'])
    require(0<=fixed<=min(g,1600-s) and 0<=damaged<=min(s,1600-g)
            and fixed-damaged==g-s,name+' flips')
    require(base['total_mm2']==edited['total_mm2']
            and D(edited['connected_mm2'])-D(base['connected_mm2'])==D(pair['delta_mm2']),name+' areas')
    if note!='ok':
        require({**base,'method':'smooth'}==edited and fixed==damaged==0 and D(pair['max_vox'])==0,
                name+' unchanged prediction')
    return D(pair['smooth_score'])>D(pair['g_score']) and s<=g and D(pair['delta_mm2'])>=0


def review(folder, cases=HERE/'cases.csv'):
    require(sha256(cases.read_bytes()).hexdigest()==CASES_SHA,'case manifest')
    inventory = records(cases)
    pairs = records(folder/'paired.csv')
    arms = records(folder/'counts.csv')
    summaries = records(folder/'summary.csv')
    require(len(inventory)==len(pairs)==53 and len(arms)==106 and len(summaries)==4,'table length')
    passes = {}
    for i,(entry,pair) in enumerate(zip(inventory,pairs,strict=True)):
        passes[entry['case']] = check_pair(entry,pair,arms[2*i:2*i+2])
    results = []
    for (group,count),reported in zip(GROUPS.items(),summaries,strict=True):
        use = [r for r in pairs if r['cohort'].startswith(group)]
        require(len(use)==count and reported['cohort']==group,group+' size or order')
        def total(key):
            return sum(D(r[key]) for r in use)
        expected = dict(cases=count, targets=1600*count,
                        gp_failed=sum(r['status']=='gp_failed' for r in use),
                        refused=sum(r['status']=='refused' for r in use),
                        fixed=total('fixed'),damaged=total('damaged'),delta_mm2=total('delta_mm2'),
                        area_up=sum(D(r['delta_mm2'])>0 for r in use),
                        area_down=sum(D(r['delta_mm2'])<0 for r in use),
                        area_equal=sum(D(r['delta_mm2'])==0 for r in use),
                        rescued=sum(int(r['g_failed'])>int(r['smooth_failed']) for r in use),
                        newly_failed=sum(int(r['g_failed'])<int(r['smooth_failed']) for r in use))
        for prefix in ('g_','smooth_'):
            for k in ('bad','failed','connected_mm2'):
                expected[prefix+k] = total(prefix+k)
            expected[prefix+'score'] = round(total(prefix+'score')/count,6)
            expected[prefix+'failure_pct'] = round(100*total(prefix+'failed')/count,6)
            expected[prefix+'error_pct'] = round(total(prefix+'bad')/(16*count),6)
        for k,val in expected.items():
            require(D(reported[k])==val,group+' '+k)
        yes = (total('smooth_score')>total('g_score') and total('smooth_bad')<total('g_bad')
               and total('delta_mm2')>0 and total('smooth_failed')<=total('g_failed'))
        n = sum(passes[r['case']] for r in use)
        results.append((group, count, n, yes))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scores',nargs='?',type=Path,default=HERE)
    parser.add_argument('--cases',type=Path,default=HERE/'cases.csv')
    a = parser.parse_args()
    for group,size,n,yes in review(a.scores,a.cases):
        print(group, 'earlier rule', f'{n}/{size}', 'aggregate rule', 'pass' if yes else 'fail')
