"""Sensitivity experiment at the native CT pitch for all 40- and 80-cell extensions."""
import argparse
import json
from pathlib import Path

import edge


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('cases','cache','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--matched',action='store_true',
                   help='Match level-one physical filter scales and integration count')
    a = p.parse_args()
    pins = json.loads(Path(__file__).with_name('native_chunks.json').read_text())
    a.out.mkdir(parents=True,exist_ok=True)
    paths = sorted(path for path in a.cases.glob('*_extend_*') if len(edge.approved(path)[0]) <= 80)
    if len(paths) != 13:
        raise ValueError('Expected thirteen small cases')
    for path in paths:
        edge.run(path,a.cache,a.out,pins,level=0,matched=a.matched)


if __name__ == '__main__':
    main()
