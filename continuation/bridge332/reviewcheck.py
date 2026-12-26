"""Privately score a completed cards.py review and check for presentation cues.

    python reviewcheck.py reviewfolder response.csv output.json

Keep the response, assignment key and review report local. Only aggregate
statistics are emitted. Exclude the first three displayed cases in a sensitivity
analysis because the original release illustrates them with method names.
Visible time includes idle periods and revisits. The exploratory cue screen
asks how often a simple image or mesh feature could identify a method without
any reviewer decisions. This cannot establish what the reviewer noticed,
correct sheet identity, writing-face safety or an improvement in productivity.
"""
import argparse
from base64 import b64decode
import csv
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
from statistics import median

from PIL import Image, ImageStat


CHOICES = ('A', 'B', 'Both', 'Neither', 'Uncertain')
RESPONSES = ['site', 'choice', 'possible_face_drift', 'visible_s']


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(path, fields):
    records = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream, strict=True)
        require(rows.fieldnames == fields, 'unexpected CSV header')
        for row in rows:
            require(None not in row and None not in row.values(), 'wrong CSV width')
            site = row['site']
            require(re.fullmatch(r'R[0-9]{3}', site) and 1 <= int(site[1:]) <= 166,
                    'invalid PHerc. 332 site ID')
            require(site not in records, 'duplicate site ID')
            records[site] = row
    require(records, 'empty CSV')
    return records


def read_cases(folder):
    # Parse only the data array. Never execute the supplied HTML.
    source = (folder/'review.html').read_text(encoding='utf-8')
    marker = 'const cases='
    require(source.count(marker) == 1, 'missing or ambiguous reviewer array')
    cases, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1].lstrip())
    require(isinstance(cases, list) and cases, 'empty viewer')
    require(all(isinstance(x, dict) and isinstance(x.get('site'), str) for x in cases),
            'malformed viewer record')
    return cases


def brightness(data):
    with Image.open(BytesIO(b64decode(data, validate=True)), formats=['PNG']) as image:
        require(image.width <= 1024 and image.height <= 1024, 'unexpected render size')
        return ImageStat.Stat(image.convert('L')).mean[0], image.size


def segments(paths):
    require(isinstance(paths, list) and len(paths) == 3, 'expected three XY cuts')
    count = 0
    for cut in paths:
        require(isinstance(cut, list), 'invalid XY cut')
        for edge in cut:
            require(isinstance(edge, list) and len(edge) == 2 and
                    all(isinstance(p, list) and len(p) == 2 and
                        all(type(x) in (float, int) and math.isfinite(x) for x in p)
                        for p in edge), 'invalid XY segment')
            count += 1
    return count


def cue_screen(cases, key):
    def stats():
        return {'papyrus_greater': 0, 'sheetstack_greater': 0, 'equal': 0}

    intensity, density = stats(), stats()
    for case in cases:
        require(all(isinstance(case.get(k), list) and len(case[k]) == 2
                    for k in ('surface', 'paths')), 'expected two review panels')
        views = [brightness(im) for im in case['surface']]
        require(views[0][1] == views[1][1], 'unequal render dimensions')
        index = 'AB'.index(key[case['site']]['papyrus'])
        for counts, pair in ((intensity, [s[0] for s in views]),
                             (density, [segments(v) for v in case['paths']])):
            p, s = pair[index], pair[1-index]
            counts['papyrus_greater' if p > s else 'sheetstack_greater' if s > p else 'equal'] += 1
    return {'mean_grayscale_of_flat_render': intensity,
            'number_of_mesh_segments_across_three_XY_cuts': density}


def summary(cases, key, replies):
    choices = dict.fromkeys(CHOICES, 0)
    exclusive = {'papyrus_only': 0, 'sheetstack_only': 0}
    by_side = {side: dict.fromkeys(CHOICES, 0) for side in 'AB'}
    flags, times = 0, []
    for case in cases:
        k = case['site']
        side, r = key[k]['papyrus'], replies[k]
        choice = r['choice']
        require(choice in CHOICES, 'invalid or pending decision')
        require(r['possible_face_drift'] in ('0', '1'), 'invalid face drift flag')
        require(re.fullmatch(r'[0-9]{1,12}(?:\.[0-9]{1,2})?', r['visible_s'])
                and float(r['visible_s']) > 0, 'expected positive visible seconds')
        flags += int(r['possible_face_drift'])
        times.append(float(r['visible_s']))
        by_side[side][choice] += 1
        choices[choice] += 1
        if choice in ('A', 'B'):
            exclusive['papyrus_only' if choice == side else 'sheetstack_only'] += 1
    return {'sites': len(cases), 'choices': choices, 'exclusive_preferences': exclusive,
            'choices_by_papyrus_side': by_side, 'possible_face_drift_flags': flags,
            'visible_seconds': {'total': round(math.fsum(times), 2),
                                'median': round(median(times), 3) if times else None,
                                'below_5_seconds_count': sum(s < 5 for s in times)}}


def audit(folder, response, seed='pherc332'):
    cases = read_cases(folder)
    keys = [p for p in (folder/'key.csv', folder/'coordinator/key.csv') if p.is_file()]
    require(len(keys) == 1, 'expected one key.csv in the review or coordinator folder')
    key = table(keys[0], ['site', 'papyrus'])
    replies = table(response, RESPONSES)
    require([c['site'] for c in cases] == list(key) and key.keys() == replies.keys(),
            'viewer, key and response must cover the same sites exactly once in viewer/key order')
    for k, row in key.items():
        flip = sha256((seed+k).encode()).digest()[0] % 2
        require(row['papyrus'] == ('A' if flip else 'B'), 'assignment key disagrees with seed')
    return {'key_and_site_checks': 'passed',
            'all': summary(cases, key, replies),
            'excluding_first_three_displayed': summary(cases[3:], key, replies),
            'exploratory_method_cues': cue_screen(cases, key),
            'interpretation': ('One reviewer. Choices describe preference. Visible seconds include '
                               'idle time. Presentation cues may reveal method identity. Physical '
                               'accuracy, accepted area and time savings remain unmeasured.')}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('reviewfolder', 'response', 'output'):
        cli.add_argument(name, type=Path)
    cli.add_argument('--seed', default='pherc332', help='seed originally used by cards.py')
    args = cli.parse_args()
    report = audit(args.reviewfolder, args.response, args.seed)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
