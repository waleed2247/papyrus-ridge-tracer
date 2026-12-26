"""Offline I/O for native, possibly sparse VC3D TIFXYZ patches.

Arrays use (row, column, XYZ) and isotropic scan voxels. Rotations change
grid indices only. Scale is in cells per voxel, not micrometres per voxel.
A checked strip or growth direction cannot be deduced from a channel name.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import shutil

import numpy as np
import tifffile

TURNS = dict(left=0, right=2, top=1, bottom=-1)
COORDS = ('x.tif','y.tif','z.tif')


def _rotate(array,side,sign):
    a = np.asarray(array)
    if a.ndim < 2 or side not in TURNS:
        raise ValueError('expected grid and checked side left, right, top or bottom')
    return np.rot90(a,sign*TURNS[side],axes=(0,1))


def orient(array,side):
    """Rotate the designated edge to the left without mirroring."""
    return _rotate(array,side,1)


def restore(array,side):
    """Return a grid from left-band orientation to its original orientation."""
    return _rotate(array,side,-1)


@dataclass(frozen=True,eq=False)
class Surface:
    path: Path
    xyz: np.ndarray
    valid: np.ndarray
    meta: dict
    scale: tuple
    channels: dict
    sha256: str
    files: dict

    @property
    def step_vox(self):
        return tuple(1/s for s in self.scale)

    @property
    def active_sha256(self):
        return digest(self.xyz[self.valid])


def digest(xyz):
    """Hash row-major little-endian float32 XYZ including any -1 triplets."""
    return sha256(np.asarray(xyz,dtype='<f4').tobytes()).hexdigest()


def _object(pairs):
    d = dict(pairs)
    if len(d)!=len(pairs):
        raise ValueError('duplicate JSON field')
    return d


def _numbers(value,n,key):
    a = np.asarray(value)
    if (a.shape!=(n,) or a.dtype.kind not in 'fiu' or not np.isfinite(a).all()
            or any(isinstance(x,bool) for x in value)):
        raise ValueError('invalid '+key)
    return a.astype(float)


def _metadata(raw,volume,level,pitch_um):
    meta = json.loads(raw,object_pairs_hook=_object)
    json.dumps(meta,allow_nan=False)
    if not isinstance(meta,dict) or meta.get('format')!='tifxyz':
        raise ValueError('expected TIFXYZ metadata')
    scale = _numbers(meta.get('scale'),2,'scale')
    if not (scale>0).all() or not np.isfinite(1/scale).all():
        raise ValueError('expected positive cells per voxel')
    if 'grid_offset' in meta:
        offset = _numbers(meta['grid_offset'],2,'grid_offset')
        if not (offset == np.round(offset)).all():
            raise ValueError('grid_offset must be integer row and column offsets')
    for key in ('units','coordinate_units'):
        if key in meta and str(meta[key]).strip().lower() not in ('voxel','voxels','vox','vx'):
            raise ValueError('expected coordinates in scan voxels')
    for key in ('volume','volume_id'):
        if key in meta:
            actual = meta[key]
            if type(actual) not in (str,int) or not str(actual).strip() or (
                    volume is not None and str(volume)!=str(actual)):
                raise ValueError('inconsistent scan volume')
            volume = actual
    if 'level' in meta and (type(meta['level'])!=int or meta['level']<0
                             or (level is not None and meta['level']!=level)):
        raise ValueError('inconsistent scan level')
    for pitch in (pitch_um,meta.get('voxelsize'),meta.get('pitch_um'),meta.get('voxel_size_um')):
        if pitch is None:
            continue
        values = _numbers(pitch,3,'voxel pitch') if isinstance(pitch,list) else _numbers([pitch],1,'voxel pitch')
        if pitch_um is None:
            pitch_um = float(values[0])
        if not (values>0).all() or not np.allclose(values,pitch_um,rtol=1e-5,atol=0):
            raise ValueError('inconsistent isotropic voxel pitch')
    return meta,tuple(map(float,scale))


def _plane(path):
    with tifffile.TiffFile(path) as file:
        if len(file.pages)!=1:
            raise ValueError('expected a single plane in '+path.name)
        page=file.pages[0]
        tag=page.tags.get('Orientation')
        if (len(page.shape)!=2 or min(page.shape)<2 or page.samplesperpixel!=1 or
                (tag is not None and int(tag.value)!=1)):
            raise ValueError('expected top-left scalar grid in '+path.name)
        a=page.asarray()
    if a.dtype.kind not in 'buif' or not np.isfinite(a).all():
        raise ValueError('invalid channel '+path.name)
    return a


def _valid(xyz):
    if (xyz.ndim!=3 or xyz.shape[2]!=3 or xyz.dtype!=np.dtype('<f4')
            or not np.isfinite(xyz).all()):
        raise ValueError('expected finite float32 XYZ')
    valid=(xyz>=0).all(axis=2)
    if not valid.any() or not (xyz[~valid]==-1).all():
        raise ValueError('expected nonnegative XYZ or full -1 triplets')
    return valid


def _file_sha(path):
    with path.open('rb') as stream:
        h=sha256()
        for data in iter(lambda:stream.read(1024*1024),b''):
            h.update(data)
    return h.hexdigest()


def read(path, *, volume=None, level=None, pitch_um=None):
    """Read a native patch. Optional scan assertions check supplied metadata only."""
    d=Path(path).resolve(strict=True)
    files={}
    for f in sorted(d.iterdir()):
        if f.is_symlink() or not f.is_file():
            raise ValueError('unsupported link or directory '+f.name)
        if f.name!='meta.json' and f.suffix.lower() not in ('.tif','.tiff'):
            raise ValueError('unrecognized sidecar '+f.name)
        files[f.name]=_file_sha(f)
    if not set((*COORDS,'meta.json')) <= files.keys():
        raise ValueError('missing XYZ or meta.json')
    if len({name.casefold() for name in files})!=len(files):
        raise ValueError('ambiguous filenames')
    meta,scale=_metadata((d/'meta.json').read_bytes(),volume,level,pitch_um)
    axes=[_plane(d/key) for key in COORDS]
    if any(a.dtype!=np.dtype('<f4') for a in axes):
        raise ValueError('coordinate planes require float32')
    xyz=np.stack(axes,axis=-1)
    valid=_valid(xyz)
    channels={}
    for name in files:
        if name in COORDS or name=='meta.json':
            continue
        if Path(name).stem.lower() in 'xyz' and len(Path(name).stem)==1:
            raise ValueError('ambiguous coordinate channel')
        plane=_plane(d/name)
        if plane.shape!=valid.shape:
            raise ValueError('mismatched channel '+name)
        plane.flags.writeable=False
        channels[name]=plane
    xyz.flags.writeable=False
    valid.flags.writeable=False
    return Surface(d,xyz,valid,meta,scale,channels,digest(xyz),files)


def write(surface,xyz,out,*,allowed=None):
    """Write a new review copy. Never overwrite an existing path or resample."""
    out=Path(out)
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    if out.resolve().is_relative_to(surface.path):
        raise ValueError('output must be outside the original mesh')
    origin=read(surface.path)
    if origin.files!=surface.files or origin.sha256!=surface.sha256:
        raise ValueError('source changed since loading')
    q=np.asarray(xyz)
    if q.shape!=origin.xyz.shape or not np.array_equal(_valid(q),origin.valid):
        raise ValueError('shape, orientation or valid footprint changed')
    changed=(q!=origin.xyz).any(axis=2)
    if allowed is not None:
        mask=np.asarray(allowed)
        if mask.dtype!=bool or mask.shape!=changed.shape or (changed & ~mask).any():
            raise ValueError('edit outside the allowed mask')
    meta=dict(origin.meta)
    if changed.any():
        for name in origin.channels:
            if Path(name).stem.lower() not in ('generations','generation','mask','labels','label'):
                raise ValueError('unverified channel semantics for edited surface '+name)
        for key in ('area','area_cm','area_cm2','area_mm2','area_px2','area_vx2','area_voxels','bbox_transformed'):
            meta.pop(key,None)
    active=q[origin.valid]
    meta['bbox']=[active.min(0).tolist(),active.max(0).tolist()]
    # Do not duplicate a stored identifier in a fresh candidate.
    meta.pop('uuid',None)
    # Exclusive creation. Write meta.json last, after verifying every raster.
    out.mkdir()
    try:
        for i,key in enumerate(COORDS):
            tifffile.imwrite(out/key,q[...,i],metadata=None)
            if not np.array_equal(_plane(out/key),q[...,i]):
                raise ValueError('coordinate readback mismatch')
        for name in origin.channels:
            shutil.copyfile(origin.path/name,out/name)
            if _file_sha(out/name)!=origin.files[name]:
                raise ValueError('channel changed while copying '+name)
        (out/'meta.json').write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n')
        saved=read(out)
        if saved.sha256!=digest(q) or saved.meta!=meta:
            raise ValueError('output did not round-trip')
        return saved
    except Exception:
        shutil.rmtree(out)
        raise
