"""Prepare only the locked geometry for an external reader. No warnings or quality ranking."""
import argparse
import csv
from io import StringIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
import tifffile

from contact_ct import starts,digest
from fit import DATA,pin

NOTES = """# PHerc. 139 contact patches

Twelve single-point CT fits for the twelve supplied starts. The numbers match the CSV in order, 01 through 12. No hand continuations or reference unrollings were used in the fit.

- Scan 20250728140407. All coordinates are level 0 XYZ in voxels at 9.362 micrometres per voxel.
- Each folder is one standard tifxyz surface. Stack x.tif, y.tif and z.tif in that order, without applying the scale to their values. The 121 by 121 grids are float32. Invalid samples are (-1,-1,-1).
- Every supplied point is exactly at row 60, column 60 (zero-based). The nominal in-plane sampling interval is 5 scan voxels. Nominal radius 300 voxels or 2.809 mm. The boundary is masked. No starting strip, fibre direction or intended side was supplied. The patch extends all around the point.
- Please check the original intended fibre direction from the starting point. If checking both directions, record each separately. Is the fibre still on the same sheet through 2 mm? If it leaves, where does it first clearly depart? An optional 2.5 mm check is useful if the reference extends that far.
- Ambiguous contact, patch ending early, and reference ending early are useful separate outcomes. Please retain them. One crossing alone need not establish a departure. A brief note about how the comparison was done would help.
- Use your preferred return format. response.csv is an optional blank worksheet. No transfer of hand traces is required.

Predictions from Papyrus Ridge Tracer. CT data courtesy of the Vesuvius Challenge. Derived geometry for research under CC BY-NC 4.0. https://creativecommons.org/licenses/by-nc/4.0/
"""


def package(source,run,out):
    pin(source,DATA)
    seeds = starts(source)
    with (run/'audit.csv').open() as stream:
        audit = list(csv.DictReader(stream))
    if len(audit)!=12 or len(list((run/'patches').iterdir()))!=12:
        raise ValueError('Invalid case count')
    files = {'README.md':NOTES.encode()}
    blank = StringIO()
    writer = csv.writer(blank,lineterminator='\n')
    writer.writerow(['nr','direction','through_2mm','first_clear_departure_mm','at_2p5mm','evaluable_mm','notes'])
    for i,(seed,row) in enumerate(zip(seeds,audit,strict=True),1):
        name = f'{i:02d}.tifxyz'
        root = run/'patches'/name
        xyz = np.stack([tifffile.imread(root/(axis+'.tif')) for axis in 'xyz'],-1)
        if (row['patch']!=name or row['xyz_sha256']!=digest(xyz.tobytes())
                or not np.array_equal(seed,xyz[60,60])):
            raise ValueError('Changed proposal '+name)
        for n in ['meta.json','x.tif','y.tif','z.tif']:
            files[name+'/'+n]=(root/n).read_bytes()
        writer.writerow([i]+['']*6)
    files['response.csv'] = blank.getvalue().encode()
    files['SHA256SUMS'] = ''.join(f'{digest(files[name])}  {name}\n' for name in sorted(files)).encode()
    with ZipFile(out,'x') as archive:
        for name in sorted(files):
            info=ZipInfo(name,(2026,12,26,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            archive.writestr(info,files[name],compress_type=ZIP_DEFLATED,compresslevel=6)
    with ZipFile(out) as archive:
        if (archive.testzip() is not None or sorted(archive.namelist())!=sorted(files)
                or any(archive.read(n)!=data for n,data in files.items())):
            raise ValueError('Archive check failed')
    print(digest(out.read_bytes()),out.name)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('source','run','out'):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    package(a.source,a.run,a.out)
