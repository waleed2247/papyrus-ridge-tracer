"""Prepare exactly the winding inputs selected by OneSheet on a PHerc0332 band."""

import argparse
import hashlib
import itertools
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

import numpy as np

TRACKS = (
    "https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/"
    "tracks/PHerc0332_20251211183505_surface_m7_L2_th0.2.dbm.vctracks/"
)
AXIS = (
    "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
    "PHerc0332/representations/umbilicus/20251211183505-umbilicus-20260828110920.json"
)
FILES = {
    "PHerc0332/coordinates.i32": (
        740947764,
        "1a68b519eca6bf9ef13f804f1463d195474c5fcf4cc8ba23efcf4728a0a415da",
    ),
    "PHerc0332/family_codes.i8": (
        900676,
        "8ffc4dda3c3c97fe19d4ff4045296536ec367b915e9ae7c2b8c0dcd7c499f19f",
    ),
    "PHerc0332/offsets.i64": (
        7205416,
        "9aa8822d36d894e465fc5a2de01fefed6d749c3ae4f08f9bd0baf632fe68979a",
    ),
    "PHerc0332/z_bounds.i32": (
        7205408,
        "d536c1ce59474a85f4b0d22e0c2c0ce17c9c9592cb7ae89eee66c1957a59b0a8",
    ),
    "PHerc0332/metadata.json": (
        215,
        "0e52d195b583539caf1fe78e846103057ac2916ab207c706ebf1e12e86734c8b",
    ),
    "PHerc0332_axis": (12151, "ab0f872ff6f93c25f28d376d417643d1f1d78248c885b9e3b81fe1ca316692df"),
}
# mrwatts88/lattice-unroll commit 43945167dbd502e277c56dca75ba97e78144ce6a
CODE = {
    "lattice.py": "97c162ecb1313f3fa8e3c488a2b2829314884748d125b8cd8705efedf7478ff5",
    "solver.py": "b63922fbb2b9063a58c9e190f9275b00a22a1c960777a424e5921cdd95b1906d",
}


def check(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected bytes in {path}")


def source(root, offline=False):
    module = find_spec("lattice_unroll")
    if not module:
        raise ValueError("Install the pinned lattice-unroll version first")
    for name, pin in CODE.items():
        check(Path(module.origin).parent / name, pin)
    for name, (size, expected) in FILES.items():
        dst = root / name
        if not dst.is_file() and not offline:
            url = AXIS if name == "PHerc0332_axis" else TRACKS + dst.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=dst.parent) as tmp:
                # Short, ordered byte ranges limit memory. Check the full hash before use.
                step = 2**24

                def fetch(start, step=step, size=size, url=url, tmp=tmp):
                    end = min(start + step, size) - 1
                    headers = {"Range": f"bytes={start}-{end}"} if size > step else {}
                    part = Path(tmp) / str(start)
                    for trial in range(4):
                        try:
                            with urlopen(Request(url, headers=headers), timeout=100) as r:
                                if headers and (
                                    r.status != 206
                                    or r.headers.get("Content-Range") != f"bytes {start}-{end}/{size}"
                                ):
                                    raise OSError("Unexpected byte range")
                                data = r.read(end - start + 2)
                            if len(data) != end - start + 1:
                                raise OSError("Truncated source")
                            part.write_bytes(data)
                            return part
                        except OSError:
                            if trial == 3:
                                raise
                            sleep(2**trial)

                saved = Path(tmp) / "joined"
                with ThreadPoolExecutor(6) as pool, saved.open("xb") as out:
                    for part in pool.map(fetch, range(0, size, step)):
                        out.write(part.read_bytes())
                        part.unlink()
                check(saved, expected)
                saved.rename(dst)
        check(dst, expected)


def window(root, z0, z1, out):
    """Mirror grow_patches.window selection. Only include tracks wholly inside [z0,z1)."""
    key = root / "PHerc0332"
    bounds = np.fromfile(key / "z_bounds.i32", "<i4").reshape(-1, 2)
    offsets = np.fromfile(key / "offsets.i64", "<i8")
    family = np.fromfile(key / "family_codes.i8", "i1")
    src = np.memmap(key / "coordinates.i32", mode="r", dtype="<i4").reshape(-1, 3)
    if len(bounds) != len(family) or len(offsets) != len(bounds) + 1 or offsets[-1] != len(src):
        raise ValueError("Mismatched track source")
    rows = np.flatnonzero((bounds[:, 0] >= z0) & (bounds[:, 1] < z1))
    if len(rows) == 0:
        raise ValueError("No tracks in requested band")
    target = out / "tracks.dbm.vctracks"
    target.mkdir()
    dest = np.r_[0, np.cumsum(np.diff(offsets)[rows])]
    dest.astype("<i8").tofile(target / "offsets.i64")
    family[rows].tofile(target / "family_codes.i8")
    rows.astype("<u8").tofile(target / "source_ids.u64")
    z = bounds[rows]
    z.tofile(target / "z_bounds.i32")
    groups = np.flatnonzero(np.r_[True, np.diff(rows) != 1, True])
    with (target / "coordinates.i32").open("xb") as f:
        for a, b in itertools.pairwise(groups):
            f.write(src[offsets[rows[a]] : offsets[rows[b - 1] + 1]].tobytes())
    if (target / "coordinates.i32").stat().st_size != 12 * dest[-1]:
        raise ValueError("Compressed track file is incomplete")
    about = {"track_count": len(rows), "point_count": int(dest[-1]), "version": 1, "z": [z0, z1]}
    (target / "metadata.json").write_text(json.dumps(about))
    axis = json.loads((root / "PHerc0332_axis").read_text())
    points = [{k: p[k] / 4 for k in "xyz"} for p in axis["control_points"]]
    (out / "axis.json").write_text(json.dumps({"control_points": points}))
    print(about, flush=True)
    return max(z0, int(z.min())), min(z1, int(z.max()) + 10)


def number(out, low, high):
    """Use the voting and direction settings of link_windings.py in OneSheet v0.20.0."""
    middle = (low + high) // 2
    cmd = [
        sys.executable,
        "-m",
        "lattice_unroll.lattice",
        str(out / "tracks.dbm.vctracks"),
        str(out / "axis.json"),
    ]
    flags = ["--w-cross", "8", "--w-near", "4", "--hold-mod", "0", "--no-surfaces"]
    fits = {}
    for sense in (1, -1):
        name = out / f"trial_{sense}"
        test = cmd + [
            str(max(low, middle - 100)),
            str(min(high, middle + 100)),
            str(name),
            "--sense",
            str(sense),
        ]
        test += flags + ["--split-rounds", "0"]
        log = name.with_suffix(".log")
        print(" ".join(test), flush=True)
        with log.open("x") as f:
            subprocess.run(test, check=True, stdout=f)
        fits[sense] = float(re.findall(r"vote weight kept ([\d.]+)", log.read_text())[-1])
        print("Direction", sense, "fraction", fits[sense], flush=True)
    sense = max(fits, key=fits.get)
    full = cmd + [str(low), str(high), str(out / "windings"), "--sense", str(sense)]
    full += flags + [
        "--split-rounds",
        "2",
        "--tail-rel",
        "0.0005",
        "--row-step",
        "20",
        "--col-step",
        "20",
    ]
    print(" ".join(full), flush=True)
    subprocess.run(full, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("z0", type=int)
    cli.add_argument("z1", type=int)
    cli.add_argument("out", type=Path)
    cli.add_argument("--offline", action="store_true")
    a = cli.parse_args()
    if not 0 <= a.z0 < a.z1 <= 8398:
        cli.error("Invalid L2 band")
    source(a.root, a.offline)
    a.out.mkdir()
    number(a.out, *window(a.root, a.z0, a.z1, a.out))
