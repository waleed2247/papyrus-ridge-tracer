# Reproduce the native comparison

`python check_native.py` reads the published tables with the standard library only. It checks arithmetic, registration hashes and both numerical comparisons. It cannot check the underlying geometry without the inputs.

For full reproduction use Linux x86-64, Python 3.12, VC3D e5707e4 and RectoLocalScrollSolvers 54435f4. Start with the [registered PHerc. 332 replay](../../transfer/README.md) including preparation of its 53 original native surfaces, M7 store, normal grids and smooth scores. Keep absolute paths W (replay workspace), UP (pinned evaluator) and APP (extracted VC3D AppRun). Set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1. Run from continuation/production/local/native with fresh output paths.

## First 53

Predictions receive only the original growpatch directories, scan parameters and cache. Only the scorer and geometry checker use the registered masks. The prediction command below deliberately includes the failed CT experiment to regenerate both arms.

```sh
set -e
python replay.py "$W/pairs" "$W/native" "$W/native-ct" "$W/m7.zarr/0" --pins keys53.json --download
python score_native.py "$W" "$UP" "$W/pairs" "$W/native" "$W/ct-results"
python score_native.py "$W" "$UP" "$W/pairs" "$W/native" "$W/m7-results" --arm smooth
python geometry_native.py "$W" "$UP" "$W/pairs" --pred "$W/native" --scores "$W/ct-results" --smooth "$W/m7-results" > "$W/geometry53.csv"
cmp geometry53.csv "$W/geometry53.csv"
for f in counts paired registration summary; do
    cmp "default53/$f.csv" "$W/m7-results/$f.csv"
    cmp "experimental53/$f.csv" "$W/ct-results/$f.csv"
done
```

In these tables, local means the arm scored in that directory. The smooth comparison rows refer to the earlier registered-grid smoother. Default53 uses the native M7 output. Experimental53 adds CT. The replays of the raw, smoothed and CT candidates used identical native footprints and exact checked strips. We fetched 15 additional CT chunks after the first cache stopped at fresh_025. We repeated all 53 from scratch with pinned chunks and compared every output byte. We also independently ran the default operator without CT and compared its TIFXYZ files with the earlier smooth arm. No scoring threshold or model changed. The alternative geometry check uses separate resampling, normals and a global nearest-triangle search on the same reference meshes.

## Additional 88

These instructions add the public graph inputs to the same workspace. The g, n and l manifests come from the [public graph experiments](../../../fibers/coverage/rescue/external/REPLAY332.md). Build only the required windows. The operator never consumes the reference target during prediction. The case setup and final scoring do require it.

```sh
python rebuild88.py "$W" "$W/graph-cache"
python support88.py "$W" "$W/m7.zarr" "$W/grids"
trial() {
    python confirm.py --work "$W" --up "$UP" --out "$W/confirmation" "$@"
}
trial --step build
trial --step grow --app "$APP" --normal "$W/grids" --m7 "$W/m7.zarr" --jobs 3
trial --step apply --m7 "$W/m7.zarr"
python verify88.py "$W/confirmation"
trial --step score
python geometry_native.py "$W" "$UP" "$W/confirmation" --confirm > "$W/geometry88.csv"
cmp geometry88.csv "$W/geometry88.csv"
for f in counts paired registration summary; do
    cmp "confirmation88/$f.csv" "$W/confirmation/results/$f.csv"
done
```

The bounded cache pins 1,286 required M7 chunks and 7,815 grid slices. The full public prediction has more levels. Only level 0 of the M7 store is exposed to the solver in the replay. Two outer chunks contain entirely zero values in the public source. Their verified bytes are preserved. M7 chunk names are relative to its level 0, which maps to PHerc. 332 CT level 2. Run with the published pins and compare diagnostics if software or CPU differences affect hashes.

Data credit to Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite), the [graph surface contributors](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/), [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K), the VC3D and M7 teams and [Mihajlo Nestorović](https://github.com/nestorvfx/RectoLocalScrollSolvers). See [upstream sources and licenses](../../transfer/README.md) for details. Original data terms apply, including CC BY-NC 4.0 for derived scan material. Code developed with OpenAI Codex under MIT.
