"""Replay every CT contour in an offline six-site comparison."""
import json
from pathlib import Path
import sys
from . import build, sections

KIT='c71e15d15259e079c660453dd863dbef27975c118dd66923f03223b62a8744c5'


def verify(html,diagnostics):
    data=build.read_page(html)
    if data['kit']!=KIT:
        raise ValueError('Expected the pinned six-site review data')
    inputs=sections._checked_grids(json.loads(Path(diagnostics).read_text(encoding='utf8')))
    frames=0
    for s,(target,ridge,bend) in zip(data['cases'],inputs,strict=True):
        for frame in s['frames']:
            sections.check_image(frame['image'],frame['sha256'])
            for name,mesh in [('original',target),('ridge',ridge),('bend',bend),('sampled',ridge[::3,::3])]:
                xyz=sections.contours(mesh,frame['f'],frame['u'],frame['v'])
                if not sections.match(xyz,frame['paths'][name]) <= (0.0005001 if name=='sampled' else 0.000000501):
                    raise ValueError(f'Unexpected {name} geometry on frame {frames}')
            frames+=1
    if frames!=50:
        raise ValueError('Expected all frames')
    print('Verified six native grids and their two previews, 50 CT pixel hashes and 200 contour sets.')


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Supply the comparison HTML and six-site diagnostics.json')
    verify(*sys.argv[1:])
