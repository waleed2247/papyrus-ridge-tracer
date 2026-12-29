"""Render the README chart from stored no-guide scores. No CT or fitting required."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
INK, MUTED = "#143937", "#425c60"
RIDGE, VILLA = "#006e68", "#a34b15"


def render(scores):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="384" '
        'viewBox="0 0 1120 384" role="img" aria-labelledby="title desc">',
        '<title id="title">Reconstructing the centre of a scroll surface</title>',
        '<desc id="desc">A schematic shows the 72 given and 49 hidden points. '
        'Bars show the fraction of patches passing on each scroll, with no centre guide.</desc>',
        '<rect width="1120" height="384" rx="14" fill="#f4f6f2"/>',
        '<g font-family="Arial, Helvetica, sans-serif" font-size="18">',
    ]

    def label(x, y, value, size=18, color=INK, bold=False, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                     f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
                     f'{escape(value)}</text>')

    label(160, 40, "11 × 11 mesh window", 23, bold=True, anchor="middle")
    parts.append('<rect x="87" y="101" width="146" height="146" rx="6" fill="#f6e5d4"/>')
    for row in range(11):
        for col in range(11):
            hidden = 2 <= row <= 8 and 2 <= col <= 8
            style = f'fill="none" stroke="{VILLA}" stroke-width="2"' if hidden else f'fill="{RIDGE}"'
            parts.append(f'<circle cx="{55 + 21*col}" cy="{69 + 21*row}" r="5.2" {style}/>')
    label(160, 324, "72 fixed boundary points", 19, RIDGE, True, "middle")
    label(160, 352, "49 hidden positions", 19, VILLA, True, "middle")
    parts.append('<path d="M320 26V358" stroke="#c7d7d4" stroke-width="2"/>')
    label(352, 40, "Patches within 38 µm at every hidden vertex", 24, bold=True)
    for y, key, name in [(83, "paris", "PHerc. Paris. 4"), (227, "interior", "PHerc. 1667")]:
        rows = scores[key]["0"]
        total = rows["ridge"]["n"]
        assert total == rows["villa"]["n"] and total > 0
        label(352, y, name, 21, bold=True)
        label(1080, y, f"{total:,} patches", 19, MUTED, anchor="end")
        for i, (method, caption, color) in enumerate([
            ("ridge", "Ridge", RIDGE), ("villa", "Villa inpaint", VILLA)
        ]):
            count = rows[method]["pass38"]
            ratio = count / total
            assert 0 <= ratio <= 1
            pos = y + 36 + i * 41
            label(352, pos + 7, caption, 19, color, True)
            for width, fill in [(413, "#dfe7e4"), (413*ratio, color)]:
                parts.append(f'<rect x="489" y="{pos-11}" width="{width:.3f}" height="22" '
                             f'rx="3" fill="{fill}"/>')
            label(1001, pos + 7, f"{ratio:.1%}", 22, color, True, "end")
            label(1080, pos + 7, f"{count:,}", 19, MUTED, False, "end")
    parts.append('<path d="M352 191H1080" stroke="#c7d7d4"/>')
    label(352, 356, "Each bar spans 0–100%. Counts at right show passing patches.", 17, MUTED)
    return "\n".join(parts + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    data = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    (HERE / "benchmark.svg").write_text(render(data), encoding="utf-8")
