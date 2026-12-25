"""Download and verify the PHerc0139 prediction field and r2 registration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.request import urlopen

from numcodecs import Blosc
import numpy as np

BASE = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
PINS = json.loads(Path(__file__).with_name("fiber_pins.json").read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch(path, key, expected, offline):
    if path.exists() or offline:
        data = path.read_bytes()
        if sha(data) != expected:
            raise ValueError(f"Unexpected contents in {path}")
        return data
    for trial in range(4):
        try:
            with urlopen(BASE + key, timeout=45) as response:
                if response.status != 200:
                    raise ValueError("Expected HTTP 200")
                data = response.read(1024**2)
            break
        except OSError:
            if trial == 3:
                raise
            time.sleep(2**trial)
    if sha(data) != expected:
        raise ValueError(f"Unexpected contents at {key}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--offline", action="store_true")
    cli.add_argument("--jobs", type=int, default=4)
    args = cli.parse_args()
    if not os.environ.get("FIBER_CACHE"):
        cli.error("Set FIBER_CACHE to your local cache directory")
    cache = Path(os.environ["FIBER_CACHE"])
    (cache/"presence").mkdir(parents=True, exist_ok=True)
    files = PINS["files"]
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda name: fetch(cache/name, files[name]["key"],
                                        files[name]["sha256"], args.offline), files))

    import reg
    reg.audit()
    meta = reg.verified("meta3")
    levels = reg.verified("attr")["multiscales"][0]["datasets"]
    manifest = reg.verified("las")
    info = reg.verified("inf")
    channel, = [r for r in info["artifacts"] if r.get("name") == "presence"]
    level, = [r for r in channel["levels"] if r["level"] == 3]
    if (level["metadata_sha256"] != files["meta3"]["sha256"]
            or info["inference"]["effective_base_factor"] != 8
            or manifest["groups"]["presence"]["zarr"] != channel["path"]+"/3"
            or levels[0]["path"] != "3"
            or levels[0]["coordinateTransformations"] != [{"type":"scale", "scale":[8]*3}]
            or meta["chunks"] != [64]*3 or meta["shape"] != [9620, 3314, 3314]
            or meta["dtype"] != "|u1" or meta["order"] != "C"
            or meta["compressor"]["id"] != "blosc" or meta["filters"] is not None):
        raise ValueError("Unexpected fiber field metadata")
    prefix = files["meta3"]["key"].removesuffix(".zarray")
    a = np.empty((256, 320, 256), dtype="u1")

    def chunk(ijk):
        name = "_".join(map(str, ijk))
        raw = fetch(cache/"presence"/name, prefix+name.replace("_", "/"),
                    PINS["chunks"][name], args.offline)
        decoded = np.frombuffer(Blosc().decode(raw), "u1").reshape(64, 64, 64)
        origin = np.array(ijk)*64 - reg.ORIGIN[::-1]
        a[tuple(slice(t, t+64) for t in origin)] = decoded

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(chunk, itertools.product(range(26, 30), range(31, 36), range(29, 33))))
    if sha(a.tobytes()) != PINS["presence_zyx"]:
        raise ValueError("Unexpected assembled array")
    out = cache/"presence.npy"
    if not out.exists():
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
            np.save(f, a, allow_pickle=False)
        Path(f.name).replace(out)
    np.testing.assert_array_equal(a, reg.load_presence())
    print("Verified 80 source chunks and raw ZYX field", a.shape, a.dtype)


if __name__ == "__main__":
    main()
