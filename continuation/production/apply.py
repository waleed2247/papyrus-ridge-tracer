"""Propose a separate smooth TIFXYZ edit for one registered GrowPatch run."""
from argparse import ArgumentParser, Namespace
import json
from pathlib import Path
import time

from refine import execute, SCANS


def apply(run,output,scan,level,download=False,pins=None):
    report=run/'report.json'
    if report.exists():
        raw=json.loads(report.read_bytes())
        if raw.get('growpatch_failed') or not 0 < float(raw['covered']) <= 1:
            raise ValueError('failed or fully bridged GrowPatch input')
    files=(run/'surface',run/'known.png',run/'area.png')
    if not all(p.exists() for p in files):
        raise ValueError('expected a registered run with surface/, known.png and area.png')
    if output.exists() or any(output.resolve().is_relative_to(p.resolve()) for p in (files[0],level)):
        raise ValueError('use a fresh output path outside the surface and M7 level')
    return execute(Namespace(surface=files[0],known=files[1],area=files[2],level=level,
                             out=output,scan=scan,download=download,pins=pins,mode='smooth'))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('run',type=Path,help='directory containing surface/, known.png and area.png')
    cli.add_argument('output',type=Path,help='new directory for the candidate and audit')
    cli.add_argument('--scan',required=True,choices=SCANS,help='139 uses L0 XYZ, 332 uses L2 XYZ')
    cache=cli.add_mutually_exclusive_group(required=True)
    cache.add_argument('--level',type=Path,help='offline M7 Zarr level 0 directory')
    cache.add_argument('--download',type=Path,help='cache only the required public M7 chunks under this directory')
    cli.add_argument('--pins',type=Path,help='optional exact M7 footprint manifest')
    args=cli.parse_args()
    level=args.level or args.download/SCANS[args.scan][0]/'0'
    start=time.perf_counter()
    record=apply(args.run,args.output,args.scan,level,args.download is not None,args.pins)
    print('Preserved',record['seed_vertices'],'approved vertices. Moved',record['updated'],
          'target vertices by at most',round(record['max_displacement_voxels'],5),'voxels.')
    print('Output SHA-256',record['output_sha256'])
    print('Elapsed seconds',round(time.perf_counter()-start,3))
    print('Inspect the new surface against CT before accepting it. Displacement alone cannot verify sheet identity.')
