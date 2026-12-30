"""Opt-in native PHerc. 139 XY cuts. No CT retrieval, registration or mesh writes."""
import base64
import hashlib
import io
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image

from .sections import contours

HEADER = dict(scan='20260102150214', level=0, voxel_um=2.399, axes='ZYX',
              native_unannotated=True)


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _png(a):
    if not isinstance(a, np.ndarray) or a.dtype != np.uint8 or a.shape != (397,397):
        raise ValueError('Expected 397 by 397 uint8 pixels in YX order')
    if a.min()==a.max():
        raise ValueError('Empty CT contrast')
    buf = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(a)).save(buf,format='PNG')
    return buf.getvalue()


def _validate(m):
    if (type(m) is not dict or set(m)!=set(HEADER)|{'center_xy','source','planes'}
            or any(type(m[k])!=type(v) or m[k]!=v for k,v in HEADER.items())):
        raise ValueError('Expected native unannotated level-zero PHerc. 139 data in ZYX')
    xy,src,planes = m['center_xy'],m['source'],m['planes']
    if (type(xy) is not list or len(xy)!=2 or any(type(i) is not int or not 198<=i<2**30 for i in xy)
            or type(src) is not str or not src.strip() or len(src)>200 or not src.isprintable()
            or type(planes) is not list or not 1<=len(planes)<=17):
        raise ValueError('Invalid crop centre, source or plane count')
    values = set()
    for e in planes:
        if (type(e) is not dict or set(e)!={'file','z','sha256'} or type(e['z']) is not int
                or not 0<=e['z']<2**30 or e['z'] in values or e['file']!=str(e['z'])+'.png'
                or type(e['sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',e['sha256'])):
            raise ValueError('Expected distinct integer Z, Z.png names and pixel hashes')
        values.add(e['z'])


def write_crops(folder, center_xy, source, planes):
    """Write new files from {integer_z: uint8_YX}. Calling attests to HEADER."""
    if type(planes) is not dict or not 1<=len(planes)<=17:
        raise ValueError('Supply 1–17 XY sections keyed by integer Z')
    target = Path(folder)
    entries = []
    buffers = {}
    for z,a in planes.items():
        if type(z) is not int or not 0<=z<2**30:
            raise ValueError('Expected native integer slice indices')
        name = str(z)+'.png'
        buffers[name] = _png(a)
        entries.append(dict(z=z,file=name,sha256=_digest(a.tobytes())))
    m = dict(HEADER,center_xy=list(center_xy),source=source,planes=entries)
    _validate(m)
    target.mkdir(exist_ok=False)
    buffers['manifest.json'] = json.dumps(m,indent=2).encode()
    for name, data in buffers.items():
        with (target/name).open('xb') as out:
            out.write(data)
    return target/'manifest.json'


def _read(path,limit):
    if any(x.is_symlink() for x in (path,*path.parents)) or not path.is_file():
        raise ValueError('Expected a regular local file without symlinks')
    with path.open('rb') as stream:
        b = stream.read(limit+1)
    if len(b)>limit:
        raise ValueError('Oversized crop or manifest')
    return b


def _unique(items):
    if len(dict(items))!=len(items):
        raise ValueError('Duplicate manifest keys')
    return dict(items)


def _image(path, digest):
    raw = _read(path,512*1024)
    if (raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:24]!=b'IHDR\x00\x00\x01\x8d\x00\x00\x01\x8d'
            or raw[24:26]!=b'\x08\x00'):
        raise ValueError('Expected raw 397 by 397 greyscale PNG')
    with Image.open(io.BytesIO(raw),formats=['PNG']) as im:
        if (im.mode!='L' or im.size!=(397,397) or im.n_frames!=1
                or 'transparency' in im.info or im.getexif().get(274,1)!=1):
            raise ValueError('Invalid PNG orientation or channels')
        a = np.asarray(im)
    if _digest(a.tobytes())!=digest:
        raise ValueError('CT pixel hash mismatch')
    return base64.b64encode(_png(a)).decode('ascii')


def _visible(lines):
    # Slab intersection against the finite pixel-centre square.
    for x,y,u,v in lines:
        lo,hi = 0.,1.
        for a,b in ((x,u),(y,v)):
            if a==b:
                if abs(a)>198:
                    hi=-1
            else:
                p,q=sorted(((-198-a)/(b-a),(198-a)/(b-a)))
                lo,hi=max(lo,p),min(hi,q)
        if lo<hi:
            return True
    return False


def local_site(view, manifest_path):
    """Draw native, host-diagonal cuts for a fresh SiteSession.inspect result."""
    path = Path(manifest_path)
    m = json.loads(_read(path,16384).decode('utf-8'),object_pairs_hook=_unique)
    _validate(m)
    r = view.report
    if (r.get('scan')!=HEADER['scan'] or r.get('pitch_um')!=2.399 or r.get('stride')!=3
            or r.get('triangulation')!='top_right_to_bottom_left' or r.get('mode')!='review_only'
            or r.get('automatic_write') is not False or r.get('turn') not in (69,70,71)):
        raise ValueError('Use a PHerc. 139 SiteSession with host_diagonal=True')
    grids = dict(original=view.original)
    if 'tear_or_intentional_cut' in r['reasons']:
        if view.previews or r['decision']!='HOLD':
            raise ValueError('Inconsistent tear')
    else:
        if not {'ridge','bend'}<=view.previews.keys():
            raise ValueError('Missing geometry')
        grids.update(ridge=view.previews['ridge'],bend=view.previews['bend'])
    for method,a in grids.items():
        wanted = r['window_sha256'] if method=='original' else r['metrics'][method]['native_sha256']
        if (a.shape!=(31,31,3) or a.dtype!=np.float32 or
                _digest(np.asarray(a,dtype='<f4').tobytes())!=wanted):
            raise ValueError('Changed native geometry')
    a,b,c = map(float,view.original[15,15])
    x,y = m['center_xy']
    planes = sorted(m['planes'],key=lambda p:p['z'])
    dz = [abs(e['z']-c) for e in planes]
    if min(dz)>.5 or max(abs(x-a),abs(y-b),*dz)>96:
        raise ValueError('Centre near the nominated vertex and include its nearest Z')
    frames = []
    for e in planes:
        z = e['z']
        image = _image(path.parent/e['file'],e['sha256'])
        f,u,v = [x,y,z],[1,0,0],[0,1,0]
        paths = {}
        for method,grid in grids.items():
            lines = contours(grid,f,u,v)
            if not _visible(lines):
                raise ValueError(f'No visible {method} section at Z {z}')
            paths[method] = lines.round(6).tolist()
        frames.append(dict(image=image,sha256=e['sha256'],point='Marker',kind='xy',
                           f=f,u=u,v=v,valid=1.0,caption=f'Z {z}',paths=paths))
    return dict(site=1,turn=r['turn'],center_rc=r['center_rc'],frames=frames,start=dz.index(min(dz)))
