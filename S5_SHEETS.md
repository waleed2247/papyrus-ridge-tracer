# Scroll 5 reference surfaces

The [manifest](sheet_manifest.json) pins all 44 numbered TIFXYZ grids `w052` through `w095` published for PHerc. 172 in the **20241024131838 scan at 7.91 µm**. We located the grids via [the community Segment Atlas](https://huggingface.co/datasets/SharpMeow/vesuvius-segment-atlas) and checked the numbered IDs against the [official bucket listing](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/?list-type=2&prefix=PHerc0172/segments/&delimiter=/). The fetcher reads only the official bucket. The nine auto-grown segments outside that numbering scheme are excluded.

The grids supply an external geometric comparison. A number here means the `wNNN` tag in the public segment name. This source does not establish that the tags were all manually verified, that training data are independent, or that every local physical sheet has exactly one tag. Distinct fragments can share a number. A missed intersection can reflect missing reference coverage.

## Fetch and reproduce

Use Python 3.12, NumPy 2.3.5 and Pillow 13.0.0 from the repository root. Use a fresh output directory. Downloading the complete numbered grids takes 123,055,495 bytes. The source cache can be reused.

```sh
python -m pip install Pillow==13.0.0
python fetch_sheets.py --cache ../s5-mesh --out ../triangles --all --audit-all
python test_fetch_sheets.py -v
```

To rebuild without a network connection, add `--offline` and change the output directory. To build a subset, replace `--all` with one or more cube IDs below. The default subset mode fetches only the source segments contributing to those cubes. The optional `--audit-all` repeats selection across all 44 meshes. Each source file is checked against its pinned size and SHA-256 before use. Reproduction checks the arrays independently of ZIP compression and timestamps.

| Cube | Numbered segments | Triangles | Vertices |
|---|---:|---:|---:|
| `s5_06994_00994_04994_512` | 36 | 50,186 | 27,158 |
| `s5_07994_01994_05494_512` | 16 | 14,722 | 8,155 |
| `s5_13497_01497_02497_256` | 8 | 178 | 174 |
| `s5_03997_01497_03997_256` | 1 | 66 | 51 |

Counts include the 40-voxel margin. Only the two 512³ cubes have substantial interior coverage. The last cube has margin coverage alone. The remaining four Scroll 5 fiber cubes have no eligible cells.

## Coordinates and filtering

Grid node coordinates are float32 absolute XYZ in full-resolution voxels. The TIFXYZ scale 0.05 describes the approximately 20-voxel grid spacing. Coordinates already use full resolution. The loader stacks the images in ZYX order and subtracts the cube's ZYX origin once. Each qualifying quad has four finite, nonnegative vertices inside the cube plus a 40-voxel margin. Along each local axis the inclusive bounds are −40 and side length + 39.

As geometric quality controls, all four boundary edges must measure 10–30 voxels and the four corner cross products must have norms above 100 square voxels. Each unit direction must have dot product greater than 0.5 with the first. These checks remove obvious gaps, degeneracies and sharp reversals. A fixed diagonal from upper left to lower right divides each accepted cell into two triangles. Coordinates remain at native mesh nodes. No smoothing or intensity fitting is applied.

Load `<cube>.npz` with `np.load(path, allow_pickle=False)`.

- `mesh_zyx` contains local vertices. `faces` contains zero-based indices. `triangles_zyx` equals `mesh_zyx[faces]` and has shape (triangle count, 3, 3).
- `winding` stores one numeric tag per face. `segment_ids[segment_index]` recovers the full source segment name per face. Adjacent cells in one grid share indices. Separate grids are never welded.
- `normal_zyx` stores unit normals computed using the right-handed XYZ cross product, then reversed into ZYX. The sign follows grid order. It does not certify recto or verso.
- `cube` and `origin_zyx` identify the local frame. Add the origin once to recover full-volume coordinates. Do not index a cube-sized image with negative margin coordinates.

## Attribution and limitations

Credit the Vesuvius Challenge segment contributors and G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. See [CT data credits](CT_DATA.md) and [source terms](https://scrollprize.org/data#licenses), including [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) unless stated otherwise for a particular asset. The repository's code license does not cover the source meshes or scans. Generated patches are cropped, quality-filtered and triangulated derivatives. These are public segment references with the resolution and coverage limitations above.
