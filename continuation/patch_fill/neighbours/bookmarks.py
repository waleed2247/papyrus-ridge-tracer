"""Export review locations from the fixed v1.3 endpoint diagnostic, no mesh edits."""
from pathlib import Path
import json
import csv
import hashlib
import argparse

SPAN_FILE=Path(__file__).with_name('results')/'spans.csv'
EXPECTED='32e73dfb487ceb630967823f19e5c9255f52bac51d136ed41235bd036fb8e088'


def collections(only=None):
    buf=SPAN_FILE.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(buf).hexdigest()!=EXPECTED:
        raise ValueError('Unexpected endpoint table')
    groups={}
    for row in csv.DictReader(buf.decode('utf-8').splitlines()):
        if row['pair_available']!='True':
            continue
        place=int(row['place'])
        if only is not None and only!=place:
            continue
        n=int(row['winding'])
        for j,(role,prefix) in enumerate([('left','left_'),('centre',''),('right','right_')]):
            xyz=[float(row[prefix+k]) for k in 'xyz']
            col=row[prefix+'column']
            index=str(100000+place*3+j)
            name=f"#{place} w{n:03} {role} r{row['row']} c{col} - CT review"
            groups[index]=dict(name=name,points={index:dict(p=xyz,wind_a=float(n),creation_time=0)})
    if not groups:
        raise ValueError('No paired endpoints for this place ID')
    return dict(vc_pointcollections_json_version='1',collections=groups)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--place',type=int)
    print(json.dumps(collections(ap.parse_args().place),indent=2,allow_nan=False))
