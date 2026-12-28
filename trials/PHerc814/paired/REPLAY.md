# Reproduce or extend the paired PHerc. 814 comparison

Use a disposable extracted copy with Python 3.12 and the versions in requirements.txt. Keep the top-level folders side by side. The short checks and benchmark use local files. Raw CT replay is optional. Never mix new predictions with reference arrays while fitting.

## Test a different gap filler

```sh
python -B compare814/benchmark.py export masked --format tifxyz
python -B compare814/benchmark.py export example --format tifxyz --example ridge
python -B compare814/benchmark.py score example
python -B compare814/test_benchmark.py
```

Use the masked tiles as inputs for a new method, save predictions in a fresh directory and pass that directory to the score command. See compare814/README.md for NPZ files, TIFXYZ metadata and explicit abstentions. Once distributed, these are public development examples. The archive includes answers, so this cannot provide a new blind validation of a method tuned against them.

## Run the original and independent checks offline

Run checksums first because the analysis regenerates derived files. The archive includes only sampled CT voxel corners needed for the scored placements, with each volume indexed separately. Unseen locations require the public CT.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
sha256sum -c SHA256SUMS
python -B truth814/test_score.py
python -B truth814/portable.py
python -B next814/geometry.py
python -B next814/offline.py
python -B audit_again814/offline_seam.py
python -B next814/results.py
python -B next814/view.py PHerc814-Paired-Review.html
git clone locks.bundle history
git -C history log --oneline
```

The two reference scorers use finite differences and separate implementations of Euclidean distance and projection on the reference normal. The offline runner repeats the fit, registration checks, profile scoring and native seam measurements. Each file in next814/samples has two arrays per acquisition. The d array is the first difference of sorted packed unsigned coordinates using z × 2³² + y × 2¹⁶ + x, and v holds the corresponding unsigned 8-bit samples. Index 0 is 9.362 µm, 1 is 2.399 µm and 2 is 1.129 µm. Queries outside the supplied coordinates fail. The next814/blocks manifests list SHA-256 hashes of the source Zarr blocks, using these acquisition indices and level-zero Z/Y/X chunk paths. Only the queried voxel corners are available.

The study uses a local Git record, with no external time authority. The frozen prediction manifest digest is 98873bbf2865b6ac28ff148093f7a566e02f05f27c5a3ac6596ddc1065f5af0a. Results retain each site's original method array including measured vertices, held-out coordinates, rejected profiles and coverage. Small numerical differences are possible on other platforms. Investigate any hash or replay failure before relying on a result. The final validation script calls a cache-clear method on the sparse CT wrapper after saving each case. That callback was missing at the first case. The supplied resume.py forwards it to the existing cache and skips finished cases. No scoring or fitted values were changed.

## Optional full source replay

Use a separate scratch copy of the original [research archive](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/b8e8e12f42b5854e54768e775cecef93e7c71071/trials/PHerc814/PHerc814-Research.zip). Follow its mesh preparation instructions to populate xdata/others, install the pinned Ridge tree and fetch the full public transform records. In the compact benchmark only the matrix and required inverse TPS coefficients are present. Use the original reg814 directory for raw replay.

Copy next814, truth814, reference814 and audit_again814 from this benchmark into the full replay directory. Keep the hash receipts and save the provided predictions, validation, samples and blocks outside the working copy before regenerating those four directories. Keep the inputs folder for comparison or move it too. Leave nextcache empty. This step can transfer several gigabytes of public CT. Data terms are at [Vesuvius Challenge](https://scrollprize.org/data).

```sh
set -e
export OPENBLAS_NUM_THREADS=1
python -B next814/select_sites.py
(cd next814 && sha256sum -c INPUTS.sha256)
python -B next814/pipeline.py stage
python -B next814/pipeline.py fit
(cd next814 && sha256sum -c PREDICTIONS.sha256)
python -B truth814/score.py --manifest next814/PREDICTIONS.sha256 --lock 98873bbf2865b6ac28ff148093f7a566e02f05f27c5a3ac6596ddc1065f5af0a
python -B next814/resume.py
python -B audit_again814/seam_audit.py new
python -B next814/results.py
```

The evaluator removes its temporary fine blocks after saving two independent scores, corner samples and hashes for a case. Existing xdata files are read through links. Compare the regenerated block receipts, targets, masks, proposals and scores with the archive before drawing conclusions. The independent source-lineage check is described in reference814/README.md.
