"""Summarize the two paired CT choices with identical starting bands and assessment masks."""
import argparse
import csv
from pathlib import Path
from statistics import median

from patch_summary import N, table
from transfer_ablation import KEY, validate
from transfer_patches import FLAGS, sources

CELLS = [("narrow","regression"), ("narrow","principal"), ("wide","regression"), ("wide","principal")]
CONTRASTS = [("Widen with regression",2,0), ("Widen with principal",3,1),
             ("Switch to principal, narrow",1,0), ("Switch to principal, wide",3,2),
             ("Both changes",3,0)]


def read(file):
    with file.open(newline="") as f:
        rows = list(csv.DictReader(f))
    validate(rows,Path(__file__).with_name("transfer.csv"))
    groups = []
    for name, subset in [("All",rows),("Without flagged",[r for r in rows if r["cube"] not in FLAGS])]:
        cells = []
        for c in CELLS:
            cell = [r for r in subset if (r["neighborhood"],r["slope"])==c]
            cell.sort(key=lambda r:tuple(r[f] for f in KEY))
            cells.append(cell)
        groups.append((name,cells))
    return groups


def rate(rows):
    return 100*sum(int(r["wrong"]) for r in rows)/sum(int(r["visible"]) for r in rows)


def overview(groups):
    for group, cells in groups:
        for (neighborhood,slope),rows in zip(CELLS,cells):
            n=len(rows)
            run = sum(int(r["sustained"]) for r in rows)/(224*n)
            near = sum(int(r["near"]) for r in rows)/(N*n)
            mae = sum(float(r["mae"]) for r in rows)/n
            end = sum(float(r["end"]) for r in rows)/n
            yield [group,n,neighborhood,slope,sum(int(r["wrong"]) for r in rows),
                   f"{rate(rows):.3f}%",f"{100*run:.2f}%",f"{mae:.3f}",f"{100*near:.2f}%",f"{end:.3f}"]


def paired(groups):
    for group, cells in groups:
        for tag,after,before in CONTRASTS:
            diff = [100*(int(b["wrong"])-int(a["wrong"]))/int(a["visible"])
                    for a,b in zip(cells[before],cells[after])]
            delta = rate(cells[after])-rate(cells[before])
            yield [group,tag,f"{delta:+.3f}",f"{median(diff):+.3f}",
                   sum(x<0 for x in diff),diff.count(0),sum(x>0 for x in diff)]


def cube_table(cells):
    for cube in sorted(sources()):
        filtered = [[r for r in cell if r["cube"]==cube] for cell in cells]
        yield [cube,len(filtered[0]),*[f"{rate(cell):.3f}%" if cell else "—" for cell in filtered]]


def report(groups):
    print("# Scroll 3 CT-only ablation\n")
    print("This post hoc comparison isolates two simultaneous changes in the [transfer study](TRANSFER.md). "
          "Every cell uses the same starting band, test geometry and CT data. No fiber guidance, "
          "new parameter fitting, coordinate shift or additional case selection enters the comparison.\n")
    print("**Pooling gradients over a wider neighborhood helped on Scroll 3 when the slope "
          "formula was held fixed.** With regression the pooled competitor-hit rate fell from "
          "14.597% to 12.497%, with 128 tasks improving and 59 worsening. Mean absolute depth "
          "error fell from 12.554 to 11.637 voxels. The rate fell in five of the six cubes "
          "with eligible tasks. Excluding the two previously flagged cubes preserved the direction "
          "of the result.\n")
    print("Switching to the principal direction raised the pooled hit rate under both integration "
          "scales. This explains why changing both factors together obscured the benefit of "
          "wider pooling in the original comparison. Wide regression had the lowest pooled hit "
          "rate in this exploratory grid. These results suggest testing scale and slope separately "
          "on new regions before choosing either setting.\n")
    print("## Four fixed combinations\n")
    print("Narrow pools gradient products with a Gaussian of σ = 2.5. Wide uses three passes of a "
          "19-voxel box filter in each dimension. Regression uses the local least-squares slope. "
          "Principal uses the orientation of the principal image gradient in the advance–depth plane. "
          "Both use Gaussian derivatives at σ = 1.2, the same regularizer and the same slope bounds. "
          "The two intermediate combinations were added after both diagonal "
          "results were known. We omit the two cubes with flagged normal-profile offsets only in the sensitivity analysis.\n")
    print("The primary measure is the pooled hit rate relative to competing local mesh components. "
          "Lower is better. Sustained errors count tracks with at least eight consecutive hits. "
          "Depth errors are in Y voxels, and near means within six voxels.\n")
    table(["Group","Tasks","Support","Slope","Hits","Hit rate","Sustained","MAE","Near","End MAE"],
          overview(groups))
    print("## Paired changes\n")
    print("Each row changes the indicated factor while holding the other fixed, except the last "
          "contrast which changes both. Differences are in percentage points. Negative values "
          "favor the change. Better, tied and worse count directional tasks.\n")
    table(["Group","Change","Pooled Δ","Median Δ","Better","Tied","Worse"],paired(groups))
    print("## Pooled competitor-hit rates within each cube\n")
    table(["Cube","Tasks","Narrow regression","Narrow principal","Wide regression","Wide principal"],
          cube_table(groups[0][1]))
    print("## Verification and limits\n")
    print("The comparison checks the exact identifiers, site counts, hit counts, sustained errors, "
          "near counts, mean errors and end errors for narrow regression and wide principal against "
          "all 402 CT-only transfer records. This is a reproducibility check on public proxies. "
          "The [mesh coverage and identity limitations](TRANSFER.md) still apply. The same scan "
          "can contribute multiple related tasks, so counts cannot be treated as independent trials.\n")
    print("From the repository root with the same cache and local meshes as the [transfer run](TRANSFER.md), "
          "use a new output filename. The check reads the supplied transfer.csv.\n")
    print("```sh\nexport OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1\n"
          "python strips/transfer_ablation.py \"$CT\" \"$MESH\" rebuilt-grid.csv\n"
          "python strips/transfer_ablation_report.py rebuilt-grid.csv > rebuilt-grid.md\n"
          "cmp rebuilt-grid.csv strips/transfer_ablation.csv\n"
          "cmp rebuilt-grid.md strips/TRANSFER_ABLATION.md\n```")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    report(read(p.parse_args().file))
