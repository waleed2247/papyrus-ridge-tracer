"""Optional independent CT read. Preserve the primary pilot and all frozen scores."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import numpy as np
import tifffile
import review_clock as clock
from trial_meshes import confirmed,decide,require


def split(labels):
    if (labels.shape!=(16,320) or labels.dtype.kind not in 'ui'
            or not np.isin(labels,[0,1,2,3,4]).all()):
        raise ValueError('expected a 16 by 320 integer CT decision grid, codes 0 through 4')
    return np.isin(labels,[1,2,3]),labels==1


def decisions(blind):
    with (blind/'areas.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==9,'all nine decisions required')
    clock.validate_codes(rows)
    for row in rows:
        code=row['code']
        require(row['surface'] in clock.SURFACES and
                clock.mesh(blind/code)==row['final_sha256'],'wrong final mesh')
        file=blind/(code+'.layers.tif')
        if row['independent_ct']=='unresolved':
            require(not file.exists() and float(row['connected_mm2'])==0,'unresolved task')
            continue
        require(row['independent_ct']=='verified','missing CT judgment')
        labels=tifffile.imread(file)
        sheet,face=split(labels)
        primary=blind/(code+'.tif')
        if primary.exists():
            require(np.array_equal(tifffile.imread(primary),sheet),'conflict with sheet decision')
        yield row,labels,sheet,face


def derive(blind):
    """Translate a single CT annotation into the existing pilot input."""
    tasks=list(decisions(blind))
    for row,labels,sheet,face in tasks:
        path=blind/(row['code']+'.tif')
        if not path.exists():
            tifffile.imwrite(path,sheet.astype('u1'),metadata=None)


def rates(trial,study,blind):
    annotations={r['code']:(v,s,f) for r,v,s,f in decisions(blind)}
    require(all((blind/(code+'.tif')).exists() for code in annotations),'run derive first')
    decide(trial,blind)
    primary=clock.report(study,blind)
    tasks=clock.collect(study)
    for result in primary:
        counts=np.zeros(5,dtype=np.int64)
        credit=0.
        for t in tasks:
            if t['arm']!=result['arm'] or t['code'] not in annotations:
                continue
            labels,sheet,face=annotations[t['code']]
            counts+=np.bincount(labels.ravel().astype(int),minlength=5)
            with np.load(trial/t['surface']/'scoring.npz') as data:
                area=data['quad_mm2']
                value=confirmed(face,area)
                require(value<=confirmed(sheet,area),'invalid subset')
            if t['outcome']=='done':
                credit+=value
        require(credit<=result['connected_mm2']+1e-6,'inconsistent totals')
        result.update(face_connected_mm2=credit,face_mm2_per_hour=3600*credit/result['seconds'],
                      verified_task_site_counts=dict(zip(
                          ['unresolved','target_face','other_face','face_unknown','different_sheet'],
                          counts.tolist())))
    return primary


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(required=True)
    for fn,fields in [(derive,'blind'),(rates,'trial study blind')]:
        cmd=sub.add_parser(fn.__name__)
        for field in fields.split():
            cmd.add_argument(field,type=Path)
        cmd.set_defaults(fn=fn)
    values=vars(p.parse_args())
    data=values.pop('fn')(**values)
    if data is not None:
        print(json.dumps(data,indent=2,allow_nan=False))
