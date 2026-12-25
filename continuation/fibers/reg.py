"""Map XYZ in the PHerc0139 benchmark scan to XYZ in the local fiber field."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

CACHE = Path(os.environ["FIBER_CACHE"]).resolve()
PINS = json.loads(Path(__file__).with_name("fiber_pins.json").read_text())
ORIGIN = np.array([29, 31, 26]) * 64  # field voxels in XYZ order


def verified(name):
    data = (CACHE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS["files"][name]["sha256"]:
        raise ValueError(f"Unexpected bytes in {name}")
    return json.loads(data)


def load_presence():
    field = np.load(CACHE / "presence.npy", allow_pickle=False)
    if (field.dtype != np.uint8 or field.shape != (256, 320, 256) or
            hashlib.sha256(field.tobytes()).hexdigest() != PINS["presence_zyx"]):
        raise ValueError("Unexpected fiber-presence grid")
    return field


TRANSFORM = verified("transform")
M = np.array(TRANSFORM["transformation_matrix"])


def deform(x, h):
    # The controls and input query share the normalization of this direction.
    xnorm = (x - h["centre"]) / h["scale"]
    controls = (np.array(h["control_points"]) - h["centre"]) / h["scale"]
    return np.c_[np.ones(len(x)), xnorm] @ h["affine"] - cdist(xnorm, controls) @ h["weights"]


def apply(x, inverse=False):
    """Forward maps the 2.399 µm scan onto the 9.362 µm scan, at full size."""
    x = np.asarray(x, dtype=float)
    if not x.ndim or x.shape[-1] != 3 or not np.isfinite(x).all():
        raise ValueError("Expected finite XYZ triples")
    flat = x.reshape(-1, 3)
    t = M[:, :3]
    z = TRANSFORM["deformation"]
    if inverse:
        result = (flat - M[:, 3]) @ np.linalg.inv(t).T
        z = z["inverse"]
    else:
        result = flat @ t.T + M[:, 3]
    for i in range(0, len(flat), 20000):
        result[i:i+20000] += deform(flat[i:i+20000], z)
    return result.reshape(x.shape)


def scan_to_field(xyz, offset=0):
    """Return crop-local XYZ. Reverse the last axis to index the ZYX array."""
    return (apply(xyz, True) - offset) / 8 - ORIGIN


def field_to_scan(xyz, offset=0):
    return apply((np.asarray(xyz) + ORIGIN) * 8 + offset)


def audit():
    if verified("final")["decision"]["publish"] != "bend":
        raise ValueError("Expected the published deformation")
    fit = verified("fit")
    centers = [p for p in verified("hold")["patches"]
               if (p.get("answer") or {}).get("answer") == "lines-up"]
    fixed = np.array([p["centre_zyx"][::-1] for p in centers])
    fine = np.array([p["fine_zyx"][::-1] for p in centers])
    error = np.linalg.norm(apply(fixed, True)-fine, axis=1)
    reference = fit["scores"]["bend"]
    if len(centers) != reference["lines_up"] or len(centers) != 40:
        raise ValueError("Unexpected accepted holdout count")
    np.testing.assert_allclose(np.percentile(error, [50, 90, 100]),
                               [reference[k+"_fine_voxels"] for k in ("median", "p90", "worst")],
                               rtol=0, atol=1e-8)
    np.testing.assert_allclose(error, [reference["per_unit"][p["id"]] for p in centers],
                               rtol=0, atol=0.000051)
    test = np.array([[2500, 2350, 4265], [2328, 2252, 4243], [2625, 2557, 4424]])
    for offset in (0, 3.5):
        local = scan_to_field(test, offset)
        if not ((local >= 0) & (local < [256, 320, 256])).all():
            raise ValueError("Registration is outside the expected crop")
        np.testing.assert_allclose(field_to_scan(local, offset), test, atol=0.001, rtol=0)
    print("40 accepted control errors verified, median and p90 in µm",
          np.round(np.percentile(error, [50, 90])*fit["fine_um"], 3))


if __name__ == "__main__":
    audit()
    print("Presence field ZYX", load_presence().shape)
