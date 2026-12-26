# Reproduce the four experiments

Use a full checkout. Run these commands from continuation/bridge332 with Python 3.12 in a fresh environment and writable scratch space. Allow several GB for the CT cache and several minutes on CPU. The demonstration reads the open-data bucket and the pinned Sheetstack archives. Reference experiments additionally require the public annotation files under the [Vesuvius data terms](https://dl.ash2txt.org/LICENSE.txt). Keep those inputs local. No model weights or GPU are needed.

    python -m pip install -r requirements.txt Pillow==13.0.0
    python -m unittest discover -s .
    sha256sum -c FROZEN.sha256
    python demo.py full cache --count 166
    cmp delta.csv full/delta.csv
    python illustrate.py full/review first-three-rebuilt.jpg

The quick demo and full demo create regions.csv beside the scripts on first use. From a clean checkout you may also run `python select_regions.py cache regions.csv` once. The file should hash to d634fc2f636cd555da62fe8615125235571c8de12ed61824859393d1e85d1837. Use new output directories. Reuse cache. Selection considers the raw mesh, three uncertain rows with 3–5 consecutive columns and two 3×3 mask-positive ends. All vertices must exist, winding range ≤0.05 turns, steps 32–128 native voxels, chord 0.6–1.3 mm. Greedy thinning at 3 mm kept 166 of 474 matches. This overrepresents short regular runs. These are disagreements to inspect. A low mask can have many causes.

    python acquire.py labels
    python bench.py make labels jobs.json
    python bench.py generate jobs.json cache predictions --mode L
    python bench.py score labels predictions check-manual.csv
    python midpoint.py labels cache midpoint-run check-mid.csv
    python effort.py labels cache check-budget.csv
    python confirm.py test labels cache check-finalbudget.csv
    python replay_chain.py labels cache check-finalbudget.csv
    python compare_totals.py check-budget.csv guided
    python compare_totals.py check-finalbudget.csv hybrid
    python figure.py check-manual.csv check-mid.csv check.svg
    for f in manual mid budget finalbudget; do diff -u "$f.csv" "check-$f.csv"; done

The prediction process gets positions and CT only. The scorer checks the local prediction lock before evaluating. Reference paths in the later budget simulations act as a perfect operator who identifies failures and supplies exact additional anchors. The interpolator never receives the hidden path. Compare the per-window pass decisions first if floating point differences appear across platforms. Local input pin files allow detection of changes to CT chunks. No claim of an independent blind trial.

## Reproducibility records

| Stage | SHA-256 |
| --- | --- |
| Endpoint job file | f1a497da5f8d9cf076b136e84b9b7577b27bd5bbd315a0c30295186c7463376d |
| Primary local prediction manifest | 17806c946dfd799f00e3990732ffe1b0edfbc009c857253fbfeb2dcfbe0c1e0b |
| Sheetstack local prediction manifest | 6ccc6f0e422151f9f8131518e631aba5389064f40e90a80064c6aad7db8c81e0 |
| First budget CT pin dictionary | 23b5fe7634d596644d30f7aa6cee6e953cb71672396c9726bc486e59fa3f0bbb |
| Final budget CT pin dictionary | 7e23148c8f04eb9da21b5968a92733a3f2657ccd95412263fdd7f320d79697b9 |

Geometry uses native XYZ. PHerc0332 scan 20251211183505 has 2.399 µm voxels. Local sampling uses level 2 ZYX, with native indices mapped by subtracting 1.5 then dividing by four to centre each downsampled block. Each missing S3 chunk must return NoSuchKey to use the declared zero fill. Read errors halt the run. TIFXYZ uses the nominal 8-voxel node pitch and contains only proposals. Visualizations sample the mesh with bilinear interpolation and display the intersection of a fixed triangular split with the indicated XY plane. They are narrow level 2 views. Inspect full-resolution CT before editing a production mesh.

## Protocols in order

1. [Surface generation and primary score](https://github.com/waleed2247/papyrus-ridge-tracer/tree/1b68c13dbdf8f31607c46d5bee644be66c2d720a/continuation/bridge332). The tracer reuses the local CT cost and walk from [the earlier repo](https://github.com/waleed2247/papyrus-ridge-tracer/tree/61635a155ec2d993bd16f18152ac571a12500214/continuation/production/transfer/divergence/ct_route).
2. [One additional midpoint](https://github.com/waleed2247/papyrus-ridge-tracer/blob/6c889637bed19e39a700a72bfec8e88bb6b72225/continuation/bridge332/SECONDARY.md). Defined while the original run was in progress.
3. [Guided CT simulation on D/E](https://github.com/waleed2247/papyrus-ridge-tracer/blob/5d89baf78b47d24534547d5f00a6122d18ea133a/continuation/bridge332/EFFORT.md). Developed after seeing A/B/C.
4. [Length rule on F/G](https://github.com/waleed2247/papyrus-ridge-tracer/blob/24aac5e703d363f243e4281f0247a257e36df5c8/continuation/bridge332/CONFIRM.md). Developed after D/E. Do not pool the four studies.
