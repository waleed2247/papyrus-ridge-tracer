"""Produce or verify the exact Ridge paths used in the subvoxel experiment."""
import json
from pathlib import Path
import sys
import tempfile

from scrollgt.fibers.skeleton_io import parse_nml
from to_nml import export, packed_mask
from check_nml import check
from recenter import proposals

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_ct import load_ct
from reproduce import ROOT, verify
from trace_mask import trace


INDEX = json.loads((ROOT / "manifest.json").read_text())["cubes"]
HASHES = json.loads(Path(__file__).with_name("center_inputs.json").read_text())
DATASET = "local-frame-check"


def prepare(name, gt, ct, nml_dir=None, copy_to=None):
    """Read only metadata, masks, CT and full NML. No annotations."""
    row = INDEX[name]
    cube = gt / "data" / ("fibers_" + name)
    for f in ("meta.json", "mask.npz"):
        verify(cube / f, row["inputs"][f])
    meta = json.loads((cube / "meta.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        if nml_dir is None:
            run = Path(tmp) / "run"
            if trace(cube / "mask.npz", run, "ridge") != row["outputs"]["ridge"]:
                raise ValueError("incorrect Ridge run")
            path = Path(tmp) / "full.nml"
            export(cube, run, path, DATASET)
            check(cube, run, path, DATASET)
        else:
            path = nml_dir / (name + ".nml")
        verify(path, HASHES[name])
        if copy_to is not None:
            with copy_to.open("xb") as output:
                output.write(path.read_bytes())
        seeds = parse_nml(path, origin_zyx=tuple(meta["origin_zyx"]))
    mask = packed_mask(cube / "mask.npz", tuple(meta["shape"])).view("u1")
    options = proposals(seeds, mask, load_ct(ct, name), name)
    return cube, seeds, options
