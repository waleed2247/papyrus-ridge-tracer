# Sparse PHerc. 139 fiber field

Use the model, registration, coordinate conventions and attribution in [the field notes](../FIBER_FIELD.md). Here the field coordinates are absolute XYZ at the prediction resolution, 19.192 µm per voxel. Array indexing is ZYX. The raw channel contains predicted presence intensities, with unknown exposure of this region to training. Its absence cannot establish physical absence of fibers.

## Replay

Run in this folder. Set `CASES`, `PRED` and `WORK` as in [the 28-case replay](../../RUN.md). Keep the cache outside the repository. A separate download of the earlier w059 crop is unnecessary. This script downloads the pinned metadata and r2 registration automatically.

```sh
python -m pip install numcodecs==0.18.0 requests==2.34.2
CACHE="$WORK/coverage-field"
python fetch_coverage.py "$CACHE"
python fetch_coverage.py "$CACHE" --offline --verify-plan "$CASES" "$PRED"
python test_field.py
python field_check.py "$CACHE" "$CASES" "$PRED" > "$WORK/fill.csv"
cmp fill.csv "$WORK/fill.csv"
```

To fetch just one case, append its name, for example `python fetch_coverage.py "$CACHE" 0139_w059__04_extend_side_k40_s40__L0`. This uses 13 chunks. For all 28, the [chunk plan](chunks_by_case.json) contains 1,995 distinct keys and about 182 MiB of compressed data and metadata. Chunks can overlap across cases. The [SHA-256 list](chunk_pins.json) covers the compressed bytes before decoding. Each download verifies the digest. Offline mode requires every requested file and checks the same hashes.

## Which sites determine the download?

The optional plan check recomputes the footprint from the proposal coordinates and validity mask plus the benchmark's known and target masks. It uses no withheld coordinates. Take each valid proposal vertex in the extension and the eight approved columns immediately behind the edge. Transform to absolute fiber-grid XYZ with the published inverse registration. Include the tiles intersecting an axis-aligned box from 11.5 samples below to 11 above each coordinate, inclusive, allowing for interpolation and origin conventions. No rectangular volume enclosing the whole bent patch is needed.

## Missing chunks

The published Zarr metadata specifies zero fill. For a pinned fill key, only a 404 with matching S3 NoSuchKey and the exact object key is accepted. The cached representation is an empty file with the corresponding SHA-256 digest. Other errors stop the download after any applicable retries. A zero-fill chunk supplies no observed model support.

Of 1,995 keys, 49 were fill. [Exposure counts](fill.csv) check whether any of eight interpolation corners touches fill at each valid target vertex on the surface and at ±16 normal voxels. Only w058, 320 cells, location 0 was affected on these three planes. Of 91,913 valid vertices there, 6,373 touched fill on the surface, 6,703 at −16 and 6,171 at +16. Counts can overlap. These are vertex checks, so they do not reconstruct the entire interpolated sampling volume or localize every missing value. Treat low coverage there especially cautiously.
