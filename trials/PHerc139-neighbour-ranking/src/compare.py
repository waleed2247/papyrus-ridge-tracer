"""Check discrete counts and numerical answers. Allow minor platform rounding."""
from pathlib import Path
import csv,math,sys,json
def compare(a,b):
    x=Path(a);y=Path(b)
    for f in ['primary.csv','vertex.csv','known.csv','followup.csv']:
        with (x/f).open() as old, (y/f).open() as new:
            for r,s in zip(csv.DictReader(old),csv.DictReader(new),strict=True):
                assert set(r)==set(s)
                for key, v in r.items():
                    if s[key]==v or key=='scores_sha256':continue
                    assert math.isclose(float(s[key]),float(v),rel_tol=1e-9,abs_tol=1e-7),(f,r['record'],key)
    assert json.loads((x/'summary.json').read_text())==json.loads((y/'summary.json').read_text())
    print('Reproducibility check passed')
if __name__=='__main__':compare(*sys.argv[1:])
