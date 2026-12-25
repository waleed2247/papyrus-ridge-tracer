"""Make a small CT-ranked queue, with matching subvoxel coordinates for review."""
import argparse
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from center_inputs import prepare, INDEX, load_ct
from export_centers import sidecar, transfer
from profile_rank import features, rank, save_queue

MODEL = Path(__file__).with_name("profiles.json")


def select(name, gt, ct, work, count=10, nml_dir=None):
    path = work / "full.nml"
    cube, seeds, options = prepare(name, gt, ct, nml_dir, copy_to=path)
    data = features(path, cube, load_ct(ct, name))
    if set(data["seed"]) != set(options):
        raise ValueError("inconsistent seed eligibility")
    choices = rank(data, json.loads(MODEL.read_text())["ct"], count)
    return cube, seeds, options, choices


def queue(name, gt, ct, out, count=10, nml_dir=None, vc3d=False):
    if out.exists() or count < 1:
        raise ValueError("use a new output directory and a positive count")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        cube, seeds, options, choices = select(name, gt, ct, work, count, nml_dir)
        ids = [r["seed"] for r in choices]
        doc = sidecar(name, seeds, options, ids)
        by_id = {p["seed"]: p for p in doc["paths"]}
        doc["paths"] = [by_id[i] for i in ids]
        stage = work / "queue"
        stage.mkdir()
        save_queue(work / "full.nml", choices, stage / "queue.nml")
        trees = ET.parse(stage / "queue.nml").findall("thing")
        if [int(t.attrib["id"]) for t in trees] != ids:
            raise ValueError("unexpected queue order")
        for filename, value in (("centers.json", doc), ("choices.json", choices)):
            (stage / filename).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
        if vc3d:
            transfer(doc, stage / "vc3d")
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return ids


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gt", type=Path)
    p.add_argument("ct", type=Path)
    p.add_argument("name", choices=sorted(INDEX))
    p.add_argument("out", type=Path)
    p.add_argument("--nml-dir", type=Path)
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--vc3d", action="store_true")
    print("UNREVIEWED seeds", queue(**vars(p.parse_args())))
