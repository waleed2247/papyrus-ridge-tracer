"""Exercise the read-only v1.3 overlay on the previously reviewed sites."""
from pathlib import Path
import sys
import numpy as np

from . import overlay, review
from .__main__ import six
from .loader import verified


def check(segments):
    current = target = None
    count = 0
    for site, v in six(segments):
        turn = v.report['turn']
        if current != turn:
            target = None
            target = verified(segments / f'w{turn:03}')
            current = turn
        if v.report['decision'] != 'HOLD' or v.report['selection'] is not None:
            raise ValueError('Unexpected disposition in historical replay')
        if not np.array_equal(v.selected_copy(), v.original):
            raise ValueError('Hold changed a coordinate')
        for method in v.previews:
            try:
                overlay(target,v,method)
            except ValueError:
                pass
            else:
                raise ValueError('Unselected overlay did not require opt-in')
            layer = overlay(target,v,method,diagnostic=True)
            i,j = layer.rc.T
            if not np.array_equal(layer.before, target.xyz[i,j]):
                raise ValueError('Origin mismatch')
            a,b = v.report['origin_rc']
            local = v.original.copy()
            local[i-a,j-b] = layer.preview
            if not np.array_equal(local, v.previews[method]):
                raise ValueError('Round trip mismatch')
            local[i-a,j-b] = layer.before
            if not np.array_equal(local, v.original):
                raise ValueError('Reverting the copy failed')
            print(site, method, len(i), 'diagnostic points verified')
        count += 1
    if count != 6:
        raise ValueError('Expected six sites')
    # After the historical replay, exercise the separate informed review path.
    del target
    grids = [verified(segments/f'w{n:03}') for n in (71,70,72)]
    held = review(*grids,(1707,1032),tear=True)
    if held.previews or held.report['decision'] != 'HOLD':
        raise ValueError('A declared tear should suppress all proposals')
    print('Declared tear at site 3 suppressed all previews')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Supply the path to the v1.3 segments directory')
    check(Path(sys.argv[1]))
