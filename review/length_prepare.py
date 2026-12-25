"""Regenerate verified full three-axis NML files for Scroll 5, one cube at a time."""
import argparse
from pathlib import Path
import tempfile

from center_inputs import INDEX, check, export, verify
from local_windows import predict
from reproduce import digest


def create(name, gt, output):
    source = gt / 'data' / ('fibers_' + name)
    for file in ('mask.npz', 'meta.json'):
        verify(source / file, INDEX[name]['inputs'][file])
    path = output / (name + '.nml')
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        run = work / 'prediction'
        predict(source / 'mask.npz', run, 'three', INDEX[name]['side'])
        export(source, run, work / 'full.nml', 'local-frame-check')
        check(source, run, work / 'full.nml', 'local-frame-check')
        (work / 'full.nml').rename(path)
    print(name, digest(path), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('gt', type=Path)
    p.add_argument('out', type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    for name in sorted(INDEX, key=lambda n: (-INDEX[n]['side'], n)):
        if name.startswith('s5_'):
            create(name, a.gt, a.out)


if __name__ == '__main__':
    main()
