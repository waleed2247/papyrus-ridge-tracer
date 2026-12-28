# PHerc. 814 replay guide

Use the extracted archive as your working directory. Use Python 3.12 for the main analysis and Python 3.11 for the comparison software. The original dependency versions are in requirements.txt. Run in a disposable copy. Some commands regenerate reports. No cloud compute account is required.

## Offline verification

With NumPy installed, the first command checks archive hashes, locked proposals, unchanged measured coordinates and headline results. The second compares two sets of saved scores, including all 42 seam comparisons and 66 fine profile counts. No downloads or CT are needed for these commands.

```sh
python -B verify.py
python -B check814/reconcile.py --stable
git clone locks.bundle history
git -C history log --oneline
```

The local Git bundle documents the order of the plans, predictions and exploratory checks. It has no independent timestamp authority. The two initial plans are x814/PLAN.md and x814/EXTENSION.md. Read x814/CONTROL.md and x814/MIRROR.md as post hoc analyses. Only the seven new windows have supplementary scores. The original pilot remains inconclusive.

## Replay from the public volumes

The CT cache alone is approximately 10.2 GB. Use an empty directory with spare space for mesh data, software and intermediate files. The manifest includes extra staging and viewer blocks. Data access is subject to the Vesuvius Challenge terms. The cache command verifies all 4,846 native blocks and three headers. The repository checkout supplies the original map, guards and helper scripts.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements.txt
git clone https://github.com/waleed2247/papyrus-ridge-tracer.git work
git -C work checkout --detach 6ea5730720858459d00c906ea015045194189505
mkdir -p xdata
cp segments.txt xdata/list.log
python -B reg814/fetch.py
python -B reg814/verify.py > registration-replay.json
python -B reg814/extension.py > extension-replay.json
python -B x814/cache.py restore
python -B x814/discover.py
python -B -c 'import json; assert json.load(open("xdata/others.json"))==json.load(open("x814/mesh-hashes.json")); assert json.load(open("xdata/found.json"))==json.load(open("x814/screen.json"))'
python -B x814/evaluate.py
PYTHONPATH=x814 python -B -c 'import evaluate,runpy; runpy.run_path("x814/score_extra.py",run_name="__main__")'
python -B x814/stable.py
python -B x814/control.py
python -B x814/mirror.py
python -B x814/summarize.py
```

Preloading the local evaluate module disambiguates two files with that name. Native scans are sampled in XYZ and stored ZYX. A missing block or a masked zero voxel with nonzero interpolation weight invalidates a profile. CT Mend's native texture comparator keeps zero intensities inside available blocks. For the pilot, compare the missing-object names to reg814/missing-test-blocks.txt and run reg814/check_missing.py from its own directory to check public availability. The primary cache is sufficient for scoring. The render step and fitting step can request public data if a local input is absent.

## Repeat the fit and comparator checks

Run the commands in comp814/REPLAY.md from comp814 in a separate Python 3.11 environment, then return here with the Python 3.12 environment. Use the repository and its populated cache. For a repeat from scratch, preserve the provided predictions, create a separate copy of x814 and run the original solver there. Normalized floating-point scores can differ slightly across numerical libraries. Never replace a frozen manifest to make an altered result pass.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
mkdir -p exchange
ln -s ../comp814/repo exchange/vesuvius-ct-mend-main
mkdir refit
cp x814/*.py x814/*.sha256 x814/*.md x814/screen.json x814/mesh-hashes.json refit/
python -B refit/fit.py
python -B refit/replicate.py run
(cd refit && sha256sum -c LOCK.sha256 REPLICATION.sha256)
```

For the separate software implementation, follow check814/README.md from check814, including the stable option and the location check. Also run `python -B mirror.py` there. The independent method uses a separate sampler, registration checks, Ridge solver and seam scoring code. Both use the same map, official transforms and scan data. No independent human annotations are supplied.

## Rebuild the standalone viewer

```sh
export OPENBLAS_NUM_THREADS=1
python -B x814/render.py
python -B x814/fineview.py
python -B x814/summarize.py PHerc814-Review.html
```

The finer sections use row 5 in every gap. They show the correction projected onto the registered Ridge normal and omit off-section motion. Hatching is invalid CT. The surface panels use the middle scan, a shared 1st to 99th percentile range across methods and a separate range across the five XY slices at each site. For the optional offline display test, install Playwright and Chromium and run `python -B x814/test_view.py PHerc814-Review.html`. Set CHROMIUM to an executable path if needed. It writes fine.png and pilot.png.
