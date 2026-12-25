# Inspect a proposed fiber join on real CT

A short gap can interrupt a fiber. Filling it can also join two different strands. This local tool shows you the original intensity and the proposed geometry side by side. Your decisions change the segmentation when you rebuild it. The default is to add zero bridges.

![Offline Scroll 5 review with the third proposed connection selected and all decisions still skipped.](review/bridge_example.png)

*Scroll 5, proposal 17. The screenshot shows the third item in the default queue. Cropped and resliced CT with predicted IDs, from G. Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri. [Credits and CC BY-NC 4.0 terms](CT_DATA.md).*

## Try the public example

From a checkout of Papyrus Ridge with Python 3.12, run the following commands on CPU.

```sh
python -m pip install -r requirements.txt
python bridge_review.py demo ../review-demo --cache ../ct
```

The command downloads the 256³ Scroll 5 CT stack and binary mask, about 17 MB in total. Both are checked against pinned hashes. No account, GPU or hand traces are required. If the mask server is busy, use `--gt "$GT"` with the [pinned local checkout](REPRODUCE.md). Open `../review-demo/index.html` in a browser. It runs offline. This page contains actual CT sections. Keep the project folder and page local.

1. Look at the CT first. Can you follow the same strand from left to right? Compare it with the adjacent overlay. White circles locate the two tips on the center slice. Gold marks proposed foreground. The two source colors mark different starting IDs.
2. Switch between the two perpendicular planes through the join. Move through all thirteen offsets in each plane. Check for another strand, a direction change, missing context or a sheet boundary. The XYZ readout is in full-scroll voxels, left tip first. Inspect uncertain cases in the full scan.
3. Choose **Accept** only for a link you want drawn. **Reject** also forbids the two IDs from being connected indirectly by other approved joins. **Unsure** and **Skip** do not add the link. Move to the next proposal with the arrows. Use **Save decisions** before closing the page. Reloading resets the choices.
4. Copy the downloaded JSON to a local path. Use that path in the rebuild command below.

```sh
python bridge_review.py apply ../review-demo ../decisions.json ../reviewed
python to_zarr.py ../reviewed ../reviewed.zarr --origin 13497 1497 2497 --voxel-um 7.91
```

The example origin is specific to this cube. The outputs are provisional ZYX int32 labels, an `added.npz` bit mask and `audit.json` with the source frame, choices and label digest. The decision file binds the original mask, CT digest, frame, base prediction and proposal list to the batch. A mismatched file or a rejected pair joined transitively stops the rebuild. This check protects against accidental mix-ups. It does not authenticate a reviewer. Keep the JSON and source project together. Always give the commands a new destination.

## Use another crop

The public demo accepts `--cube` for any of the 21 pinned inputs. For your own data, start with the [Zarr importer](ZARR.md) or use a packed binary mask and an aligned, finite, C-order CT array saved as NumPy. The following origin and scale are examples. Substitute the actual full-scroll voxel origin and isotropic spacing for your input.

```sh
python bridge_review.py local mask.npz ct.npy ../local-review \
  --name "My registered crop" --origin 13497 1497 2497 --voxel-um 7.91 --confirm-aligned
```

Both inputs must use identical cropped ZYX coordinates. Confirm the scan, orientation, resolution and origin yourself before selecting `--confirm-aligned`. Matching shapes cannot establish registration. The proposed links use fixed voxel distances developed at 7.91 µm. Other resolutions are untested. The viewer uses a per-link 1st to 99th percentile CT window, trilinear intensity interpolation and nearest-voxel label display. Oblique reslicing can obscure detail.

## What a decision changes

Each batch takes the first ten eligible [Guarded proposals](GUARDED.md) in the original order. Use `--count` to inspect up to 100 in one batch. IDs come from the full list before filtering, so they can skip numbers. The demo shows ten of 76. Unseen or skipped links are never added directly. The no-bridge starting labels already include contact splitting and uninterrupted ridge unions. They can contain errors.

Each view shows one link in isolation. On rebuild, accepted links merge endpoint IDs and add a radius-2.5 voxel tube wherever there is background. Earlier links have priority in overlaps. Accepting a link can also connect other regions sharing those IDs. A rejection does not prevent two tube walls from touching. Check the result in 3D.

## What is known

A [retrospective simulation](SIMULATION.md) used reference annotations to choose among 98 proposals on ten cubes. With approval counts matched, the mean penalized run-length difference was only +0.006 voxels. We have no estimate of human accuracy or time savings. The simulation is excluded from the leaderboard results. Selecting every eligible link through the same rebuild function reproduced all Guarded labels and packed addition digests on the ten 256³ cubes.

To report a problem on public data, include the commit, cube ID, proposal number, orientation, slice offset and what made the join ambiguous or incorrect. A discrepancy between this view and the original CT is especially useful. Avoid sharing private images or datasets.
