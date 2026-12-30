"""Compact, reproducible summary of two development replays. No human labels."""
import csv
import json
from pathlib import Path
import sys


def summarise(six, voluta, stream):
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['site','scan','turn','row','column','decision','fixed_points',
                     'unchecked_rim','unchecked_anchors','original_events',
                     'events_supported_by_3_rows','max_native_ridge_move_um',
                     'reasons','window_sha256'])
    for report,names in [(six,list(range(1,7))), (voluta,['t064','t016','t026','t034','t036'])]:
        data = json.loads(Path(report).read_text(encoding='utf-8'))
        if [e['site'] for e in data] != names:
            raise ValueError('Unexpected development sites')
        for d in data:
            metrics = d.get('metrics', {})
            events = metrics.get('original', {}).get('events')
            writer.writerow([d['site'], d['scan'], d['turn'], *d['center_rc'],
                             d['decision'],d['fixed_points'], d.get('unchecked_rim'),
                             d.get('unchecked_anchors'),len(events) if events is not None else '',
                             sum(e['trusted_rows']>=3 for e in events) if events is not None else '',
                             metrics.get('ridge',{}).get('move_um'),' '.join(d['reasons']),
                             d['window_sha256']])


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Supply the six and VOLUTA report.json paths in that order')
    summarise(*sys.argv[1:], sys.stdout)
