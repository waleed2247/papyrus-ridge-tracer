"""Synthetic local Zarr v2 fixtures. Run with the interpreter that supplies GDAL."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

try:
    from from_zarr import convert
except ModuleNotFoundError as exc:
    if exc.name != "osgeo":
        raise
    raise unittest.SkipTest("optional GDAL Python bindings missing") from exc


def write(path, value):
    path.write_text(json.dumps(value))


def array(path, data, attrs=None):
    path.mkdir(parents=True)
    write(path/".zarray", dict(zarr_format=2, chunks=data.shape, shape=data.shape,
                              dtype=data.dtype.str, compressor=None,
                              fill_value=0, order="C", filters=None))
    write(path/".zattrs", attrs or {})
    (path/(".".join("0" for _ in data.shape))).write_bytes(data.tobytes())


def group(path, attrs):
    path.mkdir(parents=True)
    write(path/".zgroup", {"zarr_format": 2})
    write(path/".zattrs", attrs)


def load(path):
    with np.load(path/"mask.npz", allow_pickle=False) as src:
        n = int(np.prod(src["shape"]))
        return np.unpackbits(src["packed"], count=n).reshape(src["shape"]).view(bool)


class Tests(unittest.TestCase):
    def setUp(self):
        w = tempfile.TemporaryDirectory()
        self.addCleanup(w.cleanup)
        self.root = Path(w.name)/"demo.zarr"
        self.out = Path(w.name)/"crop"
        self.data = np.arange(12*13*14, dtype=np.uint16).reshape(12, 13, 14)

    def invalid(self, *args, **kw):
        with self.assertRaises(ValueError):
            convert(self.root, self.out, *args, **kw)
        self.assertFalse(self.out.exists())

    def test_frame_and_edge_crop(self):
        group(self.root, dict(origin_zyx=[111, 222, 333], voxel_size_um=7.91))
        array(self.root/"fiber", self.data.transpose(2, 1, 0), {"_ARRAY_DIMENSIONS": ["x", "y", "z"]})
        info = convert(self.root, self.out, "fiber", [3, 4, 5], side=9, threshold=1000)
        self.assertEqual(info["origin_zyx"], [114, 226, 338])
        self.assertEqual(info["voxel_size_um"], 7.91)
        np.testing.assert_array_equal(load(self.out), self.data[3:, 4:, 5:] >= 1000)
        with self.assertRaises(FileExistsError):
            convert(self.root, self.out, "fiber", side=9, nonzero=True)

    def test_nested_ome_with_channel(self):
        group(self.root, {})
        group(self.root/"labels", {})
        axes = [dict(name="t", type="time"), dict(name="c", type="channel")]
        axes += [dict(name=k, type="space", unit="nanometer") for k in "zyx"]
        transforms = [dict(type="scale", scale=[1, 1, 8000, 8000, 8000]),
                      dict(type="translation", translation=[0, 0, 10, 20, 30])]
        ms = dict(version="0.4", axes=axes, datasets=[
            dict(path="0", coordinateTransformations=transforms)])
        group(self.root/"labels/seg", {"multiscales": [ms]})
        name = "labels/seg/0"
        array(self.root/name, np.stack([self.data*0, self.data], axis=0)[None, ...])
        self.invalid(name, side=9, ct=True)
        self.invalid(name, side=9, channel=2, ct=True)
        self.invalid(name, side=9, channel=1, time=1, ct=True)
        self.invalid(name, side=9, channel=1, axes="tcxyz", ct=True)
        info = convert(self.root, self.out, name, [2, 3, 4], 9, channel=1, ct=True)
        self.assertEqual(info["voxel_size_um"], 8)
        self.assertEqual(info["ome"]["first_zyx"], [16010, 24020, 32030])
        self.assertIsNone(info["origin_zyx"])
        np.testing.assert_array_equal(np.load(self.out/"ct.npy"), self.data[2:11, 3:12, 4:13])

    def test_threshold_and_missing_axes(self):
        a = np.array([0, .4, .5, .6, .1, .2, .9, 1.], dtype=np.float32).reshape(2, 2, 2)
        array(self.root, a)
        self.invalid(side=2, threshold=.5)
        self.invalid(side=2, axes="zyx", nonzero=True)
        self.invalid(side=2, axes="zyx", threshold=float("nan"))
        info = convert(self.root, self.out, side=2, axes="zyx", threshold=.5)
        self.assertEqual(info["foreground"], 4)
        np.testing.assert_array_equal(load(self.out), a >= .5)

    def test_bad_frames_and_bounds(self):
        group(self.root, dict(voxel_size_um=2))
        array(self.root/"a", self.data, dict(_ARRAY_DIMENSIONS=["z", "y", "x"]))
        self.invalid("a", side=0, nonzero=True)
        self.invalid("a", side=513, nonzero=True)
        self.invalid("a", [1, 0, 0], side=12, nonzero=True)
        self.invalid("a", [-1, 0, 0], side=1, nonzero=True)
        self.invalid("a", side=9, nonzero=True, channel=0)
        self.invalid("a", side=9, axes="xyz", nonzero=True)
        self.invalid("../a", side=9, nonzero=True)
        write(self.root/"a/.zattrs", dict(voxel_size_um=3))
        self.invalid("a", side=9, axes="zyx", nonzero=True)

    def test_anisotropic_and_invalid_ome(self):
        group(self.root, {"multiscales": [dict(axes=list("zyx"), datasets=[
            dict(path="1", coordinateTransformations=[
                dict(type="scale", scale=[1, 2, 3])])])]})
        array(self.root/"1", self.data)
        self.invalid("1", side=9, nonzero=True)
        write(self.root/".zattrs", {"multiscales": [dict(axes=list("zyx"), datasets=[
            dict(path="0", coordinateTransformations=[])])]})
        self.invalid("1", side=9, nonzero=True)

    def test_nonfinite_data(self):
        v = self.data.astype(np.float32)
        v[8, 3, 0] = np.nan
        array(self.root, v)
        self.invalid(side=9, axes="zyx", ct=True)
        self.invalid(side=9, axes="zyx", threshold=500)

    def test_bad_dtype_and_stale_consolidated(self):
        array(self.root, self.data.astype(np.complex64))
        self.invalid(side=9, axes="zyx", ct=True)
        write(self.root/".zmetadata", {"metadata": {".zarray": {}}})
        self.invalid(side=9, axes="zyx", ct=True)

    def test_missing_chunk_policy(self):
        array(self.root, np.ones((3, 4, 5), dtype=bool))
        (self.root/"0.0.0").unlink()
        spec = json.loads((self.root/".zarray").read_text())
        write(self.root/".zarray", dict(spec, fill_value=None))
        self.invalid(side=3, axes="zyx", nonzero=True)
        write(self.root/".zarray", dict(spec, fill_value=0))
        info = convert(self.root, self.out, side=3, axes="zyx", nonzero=True)
        self.assertEqual(info["foreground"], 0)

    def test_channel_permutation(self):
        data = np.array([self.data, self.data*0]).transpose(2, 0, 3, 1)
        array(self.root, data)
        info = convert(self.root, self.out, side=9, channel=0, axes="ycxz", nonzero=True)
        self.assertEqual(info["selection"], {"c": 0})
        np.testing.assert_array_equal(load(self.out), self.data[:9, :9, :9] != 0)


if __name__ == "__main__":
    unittest.main()
