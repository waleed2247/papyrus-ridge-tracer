"""Read one explicit local Zarr v2 region as a packed Ridge mask or ZYX CT crop."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile

import numpy as np
from osgeo import gdal


def metadata(root, key):
    """Use the named level only. Never infer dimensions from shape or scale ratios."""
    if not root.is_dir() or (root.parent / ".zgroup").exists():
        raise ValueError("pass the local top-level Zarr store, with --array for a nested path")
    if key and any(part in ("", ".", "..") for part in key.split("/")):
        raise ValueError("expected a relative array path within the store")
    source = root / key
    if not source.resolve().is_relative_to(root.resolve()) or not (source / ".zarray").is_file():
        raise ValueError("select an existing Zarr v2 array via --array")
    meta = root / ".zmetadata"
    consolidated = json.loads(meta.read_text())["metadata"] if meta.exists() else {}

    def read(path):
        local = json.loads(path.read_text()) if path.exists() else {}
        name = path.relative_to(root).as_posix()
        if consolidated and local != consolidated.get(name, {}):
            raise ValueError(f"local and consolidated metadata disagree at {name}")
        return local

    spec = read(source / ".zarray")
    shape, chunks = spec["shape"], spec["chunks"]
    if (spec["zarr_format"] != 2 or not 3 <= len(shape) <= 5 or len(chunks) != len(shape)
            or any(type(i) is not int or i <= 0 for i in shape + chunks)):
        raise ValueError("expected three to five positive dimensions in a v2 array")
    if spec.get("fill_value") is None:
        raise ValueError("a defined fill value is required for missing chunks")
    dtype = np.dtype(spec["dtype"])
    if dtype.kind not in "biuf" or dtype.itemsize > 8 or math.prod(chunks)*dtype.itemsize > 256*2**20:
        raise ValueError("need real numeric values and chunks no larger than 256 MiB")
    attrs = read(source / ".zattrs")
    group = source
    while group != root:
        group = group.parent
        group_attrs = read(group / ".zattrs")
        if "multiscales" in group_attrs:
            rel = source.relative_to(group).as_posix()
            matches = [(m, d) for m in group_attrs["multiscales"]
                       for d in m["datasets"] if d["path"] == rel]
            if len(matches) != 1:
                raise ValueError("selected array must have exactly one multiscale description")
            return spec, attrs, matches[0]
        if group == source.parent:
            for name in ("_ARRAY_DIMENSIONS", "origin_zyx", "voxel_size_um"):
                if name in group_attrs:
                    if name in attrs and attrs[name] != group_attrs[name]:
                        raise ValueError(f"group and array metadata conflict for {name}")
                    attrs[name] = group_attrs[name]
    return spec, attrs, None


def frame(spec, attrs, ome, axes, start):
    """Track physical coordinates separately from absolute scan voxel indices."""
    n = len(spec["shape"])
    labels = [axes.lower()] if axes else []
    units = [None]*n
    if "_ARRAY_DIMENSIONS" in attrs:
        labels.append("".join(attrs["_ARRAY_DIMENSIONS"]).lower())
    transforms = []
    if ome:
        multiscale, level = ome
        declarations = multiscale.get("axes")
        if declarations is not None:
            declared = [dict(name=d) if isinstance(d, str) else d for d in declarations]
            if len(declared) != n:
                raise ValueError("wrong number of OME axes")
            labels.append("".join(d["name"] for d in declared).lower())
            units = [d.get("unit") for d in declared]
        transforms = (level.get("coordinateTransformations", [])
                      + multiscale.get("coordinateTransformations", []))
    if (len(set(labels)) != 1 or len(labels[0]) != n or len(set(labels[0])) != n
            or not set("zyx") <= set(labels[0]) <= set("tczyx")):
        raise ValueError("need unambiguous XYZ axes with optional T/C. Verify --axes or metadata")
    axes = labels[0]
    result = dict(axes=axes, array_shape=spec["shape"], start_zyx=list(start),
                  origin_zyx=None, voxel_size_um=None)
    if "origin_zyx" in attrs:
        origin = attrs["origin_zyx"]
        if len(origin) != 3 or any(type(x) is not int for x in origin):
            raise ValueError("invalid voxel origin")
        result["origin_zyx"] = [a + b for a, b in zip(origin, start)]
    pitch = attrs.get("voxel_size_um")
    if pitch is not None:
        if type(pitch) not in (int, float) or not math.isfinite(pitch) or pitch <= 0:
            raise ValueError("invalid voxel size")
        result["voxel_size_um"] = pitch
    if transforms:
        scale = np.ones(n)
        shift = np.zeros(n)
        for tr in transforms:
            kind = tr["type"]
            if kind == "identity":
                continue
            if kind not in ("scale", "translation") or kind not in tr:
                raise ValueError("unsupported coordinate transform")
            values = np.asarray(tr[kind], dtype=float)
            if values.shape != (n,) or not np.isfinite(values).all():
                raise ValueError("invalid coordinate transform")
            if kind == "scale":
                if np.any(values <= 0):
                    raise ValueError("scale must be positive")
                scale *= values
                shift *= values
            else:
                shift += values
        pos = [axes.index(k) for k in "zyx"]
        steps = scale[pos]
        names = [units[i] for i in pos]
        if len(set(names)) != 1 or not np.allclose(steps, steps[0], rtol=1e-6, atol=0):
            raise ValueError("Ridge requires isotropic spatial scales in a common unit")
        factor = {"micrometer": 1, "um": 1, "µm": 1, "nanometer": .001, "nm": .001,
                  "millimeter": 1000, "mm": 1000, "meter": 1e6}.get(names[0])
        if factor is not None:
            inferred = float(steps[0] * factor)
            if pitch is not None and not math.isclose(inferred, pitch, rel_tol=1e-6):
                raise ValueError("inconsistent voxel size")
            result["voxel_size_um"] = inferred
        result["ome"] = dict(spatial_unit=names[0], step_zyx=steps.tolist(),
                             first_zyx=(shift[pos] + np.asarray(start)*steps).tolist())
    return result


def read_planes(source, info, side, channel, time):
    axes = info["axes"]
    gdal.UseExceptions()
    ds = gdal.OpenEx(str(source.resolve()), gdal.OF_MULTIDIM_RASTER, allowed_drivers=["Zarr"])
    group = ds.GetRootGroup()
    arrays = group.GetMDArrayNames()
    if len(arrays) != 1:
        raise ValueError("expected a single array at the selected path")
    arr = group.OpenMDArray(arrays[0])
    sizes = list(arr.GetShape())
    if sizes != info["array_shape"] or arr.GetScale() not in (None, 1) or arr.GetOffset() not in (None, 0):
        raise ValueError("unexpected array shape or raw value scaling")
    index = dict(zip("zyx", info["start_zyx"]))
    for axis, value in (("c", channel), ("t", time)):
        if axis not in axes:
            if value is not None:
                raise ValueError(f"absent axis {axis}")
            continue
        if value is None and sizes[axes.index(axis)] != 1:
            raise ValueError(f"explicit selection required for {axis}")
        index[axis] = 0 if value is None else value
    info["selection"] = {a: index[a] for a in "tc" if a in index}
    start = [index[a] for a in axes]
    count = [side if a in "zyx" else 1 for a in axes]
    if any(i < 0 or i + c > size for i, c, size in zip(start, count, sizes)):
        raise ValueError("crop or channel/time index outside the selected array")
    order = [axes.index(k) for k in "zyxtc" if k in axes]
    for z in range(0, side, 8):
        count[axes.index("z")] = min(side - z, 8)
        start[axes.index("z")] = index["z"] + z
        data = arr.ReadAsArray(start, count)
        if data is None or list(data.shape) != count or not np.isfinite(data).all():
            raise ValueError("missing, nonfinite or incomplete data")
        yield z, data.transpose(order).reshape(-1, side, side)


def convert(store, out, array="", start=(0, 0, 0), side=256, axes=None,
            channel=None, time=None, threshold=None, nonzero=False, ct=False):
    if out.exists():
        raise FileExistsError(out)
    if not 1 <= side <= 512 or len(start) != 3:
        raise ValueError("need three start indices and side from 1 to 512")
    if sum([nonzero, threshold is not None, ct]) != 1 or (
            threshold is not None and not math.isfinite(threshold)):
        raise ValueError("select --nonzero, a finite --threshold, or --ct")
    spec, attrs, ome = metadata(store, array)
    info = frame(spec, attrs, ome, axes, start)
    shape = (side,)*3
    info.update(array=array, source_dtype=spec["dtype"], shape_zyx=shape,
                mode="ct" if ct else "nonzero" if nonzero else "at_least", threshold=threshold)
    name = "ct.npy" if ct else "mask.npz"
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        if not ct:
            mask = np.empty(shape, bool)
        for z, block in read_planes(store / array, info, side, channel, time):
            if ct:
                if z == 0:
                    volume = np.lib.format.open_memmap(stage/name, "w+", dtype=block.dtype, shape=shape)
                volume[z:z+len(block)] = block
            elif nonzero:
                if block.min() < 0 or (block.dtype.kind == "f" and not np.isin(block, [0, 1]).all()):
                    raise ValueError("use --threshold for continuous or negative samples")
                mask[z:z+len(block)] = block != 0
            else:
                mask[z:z+len(block)] = block >= threshold
        if ct:
            del volume
        else:
            info["foreground"] = int(mask.sum())
            np.savez_compressed(stage/name, shape=shape, packed=np.packbits(mask))
        with (stage/name).open("rb") as f:
            info["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
        (stage/"frame.json").write_text(json.dumps(info, indent=2, allow_nan=False)+"\n")
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("store", type=Path, help="top-level local Zarr v2 directory")
    p.add_argument("out", type=Path, help="new output directory")
    p.add_argument("--array", default="", help="relative path such as labels/segmentation/0")
    p.add_argument("--start", type=int, nargs=3, default=(0, 0, 0), metavar=("Z", "Y", "X"))
    p.add_argument("--side", type=int, required=True)
    p.add_argument("--axes", help="storage order when missing, e.g. zyx")
    p.add_argument("--channel", type=int)
    p.add_argument("--time", type=int)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--nonzero", action="store_true", help="nonnegative integer labels or binary values")
    mode.add_argument("--threshold", type=float, help="foreground if stored value >= threshold")
    mode.add_argument("--ct", action="store_true", help="write intensity to ct.npy instead of a mask")
    print(json.dumps(convert(**vars(p.parse_args())), indent=2))
