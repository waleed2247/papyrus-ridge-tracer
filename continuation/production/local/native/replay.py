"""Batch operator replay, before scoring. No reference, known.png or area.png inputs."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from ordinary import run, HERE


def predict(pairs,out,ct,level,download=False,pins=None):
    files=HERE.parents[1]/'transfer'/'cases.csv'
    if (pairs/'cases.csv').read_bytes()!=files.read_bytes():
        raise ValueError('changed case list')
    rows=list(csv.DictReader(files.open()))
    if len(rows)!=53:
        raise ValueError('wrong number of cases')
    out.mkdir(exist_ok=True)
    for item in rows:
        name=item['case']
        path=out/name
        if (path/'audit.json').exists():
            raise FileExistsError('use a fresh output')
        result=run(pairs/name/'run/growpatch',path,'332','left',None,ct,level,download,pins)
        print(name,result['status'],result['changed'],result['different_from_smooth'],flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('pairs','out','ct','level'):
        p.add_argument(key,type=Path)
    p.add_argument('--download',action='store_true')
    p.add_argument('--pins',type=Path)
    a=p.parse_args()
    predict(a.pairs,a.out,a.ct,a.level,a.download,json.loads(a.pins.read_text()) if a.pins else None)
