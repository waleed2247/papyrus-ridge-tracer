# Papyrus Ridge

CPU tools for separating touching papyrus fibers, testing short gap repairs and choosing paths for manual review. The input is a binary fiber mask. No model training or GPU is required. The motivating problem is [fiber connectivity for virtual unwrapping](https://scrollprize.org/2026_open_problems#fibers-as-connectivity-clues).

**Repair improved both ScrollGT run-length scores over the original connected components on 18 of 21 public cubes, including 7 of the 10 held out of the mask model’s training.** It inferred extra foreground. The companion Ridge v2.1 method preserves the mask exactly and favors separation at a substantial cost in continuity. Both are experimental. Neither establishes a physical connection between windings.

![Actual 2D section of three results on a constructed 3D input. A contact merges two synthetic strands under connected components. Ridge separates the strands. Repair fills a short gap and marks inferred volume in gold.](example.svg)

Run `python example.py` to regenerate the figure from the algorithms.

## Try the methods

Use Python 3.12. Set `GT` to the [pinned ScrollGT checkout](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76). Use fresh output paths.

```sh
python -m pip install -r requirements.txt
cube="$GT/data/fibers_s5_13497_01497_02497_256"
python trace_mask.py "$cube/mask.npz" outputs/ridge-example
python trace_mask.py "$cube/mask.npz" outputs/repair-example --mode repair
python review/demo.py synthetic-review.html
```

The last command works without ScrollGT. Open the resulting page locally and look around the midpoint. A simulated third strand is absent from the input mask. The viewer shows intensity and labels in three planes at 17 positions along a proposed path.

| Output | Use | What to inspect |
|---|---|---|
| [Ridge v2.1](METHOD.md) | Keep the supplied foreground and propose distinct strands | Look for fragmentation, unresolved contacts and reused IDs across gaps |
| [Repair](REPAIR.md) | Test a reconstruction that separates thin contacts and fills aligned gaps | Inspect the added voxels and any newly joined IDs against CT |
| [Review paths](review/GEOMETRY.md) | Start with a small set of Ridge paths for manual inspection | Check every path in the original frame before using it |

Each output contains ZYX int32 `labels.npy`, with zero background and cube-local instance IDs. Ridge writes `unresolved.npz`. Repair writes `added.npz`. Both NPZ files contain `shape` and C-order `packed` bits as in the original mask. An absent flag does not certify a correct assignment.

## Evidence

[Every scorecard and split](RESULTS.md) · [Reproduction instructions](REPRODUCE.md) · [Per-cube comparison](scores/comparison.csv) · [Source and input hashes](manifest.json)

Repair lowered voxel precision on all 21 cubes. Ridge v2.1 beat Loomline on penalized ERL in 18 cases and on raw ERL in three. Ridge recorded fewer merge events on 20 cubes but more splits on 20.

The two ScrollGT v3 measures below are raw and merge-penalized expected run length (ERL), in voxels at tolerance two. Long uninterrupted assignments raise raw ERL. The penalty removes credit for IDs touching multiple reference fibers. No size classes are averaged together.

![Five methods on all 21 benchmark cubes, with separate raw and penalized ERLs by split and cube size.](benchmark.svg)

The [Villa scan-context rows](scores/villa_context.csv) are from the [published ScrollGT comparison](https://github.com/jonmarrs/scrollgt/blob/cd496a298e277aeabfc3ede83304f8df869ecc76/baselines/BASELINES.md). Villa uses its own predicted centerlines and 128 additional voxels of scan context. Its foreground coverage differs. These are published numbers, without a new Villa run. Regenerate the chart with `python figure.py > benchmark.svg`.

### Scroll 3 held out, eight 512³ cubes

| Method | Raw ERL | Penalized ERL | What changed |
|---|---:|---:|---|
| Connected components | 198.64 | 15.39 | Original 26-neighbor floor |
| Repair | 202.32 | 19.03 | Added 2.88% foreground across these cubes |
| Ridge v2.1 | 121.73 | 68.78 | Same mask |
| [Loomline](https://github.com/a88132100/papyrus-loomline/tree/9a518a54b516c4d4e68ae9576ea5728948606b39) | 145.20 | 63.56 | Published same-mask comparison |

Repair improved both measures on seven of eight cases. On the eighth, `s3_00994_00494_01994_512`, both fell. Mean merge events rose from 666.75 to 687.00 and mean splits from 2,771.75 to 2,823.38. Voxel precision fell from 0.2476 to 0.2437. The gains do not support a general claim of safer connections.

### Scroll 5 held out, two 256³ cubes

| Method | Raw ERL | Penalized ERL |
|---|---:|---:|
| Connected components | 47.330 | 4.245 |
| Repair | 45.715 | 6.625 |
| Ridge v2.1 | 28.070 | 13.235 |
| Loomline | 34.340 | 11.090 |

Neither method beat the original components on both measures on either cube. Repair added foreground and increased merge events. On the 11 cubes seen by the mask model, Repair improved both scores on all 11. The [tables](RESULTS.md) separate primary, cross-scroll and held-out results by size.

### What explains the gain?

A diagnostic relabels the repaired foreground with fresh connected components. Repair has higher penalized ERL on all 21 cubes against this control, and higher raw ERL on none. On Scroll 3 the control gives 205.93 / 11.95. The raw gain over the original benchmark floor relies on filling gaps. The segmentation and label changes make different contributions. [See the four conditions and parity checks](REPAIR.md).

### Review paths

On the eight Scroll 3 cubes, the geometry queue selects just **80 of 22,659** proposed paths. Within four voxels, 66 of 80 agreed with one annotated fiber at both endpoints and at least 90% of samples, versus 40 of 80 length-matched alternatives. Within two voxels, the counts were 33 versus 12. At two voxels the geometry queue led on each of the eight cubes. Mean selected endpoint span was 77.8 voxels, compared with 375.8 for longest-first selection. On the two held-out Scroll 5 cubes only 8 of 20 selected paths passed at four voxels and 3 of 20 at two.

These exploratory counts describe short review seeds. They cannot establish long-range accuracy, reading gains or reviewer time saved. [Selection and matching rules](review/GEOMETRY.md) · [Edit in WEBKNOSSOS or transfer to VC3D](review/NML.md) · [Inspect aligned local CT](review/CT.md)

### Optional Zarr export

```sh
python to_zarr.py outputs/repair-example outputs/repair.zarr --origin 13497 1497 2497 --voxel-um 7.91
python check_zarr.py outputs/repair-example outputs/repair.zarr
```

The example origin is specific to the named cube above. The group stores `labels` and the method’s flag array in local ZYX coordinates with 64³ zlib-compressed chunks, source origin and spacing attributes. A viewer may require manual placement. The optional validation command needs GDAL’s multidimensional Zarr reader.

## Attribution and scope

Waleed ([@waleed2247](https://github.com/waleed2247)), with AI-assisted development, evaluation and documentation. [MIT license](LICENSE). Thanks to Vesuvius Challenge, Villa and the annotators, the authors of fiber_hz_vt, ScrollGT and Loomline. The input masks, human annotations and source scans are not bundled.

This is a local evaluation on a public benchmark. Six annotated cubes informed method selection. Other benchmark results were known before the current implementations. The original two-cube target failed. See [exposure and version history](METHOD.md) before interpreting any result as generalization.
