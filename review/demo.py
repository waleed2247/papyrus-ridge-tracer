"""Generate a synthetic exercise on a nearby filament missing from the mask."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage

from to_nml import export
from inspect_ct import inspect


def create(out):
    size = 112
    shape = (size,)*3
    z, y, x = np.ogrid[:size, :size, :size]
    cx = 53 + 2*np.sin(z/17.)
    cy = 52 + 3*np.cos(z/18.)
    primary = (x-cx)**2 + (y-cy)**2 < 3.5**2
    primary &= (z >= 10) & (z < 102)
    secondary = (x-70)**2 + (y-56-5*np.sin(z/17.))**2 < 3**2
    mask = primary | secondary
    # A third filament is present only in the synthetic intensity field.
    crossing = (z-55-.08*(y-50))**2 + (x-58)**2 < 2.7**2
    rng = np.random.default_rng(11)
    signal = ndimage.gaussian_filter((mask | crossing).astype(np.float32), 1.15)
    raw = (300+800*signal+50*rng.normal(size=shape)+45*np.sin(.6*x+.12*z)).astype(np.float32)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run = root/"run"
        name = "Simulated fibers"
        meta = dict(cube="s0_00000_00000_00000_112", shape=shape, origin_zyx=[0]*3, voxel_size_um=7.91)
        (root/"meta.json").write_text(json.dumps(meta))
        np.savez(root/"mask.npz", shape=shape, packed=np.packbits(mask))
        np.save(root/"fixture.npy", raw)
        tracer = Path(__file__).resolve().parents[1]/"trace_mask.py"
        subprocess.run([sys.executable, "-B", str(tracer), str(root/"mask.npz"), str(run)], check=True)
        nml = root/"paths.nml"
        export(root, run, nml, name)
        paths = ET.parse(nml).findall("thing")
        selected = min(paths, key=lambda t: int(t.find("nodes/node").get("x")))
        inspect(root, run, nml, root/"fixture.npy", out, seed=int(selected.get("id")),
                volume=name, origin_zyx=[0]*3, voxel_um=7.91, source="synthetic", confirm_aligned=True)
        body = out.read_text()
        out.write_text(body.replace('<h1 id="title">Generate an inspection page with inspect_ct.py</h1>',
            '<h1 id="title"></h1><p>At the midpoint, look for a third strand just beside the marked path. '
            'Its intensity appears in the simulation, but the input mask misses it. Move along the path to see where it passes.</p>'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    create(parser.parse_args().out)
