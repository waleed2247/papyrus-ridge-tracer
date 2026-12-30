"""Compare v1.3 host and original review diagonals without changing the proposals."""
import argparse
import csv
import json
from pathlib import Path
import sys
from .core import review
from .loader import verified, MANIFEST


def compare(segments, legacy, stream):
    """Use the byte-reproduced original six-site report as a reference."""
    rows = json.loads(Path(legacy).read_text(encoding="utf-8"))
    if [d['site'] for d in rows] != list(range(1,7)):
        raise ValueError("Expected six archived sites")
    w = csv.writer(stream,lineterminator='\n')
    w.writerow('site method original_min_um host_min_um original_unsupported host_unsupported original_status host_status'.split())
    turn = None
    for r in rows:
        if r['turn'] != turn:
            grids = None
            turn = r['turn']
            grids = [verified(Path(segments) / f'w{n:03}') for n in (turn,turn-1,turn+1)]
        host = review(*grids,tuple(r['center_rc']),host_diagonal=True).report
        if (r.get('triangulation') or r['scan'] != host['scan']
                or r['window_sha256'] != host['window_sha256']
                or r['window_sha256'] != MANIFEST['native_windows'][str(r['site'])]
                or set(host['metrics']) != set(r['metrics'])):
            raise ValueError('Different inputs or alternatives')
        for name,old in r['metrics'].items():
            new=host['metrics'][name]
            if old['native_sha256'] != new['native_sha256']:
                raise ValueError('A preview changed')
            w.writerow([r['site'],name,old['minimum_gap_um'],new['minimum_gap_um'],
                        old['untrusted_points'],new['untrusted_points'],r['decision'],host['decision']])


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('segments')
    p.add_argument('legacy_report')
    opts=p.parse_args()
    compare(opts.segments,opts.legacy_report,sys.stdout)
