"""Score a returned v0.20.0 patches.csv per window only after all controls match."""
import argparse
import csv
from pathlib import Path
from math import isfinite

import rescue
from alternate import read
from cards import save
from handoff import assignments

HERE = Path(__file__).resolve().parent


def match(folder, external):
    items = list(assignments(external))
    originals = {name:x for name,x,*_ in rescue.load_cases(external)[0]}
    records = {}
    for win in sorted({r['window'] for r in items}):
        expected = {r['patch'] for r in items if r['window']==win}
        with (folder/win/'linked'/'patches.csv').open() as f:
            raw = list(csv.DictReader(f))
        if len(raw)!=len(expected) or {r['patch'] for r in raw}!=expected:
            raise ValueError('Expected exactly the supplied patch IDs in '+win)
        for r in raw:
            share = float(r['agree'])
            if not isfinite(share) or not 0<=share<=1 or r['used'] not in ('0','1'):
                raise ValueError('Invalid share or decision')
            used = r['used']=='1'
            seen = r.get('seen','')
            if used and share < .95:
                raise ValueError('Reported pass below threshold')
            if seen != '':
                n = int(seen)
                if (n<0 or (n==0)!=(share==0) or (used and n<30)
                        or (not used and n>=30 and share>.95)):
                    raise ValueError('Inconsistent vote count')
            records[r['patch']] = (share,'pass' if used else 'flag',seen)
    data,cut = read(HERE/'stress_fits.csv'),read(HERE/'cutter.csv')
    with (HERE/'spatial.csv').open() as f:
        spans = {(r['case'],r['mode']):bool(int(r['seed_spans'])) for r in csv.DictReader(f)}
    out = []
    for item in items:
        name, mode = item['case'], item['mode']
        share, decision, seen = records[item['patch']]
        trial,c = data[name,mode],cut[name,mode]
        x = rescue.Inputs(int(trial['size']),trial['usable']==trial['requested'],
                          c['decision'],decision,share,int(trial['local6']),int(trial['seed6']))
        selected = int(trial['selected'])
        if selected and x != originals[name]:
            raise ValueError('Selected control mismatch for '+name)
        d = rescue.decisions(x)
        broad = spans[name,'original' if selected else mode]
        out.append(dict(**item,selected=selected,seen=seen,agreement=share,winding=decision,
                        cutter=x.cutter,either=int(d['either']),fiber=int(d['drop_supported']),
                        length=int(d['drop_short_eligible']),
                        spatial=int(d['either'] and not (x.eligible and broad)),failed=trial['failed']))
    if sum(r['selected'] for r in out)!=13:
        raise ValueError('Incomplete controls')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('returned_folder','external','out'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    rows = match(args.returned_folder,args.external)
    save(rows,args.out)
    new = [r for r in rows if not r['selected']]
    for key in ('either','fiber','length','spatial'):
        truth = [bool(int(r['failed'])) for r in new]
        print(key,rescue.scores(truth,[bool(r[key]) for r in new]))
