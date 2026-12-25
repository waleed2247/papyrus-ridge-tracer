"""Fetch and verify only the public 8-bit CT inputs pinned in ct_manifest.json."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request

import numpy as np

MANIFEST = json.loads(Path(__file__).with_name("ct_manifest.json").read_text(encoding="utf-8"))
CUBES = MANIFEST["cubes"]


def _entry(cube):
    if cube not in CUBES:
        raise ValueError(f"unknown CT cube {cube!r}")
    return CUBES[cube]


def load_ct(path, cube):
    """Validate a TIFF or cache directory and map a read-only uint8 volume in ZYX order."""
    entry = _entry(cube)
    path = Path(path)
    if path.is_dir():
        path = path / f"{cube}_0000.tif"
    # Each pinned TIFF has one uncompressed 8-bit strip per page. All pages
    # are contiguous. Verify the complete file before relying on this layout.
    with path.open("rb") as stream:
        if os.fstat(stream.fileno()).st_size != entry["size"]:
            raise ValueError(f"wrong byte count for {cube} in {path}")
        if hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
            raise ValueError(f"TIFF SHA-256 mismatch for {cube} in {path}")
        vol = np.memmap(stream, dtype=np.uint8, mode="r", offset=entry["offset"],
                        shape=tuple(entry["shape"]))
    if hashlib.sha256(vol).hexdigest() != entry["pixels_sha256"]:
        raise ValueError(f"pixel SHA-256 mismatch for {cube}")
    sample = entry["source_check"]
    region = tuple(slice(i, i + n) for i, n in zip(sample["local_origin_zyx"], sample["shape"]))
    if hashlib.sha256(vol[region].tobytes()).hexdigest() != sample["uint8_sha256"]:
        raise ValueError(f"scan sample mismatch for {cube}")
    return vol


def fetch_ct(directory, cube, *, verify_only=False):
    """Return the validated path. Never replace a pre-existing file."""
    entry = _entry(cube)
    path = Path(directory) / f"{cube}_0000.tif"
    if verify_only or path.exists():
        load_ct(path, cube)
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    url = MANIFEST["dataset"] + path.name
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
        temp = Path(scratch) / path.name
        with urllib.request.urlopen(url, timeout=120) as response, temp.open("xb") as out:
            if response.status != 200 or not response.geturl().startswith("https://"):
                raise ValueError(f"unexpected CT response for {cube}")
            remaining = entry["size"]
            while block := response.read(min(1024 * 1024, remaining + 1)):
                remaining -= len(block)
                if remaining < 0:
                    raise ValueError(f"oversized download for {cube}")
                out.write(block)
        load_ct(temp, cube)
        os.link(temp, path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cubes", nargs="*", help="cube IDs without the fibers_ prefix")
    parser.add_argument("--all", action="store_true", help="select all 21 cubes (1.65 GB)")
    parser.add_argument("--out", type=Path, default=Path("ct"), help="CT directory (default ct)")
    parser.add_argument("--verify-only", action="store_true", help="check local files without network access")
    args = parser.parse_args()
    if bool(args.cubes) == args.all:
        parser.error("choose one or more cube IDs or --all")
    cubes = args.cubes or list(CUBES)
    for cube in cubes:
        if cube not in CUBES:
            parser.error(f"unknown CT cube {cube!r}")
    for cube in cubes:
        try:
            path = fetch_ct(args.out, cube, verify_only=args.verify_only)
        except (OSError, ValueError) as exc:
            parser.exit(1, f"{cube} failed. {exc}\n")
        print(f"{CUBES[cube]['sha256']}  {path}", flush=True)


if __name__ == "__main__":
    main()
