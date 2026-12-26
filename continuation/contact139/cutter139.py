"""OneSheet clean-kit diagnostics on frozen PHerc. 139 contact proposals.

Give a directory of tifxyz folders. Accept either 121x121 at five L0 voxels
or 31x31 at twenty L0 voxels. Use a separate work cache for real inputs.
No labels, hand traces, mesh adjustments or choice among proposals.
"""
from argparse import ArgumentParser
from contextlib import chdir
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import tifffile

PIN = '7248bc3f66b118582e000ba22760084a9781eb51f692218da9b7ec3cb27effcc'
SCAN = 'PHerc0139'
VOLUME = '20250728140407'


def load(archive, stage):
    if sha256(archive.read_bytes()).hexdigest() != PIN:
        raise ValueError('Expected OneSheet v0.19.0 onesheet-clean.zip')
    with ZipFile(archive) as z:
        z.extractall(stage)
    src = stage/'onesheet-clean'
    sys.path.insert(0, str(src))
    import clean_mesh as kit
    import piece_io, slip_field
    if any(Path(mod.__file__).resolve().parent != src for mod in (kit, piece_io, slip_field)):
        raise ValueError('Conflicting cutter imports')
    return kit, piece_io


def grid(folder, stage, kit, reader):
    meta = json.loads((folder/'meta.json').read_bytes())
    if meta.get('volume') != VOLUME or meta.get('format') != 'tifxyz':
        raise ValueError('Expected a L0 20250728140407 tifxyz')
    xyz = reader.coordinates(folder, (folder/'mask.tif').is_file(), strict=True)
    step = {(121,121,3):4, (31,31,3):1}.get(xyz.shape)
    if step is None:
        raise ValueError('Expected a 121 or 31 square grid')
    known = np.isfinite(xyz).all(-1)
    y,x = np.indices(known.shape)
    radius = len(x)//2
    disk = (x-radius)**2+(y-radius)**2 <= radius**2
    if not known[radius,radius] or not (known.all() or not (known&~disk).any()) or (xyz[known]<=0).any():
        raise ValueError('Expected the full grid or centered radius-60 disk')
    scale = meta.get('scale')
    if not isinstance(scale,list) or len(scale)!=2 or not np.allclose(scale,step/20,atol=1e-7,rtol=0):
        raise ValueError('Unexpected pitch')
    samples = np.where(known[::step,::step,None],xyz[::step,::step],-1).astype('<f4')
    dest = stage/'sampled'/folder.name
    dest.mkdir(parents=True)
    for i,c in enumerate('xyz'):
        tifffile.imwrite(dest/(c+'.tif'),samples[:,:,i])
    (dest/'meta.json').write_text(json.dumps(dict(format='tifxyz',volume=VOLUME,scale=[0.05,0.05])))
    own = {}
    key, converted = kit.mesh(str(dest),SCAN,own)
    if key != folder.name or key not in own or not np.array_equal(samples,np.nan_to_num(own[key][0],nan=-1)):
        raise ValueError('Grid did not follow the OneSheet other-scan branch')
    return converted, sha256(samples.tobytes()).hexdigest()


def classify(kit, name, xyz, normals, sheets, digest):
    if xyz.shape != (31,31,3) or not np.isfinite(xyz[15,15]).all():
        raise ValueError('Corrupt grid')
    count = int(np.isfinite(xyz).all(-1).sum())
    n = int((kit.trusted(xyz,normals) & np.isfinite(sheets)).sum())
    area = int(kit.quad_mask(kit.footprint(xyz)).sum())
    if not area:
        raise ValueError('Changed footprint')
    h = sha256()
    for a in (xyz,normals,sheets):
        h.update(np.ascontiguousarray(np.nan_to_num(a,nan=-1e6)).tobytes())
    rec = dict(patch=name,sampled_sha256=digest,fields_sha256=h.hexdigest(),vertices=count,
               trusted=n,quads=area,kept='',pieces='',center_kept='',center_quads='',
               decision='refused')
    if 2*n>=count:
        labels = kit.clean(xyz,normals,sheets)
        kept = int(kit.quad_mask(labels).sum())
        center = int(labels[15,15])
        attached = int(kit.quad_mask(labels==center).sum()) if center else 0
        if not 0<=attached<=kept<=area:
            raise ValueError('Inconsistent retention')
        rec.update(kept=kept,pieces=int(np.unique(labels[labels>0]).size),
                   center_kept=int(center>0),center_quads=attached,
                   decision='flag' if 5*kept<4*area else 'pass')
    return rec


def run(patches, out, cache, archive):
    if out.exists():
        raise FileExistsError(out)
    folders = sorted(p.parent for p in patches.glob('*/meta.json'))
    if len(folders)!=12 or set(folders)!={p.parent for p in patches.glob('*/x.tif')}:
        raise ValueError('Expected exactly twelve contact proposals')
    cache.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve()
        kit,reader = load(archive,stage)
        grids,digests = {},{}
        for folder in folders:
            grids[folder.name],digests[folder.name] = grid(folder,stage,kit,reader)
        with chdir(cache):
            rows = [classify(kit,name,xyz,normals,rho,digests[name])
                    for name,xyz,normals,rho in kit.lasagna(grids,SCAN)]
    if [r['patch'] for r in rows]!=list(grids):
        raise ValueError('Incomplete cutter output')
    with out.open('x',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('patches',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--cache',required=True,type=Path)
    parser.add_argument('--kit',required=True,type=Path)
    args=parser.parse_args()
    run(args.patches,args.out,args.cache,args.kit)
