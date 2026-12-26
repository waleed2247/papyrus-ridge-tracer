"""Apply the unmodified correction to each registered, known-only baseline."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import time
from m7_332 import META, validate_support
from apply import apply
from refine import masks, read

HERE = Path(__file__).resolve().parent


def correct(path, m7):
    run = path/'run'
    rep = json.loads((run/'report.json').read_bytes())
    if rep['growpatch_failed'] or rep['covered']==0:
        return 'growpatch_failed'
    q = read(run/'surface','332')
    _,_,n,rect = masks(run/'known.png', run/'area.png', q)
    if rect.shape!=(40,80,3) or n!=40:
        raise ValueError('unexpected registered strip')
    pins = validate_support(m7,rect)
    pins['.zarray'] = META['0/.zarray']
    pinfile = path/'used-m7.json'
    with pinfile.open('x') as f:
        json.dump(pins,f,sort_keys=True,indent=2)
    try:
        out = apply(run,path/'smooth','332',m7/'0',pins=pinfile)
    except ValueError as error:
        if str(error)!='too few votes for bias calibration':
            raise
        (path/'refused.txt').write_text(str(error)+'\n')
        return 'refused'
    if out['support']!=pins or out['seed_vertices']!=1600:
        raise ValueError('changed support or seed')
    return out['output_sha256']


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('m7',type=Path)
    cli.add_argument('--group',choices=('all','atlas','graph'),default='all')
    a=cli.parse_args()
    if (a.root/'cases.csv').read_bytes()!=(HERE/'cases.csv').read_bytes():
        raise ValueError('inventory changed')
    with (a.root/'cases.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            if a.group!='all' and (row['cohort']=='graph')!=(a.group=='graph'):
                continue
            case=row['case']
            start=time.perf_counter()
            result=correct(a.root/case,a.m7)
            print(case,result,round(time.perf_counter()-start,4),flush=True)
