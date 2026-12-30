"""Recalculate the site 4 CT profiles from the bundled scalar crops. Python 3.10+."""
import argparse
import csv
from hashlib import sha256
import json
from math import hypot, floor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def nearest(frame, query):
    """Project a fixed XY query to the nearest segment of the Ridge contour."""
    x, y = frame["frame_centre_xy"]
    options = []
    for a, b, c, d in frame["segments_relative_to_centre"]:
        u, v = c - a, d - b
        length = hypot(u, v)
        if not length:
            continue
        dx, dy = query[0] - x - a, query[1] - y - b
        t = max(0, min(1, (dx * u + dy * v) / length**2))
        point = (x + a + t*u, y + b + t*v)
        # The band identified by the reviewer lies toward smaller X and Y.
        sign = 1 if v < 0 else -1
        normal = (sign*v / length, -sign*u / length)
        options.append((hypot(dx - t*u, dy - t*v), point, normal))
    _, point, normal = min(options, key=lambda option: option[0])
    if max(normal) >= 0:
        raise ValueError("Profile direction inconsistent with this example")
    return point, normal


def sample(image, x, y):
    i, j = floor(x), floor(y)
    if not (0 <= i < len(image[0]) - 1 and 0 <= j < len(image) - 1):
        raise ValueError("Outside saved crop")
    a, b = x - i, y - j
    return ((1-b) * ((1-a)*image[j][i] + a*image[j][i+1]) +
            b * ((1-a)*image[j+1][i] + a*image[j+1][i+1]))


def profile(frame, data):
    image = frame["intensity_yx"]
    digest = sha256(b"".join(bytes(row) for row in image)).hexdigest()
    if digest != frame["crop_sha256"]:
        raise ValueError("Changed CT crop")
    (qx, qy), (nx, ny) = nearest(frame, data["xy_query"])
    x0, y0 = data["crop_origin_xy"]
    return [sum(sample(image, qx-x0 + nx*i/10 - ny*j, qy-y0 + ny*i/10 + nx*j)
                for j in range(-2, 3)) / 5 for i in range(251)]


def crossings(values, voxel_um):
    """First crossings on the rise from the pre-peak minimum to the maximum."""
    hi = max(range(len(values)), key=values.__getitem__)
    lo = min(range(hi + 1), key=values.__getitem__)
    if lo >= hi:
        raise ValueError("No rising signal")
    out = []
    for fraction in (0.25, 0.50, 0.75):
        target = values[lo] + fraction * (values[hi] - values[lo])
        j = next(j for j in range(lo + 1, hi + 1) if values[j] >= target)
        t = (target - values[j-1]) / (values[j] - values[j-1])
        out.append((j - 1 + t) * voxel_um / 10)
    return out


def plot(results, step):
    """Small accessible SVG. Every path uses all 251 samples."""
    rows = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="380" viewBox="0 0 960 380" role="img">',
        '<title>PHerc. 139 site 4. Distance from Ridge to the intensity rise</title>',
        '<desc>Three profiles sampled across a gap. Half rise lies 41, 32 and 25 micrometres from Ridge. The physical sheet is uncertain.</desc>',
        '<rect width="960" height="380" fill="#fbfbf6"/>',
        '<g font-family="DejaVu Sans,sans-serif" fill="#183845">',
        '<text x="36" y="39" font-size="22" font-weight="bold">Site 4    /    CT intensity across the bend</text>',
        '<text x="36" y="68" font-size="15">The nearby band shifts relative to the proposed line between slices.</text>',
    ]
    for level in range(0, 201, 50):
        y = 306 - level
        rows.append(f'<path d="M80 {y}H620" stroke="#d5deda"/>')
        rows.append(f'<text x="68" y="{y+5}" font-size="13" text-anchor="end">{level}</text>')
    for tick in range(0, 61, 10):
        rows.append(f'<text x="{80+9*tick}" y="329" font-size="13" text-anchor="middle">{tick}</text>')
    rows.extend([
        '<text x="350" y="359" text-anchor="middle" font-size="15">Distance from Ridge toward band (µm)</text>',
        '<text transform="translate(26 206) rotate(-90)" text-anchor="middle" font-size="14">CT intensity (8-bit)</text>',
        '<text x="674" y="124" font-size="15">Slice Z</text>',
        '<text x="910" y="124" font-size="15" text-anchor="end">Half rise</text>',
    ])
    for i, (z, values, (_, mid, _)) in enumerate(results):
        color, dash = [("#40598b", "9 4"), ("#006962", "none"), ("#a5441b", "3 3")][i]
        line = " ".join(f"{80+9*j*step/10:.2f},{306-value:.2f}" for j, value in enumerate(values))
        h = 170 + i*55
        k = int(mid*10/step)
        height = values[k] + (mid*10/step-k)*(values[k+1]-values[k])
        rows.extend([
            f'<polyline points="{line}" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}" fill="none"/>',
            f'<circle cx="{80+9*mid:.2f}" cy="{306-height:.2f}" r="5" fill="{color}" stroke="white"/>',
            f'<path d="M674 {h-6}h38" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>',
            f'<text x="724" y="{h}" font-size="17" fill="{color}">{z:,}</text>',
            f'<text x="910" y="{h}" text-anchor="end" fill="{color}" font-size="17" font-weight="bold">{mid:.1f} µm</text>',
        ])
    return "\n".join(rows + ["</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, help="Write a newly generated chart to an unused path")
    args = parser.parse_args()
    data = json.loads((HERE / "site4.json").read_text())
    with (HERE / "outcomes.csv").open(newline="") as f:
        records = list(csv.DictReader(f))
    if [r["site"] for r in records] != list("123456") or records[3]["proposal_sha256"] != data["proposal_sha256"]:
        raise ValueError("Unexpected site list or proposal identity")
    results = []
    print("Slice Z    25%     50%     75%    (µm)")
    for frame in data["planes"]:
        values = profile(frame, data)
        cuts = crossings(values, data["voxel_um"])
        print(f"{frame['z']:7d}" + "".join(f"{value:8.1f}" for value in cuts))
        results.append((frame["z"], values, cuts))
    if args.svg:
        with args.svg.open("x", encoding="utf-8", newline="") as f:
            f.write(plot(results, data["voxel_um"]))


if __name__ == "__main__":
    main()
