"""Download the 13 pinned turn grids, masks and centre line for turn_check.py."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request

from turn_check import ROOT, TURN, verify

COMMIT = "4474a2ef239bfb6dd4ae689ea37e5498a93306d0"
URL = "https://raw.githubusercontent.com/AndreasHad04/pherc139-unrolled/" + COMMIT + "/"


def fetch(folder,offline=False):
    pins = json.loads((ROOT/"turn_pins.json").read_text())
    expected = {"centre.csv"}
    for t in TURN:
        tag = f"PHerc0139_t{t:03d}"
        expected.add("doubtful/"+tag+".png")
        expected.update("turns/"+tag+"/"+k+".tif" for k in "xyz")
    if pins["commit"]!=COMMIT or set(pins["files"])!=expected:
        raise ValueError("unexpected reference manifest")
    for name,digest in pins["files"].items():
        path = folder/name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
                raise ValueError(f"corrupt cached file {path}")
            continue
        if offline:
            raise FileNotFoundError(path)
        for retry in range(5):
            try:
                with urllib.request.urlopen(URL+name,timeout=60) as stream:
                    data = stream.read(5500000)
                if hashlib.sha256(data).hexdigest()!=digest:
                    raise ValueError(f"download digest mismatch {name}")
                break
            except (OSError,ValueError):
                if retry==4:
                    raise
                time.sleep(2**retry)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
        print(name,flush=True)
    verify(folder)
    print("Verified",len(expected),"pinned files.")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--offline",action="store_true")
    fetch(**vars(p.parse_args()))
