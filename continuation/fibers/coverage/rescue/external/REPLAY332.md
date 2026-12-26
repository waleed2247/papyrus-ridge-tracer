# Reproduce the scroll transfer test

From a checkout of papyrus-ridge-tracer containing the results, change into `continuation/fibers/coverage/rescue/external`. Do not move the scripts out of the checkout. The CT predictor, benchmark pins, PHerc. 139 support table and vote reconstruction live in parent directories.

## Small offline check

Python 3.12 with no packages or downloads. The audit checks integer thresholds, decisions against score rows, whole and regional support counts, failures, partial measurements, and the identities of the two added reviews. It uses the released measurements and does not independently reconstruct missing votes.

```sh
T=$(mktemp -d)
python tally332.py > "$T/tallies.csv"
cmp tallies.csv "$T/tallies.csv"
python support_plot.py > "$T/support.svg"
cmp support.svg "$T/support.svg"
```

## Rebuild from public assets on CPU

Use Linux, Python 3.12, a fresh environment and a fresh absolute work path. Allow several GB of downloads and disk, and memory for a KD-tree over 16 million points. Use a single process at a time. The CT inputs are uncompressed 128³ chunks. The tracks and CT are accessed under the terms of the [Vesuvius Challenge](https://scrollprize.org/data) and stay in the working directory. We used the following package versions.

```sh
W=$(mktemp -d)
python3.12 -m venv "$W/env"
. "$W/env/bin/activate"
python -m pip install numpy==2.3.5 scipy==1.17.0 pyarrow==25.0.1 tifffile==2026.12.12 imagecodecs==2026.11.11 Pillow==13.0.0 requests==2.34.2 numcodecs==0.18.0 PyMaxflow==1.3.2
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install git+https://github.com/mrwatts88/lattice-unroll.git@43945167dbd502e277c56dca75ba97e78144ce6a
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git "$W/solver"
git -C "$W/solver" checkout --detach 54435f432b755469c4214105037507f667dd18f9
curl -fL https://github.com/praysimanjuntak/onesheet/releases/download/v0.19.0/onesheet-clean.zip -o "$W/onesheet-clean.zip"
curl -fL https://raw.githubusercontent.com/praysimanjuntak/onesheet/dd5ddaa8848dadb0ae916179b445dd50159bccb5/src/winding/link_windings.py -o "$W/link_windings.py"
bash replay332.sh "$W"
```

[The replay script](replay332.sh) makes no changes to the checkout. It uses the specified ATLAS byte ranges. To use a complete ATLAS shard instead, change the first `--ranges` to `--download`. It verifies the same row groups either way. It compares each manifest, track fingerprint, CT prediction, support table, screen and score to its committed counterpart. Stop at the first difference. The field caches are from the public OneSheet kit. A changed remote inventory, dependency, floating-point implementation or field may prevent a byte match. The three recorded band solves ran locally. Cache replay and independent arithmetic checks do not establish that every remote dependency will remain available.

For a separate winding check, make an empty directory with symlinks named `patches`, `windings` and `axis.json`. Link the first from a prediction directory and the last two from the matching band. For example, after running the script above,

```sh
mkdir "$W/direct"
ln -s "$W/p_next/patches" "$W/direct/patches"
ln -s "$W/b55/windings" "$W/direct/windings"
ln -s "$W/b55/axis.json" "$W/direct/axis.json"
python "$W/link_windings.py" "$W/direct" --rays 0
```

Compare `linked/patches.csv` by patch ID to [screen_next.csv](screen_next.csv). The fields `agree`, `winding` and `used` correspond to `agreement`, `leader` and one minus the winding warning.

## Check the 52 returned PHerc. 139 grids

Use the same environment. Extract the [original grid ZIP](../REPLAY.md#obtain-new-winding-measurements) into an empty directory and set `GRIDS` to the directory directly containing the three windows. The new checker requires the exact sampled float32 grids. A nearby reconstruction is a different input.

```sh
OS="$W/onesheet"
git clone --filter=blob:none --no-checkout https://github.com/praysimanjuntak/onesheet.git "$OS"
git -C "$OS" checkout 2d9185adbdd8f0733e2e926b2edc918fce7aedef -- results/extension-changed results/extension-changed.csv
python check_return.py "$GRIDS" "$OS/results" "$W/returned139"
```

This checks the 18,960 positions and prior patch counts, recomputes 156 regional summaries, compares both returned tables byte for byte after newline normalization, prints the decision counts and builds `index.html` with all 52 support maps. It relies on Pray Apostel’s returned vote measurements. It does not solve the PHerc. 139 winding field again.
