"""Make label-free stride-four grids for the three original OneSheet windows."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
import tifffile

import rescue
from alternate import read
from cards import save
from onesheet_check import tif_grid

HERE = Path(__file__).resolve().parent
GUIDE = """# PHerc. 139 · 52 surfaces for a winding check

The three folders are the original z windows. Each contains patches/ with
stride-four TIFXYZ grids, in the coordinates of volume 20250728140407.
There are 13 replay controls and 39 alternative CT fits. The names are
opaque. There are no benchmark answers, fiber measurements or CT crops here.

Use the same numbered tracks, axis, sense and sampling as in the published
OneSheet v0.20.0 extension check. Work in fresh folders. Do not overwrite
your old patches or output. For each window, if the original numbered
windings/ and axis.json are available, link them into the matching fresh
folder beside patches/. Use your original --axis path instead if applicable.
With the OneSheet v0.20.0 environment, the command for each folder is

    python /path/to/link_windings.py /path/to/window --rays 0

The zero skips the downstream ray export. The winding screen still runs.
Please return each linked/patches.csv under its window name, with the
original columns patch,agree,winding,used. If possible, append the integer
seen count per patch from number_patches. It distinguishes sparse support
from competing winding numbers. If the original track caches are gone,
there is no need to reconstruct the windows just for this request.

The file SHA256SUMS covers all inputs. The public Papyrus Ridge script
handoff.py can match the opaque IDs back to the experiment. This is a
replay on previously studied locations. Outcomes already exist elsewhere.

Derived grids under CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/
CT and approved surface data from G. Angelotti et al., Vesuvius Challenge,
https://scrollprize.org/data#how-to-cite. Benchmark by Mihajlo Nestorović.
CT fits by Papyrus Ridge. Windings by OneSheet and lattice-unroll.
https://github.com/waleed2247/papyrus-ridge-tracer
https://github.com/praysimanjuntak/onesheet/tree/v0.20.0
"""


def assignments(external):
    rescue.load_cases(external)
    windows = {r['case']:r['window'] for r in json.loads(external.read_bytes())['rows']}
    fits = read(HERE/'stress_fits.csv')
    for name,mode in sorted(fits):
        ident = hashlib.sha256(('pherc139/'+name+'/'+mode).encode()).hexdigest()[:12]
        yield dict(window=windows[name], patch='p'+ident, case=name, mode=mode)


def build(stress, external, key, out):
    jobs = list(assignments(external))
    if len({r['patch'] for r in jobs}) != 52:
        raise ValueError('Invalid patch list')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root/'README.md').write_text(GUIDE)
        for job in jobs:
            src = stress/job['mode']/'pred'/(job['case']+'.npz')
            dest = root/job['window']/'patches'/job['patch']
            dest.parent.mkdir(parents=True,exist_ok=True)
            tif_grid(src,dest)
            with np.load(src,allow_pickle=False) as a:
                q = np.where(a['VQ'][::4,::4,None],a['Q'][::4,::4],-1).astype('f4')
            t = np.stack([tifffile.imread(dest/(k+'.tif')) for k in 'xyz'],-1)
            if t.dtype != q.dtype or t.shape != q.shape or t.tobytes()!=q.tobytes():
                raise ValueError('Grid changed during export')
        files = sorted(f for f in root.rglob('*') if f.is_file())
        manifest = root/'SHA256SUMS'
        manifest.write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+
                                    f.relative_to(root).as_posix()+'\n' for f in files))
        with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for f in files+[manifest]:
                item = zipfile.ZipInfo(f.relative_to(root).as_posix(),(2026,12,25,0,0,0))
                z.writestr(item,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(out) as z:
            if z.testzip() is not None or len(z.namelist()) != 210:
                raise ValueError('Invalid archive')
        save(jobs,key)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stress','external','key','out'):
        parser.add_argument(key,type=Path)
    build(**vars(parser.parse_args()))
