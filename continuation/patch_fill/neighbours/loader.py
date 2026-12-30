"""Read original development meshes without stripping or changing sidecars."""

import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Grid


_XYZ = {"meta.json", "x.tif", "y.tif", "z.tif"}
_START = _XYZ | {"support.tif", "others_agree.tif"}
_VOLUTA = _XYZ | {"mark.tif"}
_MARKS = {"1": "papyrus is near", "2": "over a hole",
          "3": "stretched", "4": "the number may be wrong"}
_START_VOLUME = "20260102150214-2.399um-0.2m-78keV-masked"
# No implicit rescaling or cross-scan registration.
_VOLUMES = {
    "20250728140407": ("PHerc0139", 9.362, 16, 118),
    "20251217075048": ("PHerc1667", 2.399, 64, 41),
}


def _hashes(folder):
    if any(p.is_symlink() for p in (folder, *folder.parents)):
        raise ValueError("Use a real mesh directory without symbolic links")
    files = sorted(folder.iterdir())
    if {p.name for p in files} not in (_START, _VOLUTA):
        raise ValueError("Unexpected or missing mesh files. Preserve all sidecars.")
    result = {}
    for path in files:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular mesh files")
        with path.open("rb") as stream:
            result[path.name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def _unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate metadata key")
    return dict(pairs)


def _profile(meta, start):
    if meta["format"] != "tifxyz" or meta["type"] != "seg":
        raise ValueError("Expected a tifxyz segment")
    keys = {"volume", "format", "type", "uuid", "bbox", "area_cm2", "scale"}
    scan = meta["volume"]
    if start:
        keys |= {"winding", "grid", "grid_orientation", "name", "source", "area_vx2"}
        n, step = meta["winding"], 20
        if (scan != _START_VOLUME or type(n) is not int or not 68 <= n <= 72
                or meta["grid"] != "flat"
                or set(meta["grid_orientation"]) != {"z_direction_is_top_to_bottom"}
                or meta["grid_orientation"]["z_direction_is_top_to_bottom"] is not True
                or not re.fullmatch(rf"PHerc0139_w{n:03}_start_[0-9a-f]{{8}}", meta["uuid"])
                or meta["name"] != f"PHerc0139 w{n:03} slices 900-10700"
                or meta["source"] != "villa spiral fit corrected by spiral-fit-repair"):
            raise ValueError("Expected PHerc. 139 start pack v1.3 in its original frame")
        scan = scan.split("-")[0]
    else:
        keys |= {"scroll", "voxel_um", "turn", "layer"}
        scroll, pitch, step, last = _VOLUMES[scan]
        n = meta["turn"]
        if (type(n) is not int or not 1 <= n <= last or meta["scroll"] != scroll
                or meta["voxel_um"] != pitch or meta["layer"] != "a"):
            raise ValueError("Unknown VOLUTA turn, volume, pitch or layer")
        if scroll == "PHerc1667":
            keys |= {"marks", "name"}
            if meta["marks"] != _MARKS or meta["name"] != f"{scroll}_t{n:03}":
                raise ValueError("Inconsistent VOLUTA name or mark definitions")
        else:
            keys |= {"read_cm2", "over_holes_cm2", "steps_cm2", "in_doubt_cm2"}
            if meta["uuid"] != f"{scroll}_t{n:03}":
                raise ValueError("Inconsistent VOLUTA turn")
    if set(meta) != keys or meta["scale"] != [1 / step, 1 / step]:
        raise ValueError("Unsupported metadata or grid scale")
    return scan, n, step


def _plane(path, shape=None):
    is_mark = path.name == "mark.tif"
    with Image.open(path, formats=["TIFF"]) as image:
        if (image.n_frames != 1 or image.mode != ("L" if is_mark else "F")
                or image.tag_v2.get(274, 1) != 1
                or image.tag_v2.get(258) != ((8,) if is_mark else (32,))):
            raise ValueError(f"Invalid TIFF type, orientation or page count in {path.name}")
        data = np.asarray(image)
    if (data.ndim != 2 or min(data.shape) < 2
            or (shape is not None and data.shape != shape)
            or not np.isfinite(data).all()):
        raise ValueError(f"Invalid shape or non-finite values in {path.name}")
    return data


def _load(folder):
    hashes = _hashes(folder)
    start = set(hashes) == _START
    meta = json.loads((folder / "meta.json").read_text(encoding="utf8"),
                      object_pairs_hook=_unique)
    scan, turn, step = _profile(meta, start)
    x = _plane(folder / "x.tif")
    xyz = np.empty((*x.shape, 3), dtype=np.float32)
    xyz[:, :, 0] = x
    for i, axis in enumerate(("y", "z"), 1):
        xyz[:, :, i] = _plane(folder / f"{axis}.tif", x.shape)
    valid = (xyz >= 0).all(axis=-1)
    if not valid.any() or not (valid | (xyz == -1).all(axis=-1)).all():
        raise ValueError("Expected native XYZ or complete (-1, -1, -1) triplets")
    bbox = np.asarray(meta["bbox"])
    bounds = [[fn(plane[valid]) for plane in np.moveaxis(xyz, -1, 0)]
              for fn in (np.min, np.max)]
    # VOLUTA 139 rounds metadata to a tenth of a voxel.
    if bbox.shape != (2, 3) or not np.allclose(bbox, bounds, atol=.051, rtol=0):
        raise ValueError("Mesh coordinates disagree with the source bounds")
    dz = np.diff(xyz[:, :, 2], axis=0)[valid[1:] & valid[:-1]]
    if not dz.size or not .5 * step <= np.median(dz) <= 1.5 * step:
        raise ValueError("Expected increasing Z along rows at the declared scale")
    if start:
        support = _plane(folder / "support.tif", x.shape)
        votes = _plane(folder / "others_agree.tif", x.shape)
        if np.any(support < 0) or not np.isin(votes, [0, 1, 2]).all():
            raise ValueError("Invalid support or agreement")
        trusted = valid & (support >= .05) & (votes >= 1)
        protected = ~valid
    else:
        mark = _plane(folder / "mark.tif", x.shape)
        if np.any(mark > 4) or not np.array_equal(mark != 0, valid):
            raise ValueError("VOLUTA mark values disagree with mesh validity")
        trusted = valid & (mark == 1)
        protected = ~trusted
    if hashes != _hashes(folder):
        raise ValueError("Mesh changed while being read")
    for array in (xyz, valid, trusted, protected):
        array.setflags(write=False)
    return Grid(xyz=xyz, valid=valid, trusted=trusted, protected=protected,
                scan=scan, turn=turn, hashes=hashes)


def load_grid(folder):
    """Load one v1.3 start or VOLUTA mesh. All coordinates remain in native voxels."""
    try:
        return _load(Path(folder))
    except (OSError, KeyError, TypeError, IndexError, OverflowError,
            SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Cannot read native mesh: {exc}") from exc


MANIFEST = json.loads(Path(__file__).with_name("inputs.json").read_text(encoding="utf8"))


def verified(path):
    mesh = load_grid(path)
    if mesh.hashes != MANIFEST['files'].get(path.name):
        raise ValueError(f'Unexpected mesh version or sidecar in {path.name}')
    return mesh
