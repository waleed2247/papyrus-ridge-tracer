"""Fetch only verified fiber-field chunks for the specified PHerc0139 proposals."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from xml.etree import ElementTree

import numpy as np

from coverage_field import Field, HERE, PINS

BASE = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
LOCAL = threading.local()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def request(key, expected, fill):
    import requests
    if not hasattr(LOCAL, "session"):
        LOCAL.session = requests.Session()
    for attempt in range(6):
        try:
            with LOCAL.session.get(BASE + key, timeout=(15, 60)) as response:
                if response.status_code == 404 and fill and expected == digest(b""):
                    root = ElementTree.fromstring(response.content)
                    if root.findtext("Code") == "NoSuchKey" and root.findtext("Key") == key:
                        return b""
                if response.status_code == 200:
                    return response.content
                if response.status_code not in {429, 500, 502, 503, 504}:
                    raise ValueError(f"HTTP {response.status_code} for {key}")
                retry = response.headers.get("Retry-After", "")
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            retry = ""
        if attempt < 5:
            time.sleep(max(2**attempt, int(retry) if retry.isdecimal() else 0))
    raise OSError(f"Unable to retrieve {key}")


def fetch(target, key, expected, offline, fill=False):
    cached = target.exists() or offline
    data = target.read_bytes() if cached else request(key, expected, fill)
    if digest(data) != expected:
        raise ValueError(f"SHA-256 mismatch for {target.name}")
    if not cached:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
            f.write(data)
        Path(f.name).replace(target)


def plan(field, case, pred):
    """Plan from approved/target masks, valid Q and the verified transform only."""
    with np.load(case / "arrays.npz", allow_pickle=False) as z:
        k, s = z["K"], z["S"]
    with np.load(pred / (case.name + ".npz"), allow_pickle=False) as z:
        q, v = z["Q"], z["VQ"]
    if (v.shape != s.shape or k.shape != s.shape or q.shape != (*k.shape, 3)
            or any(m.dtype != bool for m in (k, s, v)) or not v[k].all()
            or np.any(k & s) or np.any(v & ~(k | s))):
        raise ValueError("Invalid geometry masks")
    edge = np.where(s)[1].min()
    mask = s.copy()
    mask[:, edge-8:edge] = k[:, edge-8:edge]
    f = field.to_field(q[mask & v])[:, ::-1]
    # Ten field samples in each direction plus interpolation and origin margins.
    lo = np.floor((f-11.5)/64).astype(int)
    hi = np.floor((f+11)/64).astype(int)
    keys = set()
    for corner in itertools.product((0, 1), repeat=3):
        sub = np.where(corner, hi, lo)
        keys.update(np.unique(1_000_000*sub[:, 0]+1_000*sub[:, 1]+sub[:, 2]))
    return {f"{i//1_000_000}_{i//1_000%1_000}_{i%1_000}" for i in keys}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("names", nargs="*", help="Benchmark case names. Default is all 28 extensions.")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--verify-plan", nargs=2, metavar=("CASES", "PRED"), type=Path,
                   help="Recompute the exact set of chunks from unchanged benchmark masks and Q.")
    a = p.parse_args()
    if a.jobs < 1:
        p.error("A positive worker count is required")
    groups = json.loads((HERE / "chunks_by_case.json").read_text())
    pins = json.loads(PINS.read_text())
    if (set(pins) != set().union(*map(set, groups.values()))
            or not all(re.fullmatch(r"[0-9]+_[0-9]+_[0-9]+", key) for key in pins)):
        raise ValueError("Inconsistent pin tables")
    names = {s.removesuffix(".npz") for s in a.names} or set(groups)
    if not names <= groups.keys():
        p.error(f"Unknown case(s) {sorted(names-set(groups))}")
    keys = sorted({key for name in names for key in groups[name]})
    files = json.loads((HERE.parent / "fiber_pins.json").read_text())["files"]
    prefix = files["meta3"]["key"].removesuffix(".zarray")
    (a.cache / "presence").mkdir(exist_ok=True, parents=True)

    def source(name):
        fetch(a.cache/name, files[name]["key"], files[name]["sha256"], a.offline)

    def chunk(key):
        fetch(a.cache/"presence"/key, prefix+key.replace("_", "/"), pins[key], a.offline, True)

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(source, files))
        field = Field(a.cache)
        field.reg.audit()
        meta = field.reg.verified("meta3")
        if (meta["chunks"] != [64]*3 or meta["shape"] != [9620, 3314, 3314]
                or meta["dtype"] != "|u1" or meta["order"] != "C" or meta["fill_value"] != 0
                or meta["compressor"]["id"] != "blosc" or meta["filters"] is not None):
            raise ValueError("Unexpected fiber grid")
        if a.verify_plan:
            cases, pred = a.verify_plan
            for name in sorted(names):
                if plan(field, cases/name, pred) != set(groups[name]):
                    raise ValueError(f"Different scan coverage for {name}")
        list(pool.map(chunk, keys))
    print(f"Verified registration and {len(keys)} presence chunks for {len(names)} extensions")


if __name__ == "__main__":
    main()
