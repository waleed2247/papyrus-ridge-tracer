"""Arithmetic and projection checks on the published tables. Standard library only."""
import csv
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def check(test,message):
    if not test:
        raise ValueError(message)


def verify(folder,n,glob,arm):
    details=rows(folder/'counts.csv')
    controls=[r for r in rows(folder/'paired.csv') if r['against']=='growpatch']
    indexes={(r['case'],r['method']):r for r in details}
    check(len(indexes)==len(details)==(3 if n==53 else 2)*n,'counts inventory')
    check(len(controls)==len({r['case'] for r in controls})==n,'paired inventory')
    akey='local' if n==53 else 'native_smooth'
    reg=rows(folder/'registration.csv')
    checks={(r['case'],r['method']):r for r in rows(ROOT/glob)}
    check(len(reg)==len({r['case'] for r in reg})==n,'registration inventory')
    for r in reg:
        case=r['case']
        check(r['native_seed_in_frame']==r['native_seed_total'] and
              r['raw_covered']==r['local_covered'] and r['raw_bridged']==r['local_bridged'] and
              int(r['raw_covered'])+int(r['raw_bridged'])==1600,case+' registration')
        for label,key in [('growpatch','raw'),(akey,'local')]:
            check(r['registered_'+key+'_sha256']==indexes[case,label]['xyz_sha256'],case+' checksum')
    for row in controls:
        name=row['case']
        for method,prefix in [('growpatch','baseline_'),(akey,'local_')]:
            record=indexes[name,method]
            bad=int(record['bad'])
            check(bad==int(record['uncovered'])+int(record['distant']) and
                  (bad>160)==bool(int(record['failed'])),name+' error count')
            for k in ('connected_mm2','score','bad','distant','uncovered','failed'):
                check(D(record[k])==D(row[prefix+k]),name+' mismatch '+k)
            other=checks[name,arm if prefix=='local_' else 'growpatch']
            check(int(other['global_bad'])-bad==int(other['bad_change']),name+' global check')
        check(int(row['fixed'])-int(row['damaged'])==int(row['net_fixed'])==
              int(row['baseline_bad'])-int(row['local_bad']),name+' net')
        for what,delta in [('score','delta_score'),('connected_mm2','delta_mm2')]:
            check(D(row['local_'+what])-D(row['baseline_'+what])==D(row[delta]),name+' '+what)
    def show(subset,title):
        def total(key):
            return sum(D(r[key]) for r in subset)
        worse=[r for r in subset if int(r['net_fixed'])<0]
        failures=[r for r in subset if int(r['baseline_failed'])<int(r['local_failed'])]
        success=total('net_fixed')>0 and total('delta_mm2')>0 and total('delta_score')>0 and not failures
        print(folder.name,title,len(subset),'pass' if success else 'fail',
              'errors',total('baseline_bad'),'to',total('local_bad'),'fixed',total('fixed'),
              'damaged',total('damaged'),'regressed',len(worse),
              'area delta',total('delta_mm2'),'failures',total('baseline_failed'),'to',
              total('local_failed'),'new',len(failures),
              'mean scores',*[round(total(col+'_score')/len(subset),5) for col in ('baseline','local')])
    show(controls,'all')
    if n==53:
        show([x for x in controls if x['cohort'].startswith('atlas')],'atlas')
        show([x for x in controls if x['cohort']=='graph'],'graph')


if __name__=='__main__':
    verify(ROOT/'default53',53,'geometry53.csv','native_smooth')
    verify(ROOT/'experimental53',53,'geometry53.csv','native_ct')
    if (ROOT/'confirmation88').is_dir():
        verify(ROOT/'confirmation88',88,'geometry88.csv','native_smooth')
