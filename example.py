"""Draw an actual cross-section of three predictions on a small synthetic mask."""
from pathlib import Path
from itertools import groupby

import numpy as np
from scipy import ndimage

from portable.repair import repair
from portable.ridge2.trace_v2 import trace_v2


def example():
    mask = np.zeros((144, 65, 16), bool)
    for z in range(5, 139):
        c = round(4 * np.sin(z/18))
        mask[z, 13+c:18+c, 6:11] = True
        mask[z, 45+c:50+c, 6:11] = True
    c = round(4 * np.sin(44/18))
    mask[44, 18+c:45+c, 8] = True
    mask[91:109, :24, :] = False
    components = ndimage.label(mask, np.ones((3,)*3))[0]
    ridge, unresolved = trace_v2(mask)
    repaired, added = repair(mask)
    if not (np.array_equal(ridge > 0, mask) and np.array_equal(repaired > 0, mask | added)
            and repaired[20, 18, 8] == repaired[112, 15, 8] != repaired[20, 50, 8]
            and components[20, 18, 8] == components[20, 50, 8] != components[112, 15, 8]):
        raise RuntimeError("unexpected result on synthetic illustration")
    return [(components, None), (ridge, unresolved), (repaired, added)]


def draw(out):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1170" height="398" viewBox="0 0 1170 398">',
             '<title>Thin contact and interrupted strand in a synthetic volume</title>',
             '<rect width="1170" height="398" fill="#f7f6f1"/>',
             '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#18384a">',
             '<text x="25" y="34" font-size="16" font-weight="bold" letter-spacing="2">PAPYRUS RIDGE</text>',
             '<text x="1145" y="34" text-anchor="end" font-size="16">Synthetic mask  /  ZY section at X = 8</text>']
    names = ["Connected components", "Ridge", "Repair"]
    notes = [["A thin contact joins two strands.", "The gap interrupts the upper strand."],
             ["The strands receive separate IDs.", "The upper gap stays empty."],
             ["A candidate bridge spans the gap.", "Gold marks inferred voxels."]]
    for col, (labels, flags) in enumerate(example()):
        x0 = 25 + 380*col
        parts.append(f'<g transform="translate({x0} 0)">')
        parts.append(f'<text x="0" y="82" font-size="21" font-weight="bold">{names[col]}</text>')
        parts.append('<rect y="101" width="360" height="162.5" rx="8" fill="#102935"/>')
        palette = ["#61d6c3", "#baadff", "#a1ccec", "#ff90ae", "#d6ec87"]
        colors = {}
        for y, line in enumerate(labels[:, :, 8].T):
            z = 0
            for (ident, flag), group in groupby((int(i), bool(flags is not None and flags[j,y,8]))
                                                for j, i in enumerate(line)):
                n = len(list(group))
                if ident:
                    colors.setdefault(ident, palette[len(colors) % len(palette)])
                    color = ("#f8c356" if col == 2 else "#f0f2f3") if flag else colors[ident]
                    parts.append(f'<rect x="{z*2.5}" y="{101+y*2.5}" width="{n*2.5}" height="2.5" fill="{color}" shape-rendering="crispEdges"/>')
                z += n
        for j, line in enumerate(notes[col]):
            parts.append(f'<text x="0" y="{296+j*24}" font-size="17">{line}</text>')
        parts.append('</g>')
    parts.append('<path d="M25 345H1145" stroke="#bbc7c6"/>')
    parts.append('<text x="25" y="375" font-size="15">Colors identify local instances within each panel. White marks unresolved voxels. This example tests behavior on a constructed input.</text>')
    parts.append('</g></svg>')
    out.write_text("\n".join(parts)+"\n")


if __name__ == "__main__":
    draw(Path("example.svg"))
