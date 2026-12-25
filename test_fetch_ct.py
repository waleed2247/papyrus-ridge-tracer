"""Offline regression tests for CT input integrity. No scan data required."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import fetch_ct as ct


class Download(io.BytesIO):
    status = 200

    def geturl(self):
        return "https://example.org/volume.tif"


class TestCT(unittest.TestCase):
    def setUp(self):
        self.cache = tempfile.TemporaryDirectory()
        self.addCleanup(self.cache.cleanup)
        self.path = Path(self.cache.name)
        self.cube = "fixture"
        self.pixels = np.arange(64, dtype=np.uint8).reshape((4,) * 3)
        self.body = b"header" + self.pixels.tobytes() + b"footer"
        self.entry = {
            "size": len(self.body),
            "sha256": hashlib.sha256(self.body).hexdigest(),
            "offset": 6,
            "shape": [4, 4, 4],
            "pixels_sha256": hashlib.sha256(self.pixels).hexdigest(),
            "source_check": {
                "local_origin_zyx": [1, 2, 1],
                "shape": [2, 2, 2],
                "uint8_sha256": hashlib.sha256(self.pixels[1:3, 2:4, 1:3].tobytes()).hexdigest(),
            },
        }
        self.enterContext(patch.dict(ct.CUBES, {self.cube: self.entry}))
        self.remote = self.enterContext(patch.object(ct.urllib.request, "urlopen"))
        self.remote.return_value = Download(self.body)

    def test_read_only_and_offline_cache(self):
        filename = ct.fetch_ct(self.path, self.cube)
        for src in (filename, self.path):
            volume = ct.load_ct(src, self.cube)
            np.testing.assert_array_equal(volume, self.pixels)
            self.assertFalse(volume.flags.writeable)
        self.assertEqual(ct.fetch_ct(self.path, self.cube), filename)
        self.assertEqual(ct.fetch_ct(self.path, self.cube, verify_only=True), filename)
        self.remote.assert_called_once()

    def test_missing_or_unknown_does_not_fetch(self):
        with self.assertRaises(FileNotFoundError):
            ct.fetch_ct(self.path, self.cube, verify_only=True)
        with self.assertRaises(ValueError):
            ct.fetch_ct(self.path, "../bogus")
        self.remote.assert_not_called()

    def test_invalid_download_never_commits(self):
        for body in (self.body[:-1], self.body + b"!", b"?" + self.body[1:]):
            self.remote.return_value = Download(body)
            with self.assertRaises(ValueError):
                ct.fetch_ct(self.path, self.cube)
            self.assertFalse(list(self.path.iterdir()))

    def test_wrong_layout_or_source_sample(self):
        target = ct.fetch_ct(self.path, self.cube)
        with patch.dict(self.entry, {"offset": 5}):
            with self.assertRaisesRegex(ValueError, "pixel"):
                ct.load_ct(target, self.cube)
        self.entry["source_check"]["local_origin_zyx"][0] -= 1
        with self.assertRaisesRegex(ValueError, "sample"):
            ct.load_ct(target, self.cube)

    def test_never_replaces_invalid_existing_file(self):
        target = self.path / f"{self.cube}_0000.tif"
        target.write_bytes(b"mine")
        with self.assertRaises(ValueError):
            ct.fetch_ct(self.path, self.cube)
        self.assertEqual(target.read_bytes(), b"mine")
        self.remote.assert_not_called()


if __name__ == "__main__":
    unittest.main()
