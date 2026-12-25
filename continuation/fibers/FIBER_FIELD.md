# PHerc. 139 fiber field and registration

This is a local crop of a published model prediction. It supplies no independent label for sheet identity. The experiment uses the separate 2.399 µm CT scan and the public registration between two scans of the same papyrus. The model's exposure to this region during training is unknown.

## Rebuild the input

Run beside these scripts with NumPy, SciPy and Python 3.12. Set `FIBER_CACHE` to a location outside the repository. An empty cache needs roughly 10 MB of downloads and 31 MB of disk.

```sh
python -m pip install numcodecs==0.18.0
export FIBER_CACHE="$(mktemp -d)"
python fetch_fibers.py
python fetch_fibers.py --offline
python reg.py
```

The [downloader](fetch_fibers.py) checks [hashes](fiber_pins.json) for all eight metadata and registration records, 80 compressed chunks and the final byte array. Missing chunks, changed inputs and corrupt cache entries stop the run. The output is `$FIBER_CACHE/presence.npy`, an unmodified ZYX array of unsigned bytes with shape 256 × 320 × 256. Use `reg.load_presence()` to read it with validation.

## Which grid?

The Vesuvius Challenge [inference record](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/representations/predictions/fibers/20260102150214-fibers-20260915212757-L1/inference.json) identifies the model as `scrollprize/lasagna-fiber` and the scan as 20260102150214. The model read level one and reduced its output by a further factor of four. We use its finest published [presence grid](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/representations/predictions/fibers/20260102150214-fibers-20260915212757-L1/PHerc0139-20260102150214-las-sd1-59ad8624_presence.ome.zarr/.zattrs), level three, with spacing 8 × 2.399 = **19.192 µm**. The crop starts at XYZ (1856, 1984, 1664) on this grid. It covers the selected w059 location. The 0–255 values express model output intensity. They do not establish calibrated probabilities or resolve individual physical fibers.

[Registration code](reg.py) uses the published [r2 transformation](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/transform.json) and its separately fitted forward and inverse thin-plate splines. Each spline uses the negative distance kernel in its own normalized coordinate frame. The benchmark surface is in scan 20250728140407 at 9.362 µm.

- `scan_to_field(xyz)` maps full-resolution benchmark XYZ through the inverse into the fine scan, divides by eight and subtracts the crop origin. Output is local **XYZ**. Reverse its final axis to index the ZYX array. Exclude invalid mesh cells first.
- `field_to_scan(xyz)` undoes the scaling and crop and applies the published forward transform.
- The default offset is zero because the OME metadata specifies scale without translation. Calling both functions with `offset=3.5` instead uses the centre of an 8-voxel block in fine-scan coordinates. This is a sensitivity check on the sampling convention.

## What the audit establishes

For the [published r2 fit](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/fit/fit.json), we reproduce the reported inverse-registration errors of the 40 [holdout](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/transforms/20260102150214-to-20250728140407-r2/holdout.json) patches marked `lines-up`. Median error was 2.699 µm and the 90th percentile was 4.328 µm. The other 29 patches were marked partly (17), uncertain (10) or no (2). This is an implementation check against accepted correspondences. It does not guarantee that registration at w059 is accurate to those tolerances. Local alignment, output resolution and the model's own errors all limit interpretation.

Credit the Vesuvius Challenge, Lasagna-Fiber and volume-registration contributors, and G. Angelotti et al., [*Vesuvius Challenge – CT Scans of Herculaneum Papyri*](https://scrollprize.org/data#how-to-cite). Preserve attribution and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) terms for derived data. This release contains no original prediction arrays or scan data.
