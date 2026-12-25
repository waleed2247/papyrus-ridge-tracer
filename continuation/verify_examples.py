"""Replay the upstream thin-plate prediction in both public examples, CPU only."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from generate_cases import check_source
from score80 import published


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream',type=Path)
    parser.add_argument('cases',type=Path)
    a = parser.parse_args()
    check_source(a.upstream)
    rows = published(a.upstream)
    scripts = Path(__file__).parent
    sys.path.insert(0,str(a.upstream))
    from surfnet.common import tifxyz
    with TemporaryDirectory() as tmp:
        pred = Path(tmp)/'pred'
        pred.mkdir()
        out = Path(tmp)/'out'
        for ex in ('extension_1.9mm','hole_1.9mm'):
            example = a.upstream/'examples'/ex
            name = json.loads((example/'case.json').read_text())['name']
            export = Path(tmp)/ex
            subprocess.run([sys.executable,scripts/'export_case.py',a.upstream,a.cases,name,export],check=True)
            for filename in ('known.png','area.png'):
                with Image.open(export/filename) as x, Image.open(example/filename) as y:
                    np.testing.assert_array_equal(np.asarray(x),np.asarray(y))
            np.testing.assert_array_equal(tifxyz.read(export/'sheet.tifxyz')[0],tifxyz.read(example/'sheet.tifxyz')[0])
            with np.load(example/'arrays.npz',allow_pickle=False) as z:
                np.savez_compressed(pred/(name+'.npz'),Q=z['E'],VQ=z['K']|z['S'])
        subprocess.run([sys.executable,scripts/'score80.py',a.upstream,a.cases,pred,out],check=True)
        with (out/'pairs.csv').open() as f:
            pairs = list(csv.DictReader(f))
        if len(pairs)!=2:
            raise ValueError('missing examples')
        for pair in pairs:
            ref = rows[pair['case']]['methods']['E']
            if (float(pair['local_score']) != round(100*ref['score'],2) or
                    float(pair['local_wrong_pct']) != round(100*ref['wrong_sheet'],2)):
                raise ValueError('upstream thin-plate replay mismatch')
        print('Approved inputs and scores match both upstream examples.')


if __name__ == '__main__':
    main()
