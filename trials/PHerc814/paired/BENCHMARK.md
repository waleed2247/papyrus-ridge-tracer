# Test a gap-filler on eight PHerc. 814 tiles

Run offline with Python 3.12, NumPy and tifffile from the extracted study directory. Each 11 × 11 tile is a populated public mesh patch with the shape of a nearby real hole removed. The test checks recovery of automated mesh coordinates. These are public development controls. They cannot establish which physical sheet carries the writing.

## Export the inputs

```sh
python -B compare814/benchmark.py export masked --format tifxyz
```

Use a new output folder. For NPZ, replace `tifxyz` with `npz`. To keep an external test independent of the reference files, share only the eight masked tiles and the format instructions until the predictions are fixed. Leave the archive's inputs, targets and baseline files unchanged.

- All coordinates are absolute level-zero XYZ voxels of PHerc. 814 scan 20250804134230, pitch 9.362 µm. A missing vertex has all three coordinates equal to −1. The two outer rings are intact.
- TIFXYZ uses eight folders named `H01.tifxyz` through `H08.tifxyz`. Preserve the supplied meta.json and replace only the three single-plane float32 files x.tif, y.tif and z.tif.
- NPZ uses `H01.npz` through `H08.npz`. Each contains a single float32 array named `xyz`, shape (11, 11, 3) in row, column, XYZ order. For example, use `np.savez("predictions/H01.npz", xyz=filled)`.
- Write one complete prediction for each ID into a separate directory. Return every originally measured coordinate bit for bit. Predictions must be finite and nonnegative. To decline H01, replace its output with `H01.skip` containing a nonempty reason. The same rule applies to any ID. Missing outputs, duplicates, unexplained refusals, extra files and invalid grids stop scoring.

## Score a submission

```sh
python -B compare814/benchmark.py score predictions > scores.json
```

The JSON contains each score or refusal, coverage and the two frozen baselines on exactly the same accepted cases. Euclidean errors in µm apply only to hidden vertices. A tile passes when every hidden vertex is within 38 µm of its original reference. The summary averages the mean errors of accepted tiles equally. Refusals add no passes and contribute no invented error. Always report coverage and pass counts out of eight alongside the mean. If all cases are refused, mean error is null.

## Check the installation

```sh
python -B compare814/test_benchmark.py
python -B compare814/benchmark.py export example --format npz --example ridge
python -B compare814/benchmark.py score example
```

The optional `--example ridge` and `--example corrected` switches export the respective completed baselines. On the full set, Ridge scores 8.6961 µm mean error and 7/8 passes. The correction scores 13.2446 µm and 5/8. The tests verify these results in both file formats and exercise invalid outputs, refusals and incomplete coverage.

The benchmark uses the archived H cases in next814/inputs, next814/predictions and truth814/targets, plus the byte-identical truth814/results.json. No full scans, model weights or network connection are needed. For trusted files only. Giorgio Angelotti et al. and the [Vesuvius Challenge](https://scrollprize.org/data#how-to-cite) provide the source data. Cropped and masked mesh derivatives are under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
