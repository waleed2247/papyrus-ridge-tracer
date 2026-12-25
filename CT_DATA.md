# Registered CT intensity inputs

The [CT manifest](ct_manifest.json) identifies the public 8-bit [Villa fiber-skeletons image stacks](https://dl.ash2txt.org/datasets/fiber-skeletons/Dataset004_sk-fibers-binary-20250728/imagesTr/) corresponding to 21 [ScrollGT fiber cubes](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76/data). These are images only. No source stacks, masks or training labels are distributed here.

## Fetch a cube

From the repository root with Python 3.12 and NumPy, choose a cache directory outside the repository. A 256³ cube takes about 16 MiB, a 512³ cube about 128 MiB and all 21 together 1,645,528,930 bytes. The script prints verified TIFF SHA-256 hashes and paths. Rerun the same command to continue after an interrupted download. A mismatching cache entry stops the command and remains untouched.

```sh
python fetch_ct.py --out ../ct s5_13497_01497_02497_256
python fetch_ct.py --out ../ct --verify-only s5_13497_01497_02497_256
# To fetch the full set
python fetch_ct.py --out ../ct --all
python fetch_ct.py --out ../ct --verify-only --all
```

`load_ct(path, cube)` accepts a cache directory or a single TIFF file. It returns a read-only NumPy memory map in ZYX order, without padding or resampling. For the [local review viewer](review/CT.md), save a separate NumPy file at a fresh path.

```sh
python - <<'PY'
import numpy as np
from fetch_ct import load_ct
cube = "s5_13497_01497_02497_256"
volume = load_ct("../ct", cube)
with open(f"../ct/{cube}.npy", "xb") as out:
    np.save(out, volume, allow_pickle=False)
PY
```

## How registration was checked

The cube IDs encode scroll, zero-based ZYX origin and side length. The shape, origin and 7.91 µm spacing match the pinned ScrollGT metadata. The download follows the [upstream dataset mapping](https://github.com/jonmarrs/vesuvius-autoresearch/blob/19db0ae3baa38e90bb65ac716d834c4d72d86d7f/src/vesuvius_autoresearch/fibers/dataset_fetch.py). Each TIFF page was checked for a single uncompressed, contiguous 8-bit grayscale strip. The loader verifies file size and full SHA-256 before using those recorded offsets. It checks the entire C-order pixel digest and the digest of a sample from a separate full-scroll scan download. All hashes here were computed for this release.

For an independent check of the intensity frame, we fetched a sample from each corresponding 16-bit scan using the [ScrollGT scan mapping](https://github.com/jonmarrs/scrollgt/blob/cd496a298e277aeabfc3ede83304f8df869ecc76/tools/context_ct.py). The manifest records each URL, byte range where applicable, raw digest, local starting voxel, sample shape and converted digest.

| Scroll | Scan | Sample per cube | Cubes |
|---|---|---|---:|
| 1 | 20230205180739 | 32 rows across the 256-voxel width at center Z | 5 |
| 3 | 20231117143551 | 32 rows across the 512-voxel width at center Z | 8 |
| 5 | 20241024131838 | Full 128³ level-zero Zarr chunk containing the cube center | 8 |

All 16,949,248 sampled voxel values matched after integer division by 257. These checks cover a portion of each cube. They test registration against the same scans in a different distribution format. They cannot establish that every voxel is correct or that a traced path follows a physical fiber.

To repeat the comparison, run the following after fetching the inputs. The second command contacts the scan server. Scroll 5 comparisons require the Blosc 1 shared library, available as `libblosc1` on Debian. The ordinary fetcher and offline tests need only Python and NumPy.

```sh
python test_fetch_ct.py -v
python check_ct_source.py --out ../ct --all
```

## Data attribution

The [source terms and citation guidance](https://scrollprize.org/data#licenses) list [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) unless a specific asset says otherwise. The repository's code license does not license the source scans. Respect source terms, preserve credits and identify changes when sharing derived imagery.

- Scrolls 1 and 3 use EduceLab-Scrolls, © EduceLab/The University of Kentucky. Data for this work were obtained from EduceLab-Scrolls. S. Parsons, C. S. Parker, C. Chapman, M. Hayashida and W. B. Seales (2023), [EduceLab-Scrolls](https://doi.org/10.48550/arXiv.2304.02084).
- Scroll 5 uses G. Angelotti, S. Parsons, S. Johnson, E. R. Dal Prà, J. Rudolph, P. Tafforeau, A. Mirone, P. Henderson, H. Schilling, F. McDonald, D. Josey, Y. Nader, C. S. Parker and W. B. Seales, [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite), Vesuvius Challenge.

## What this release contains

The [repair figure](PLATES.md), [centerline figure](CENTER_PLATE.md) and [review screenshot](BRIDGES.md) use cropped, resliced and contrast-windowed views with added overlays and text. The review coefficients in [profiles.json](review/profiles.json) were fitted on measurements and path matches from the six public development cubes. These derivative images and coefficients are provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), separately from the MIT software. The original mask predictions and hand traces are credited to the [fiber model authors](https://huggingface.co/scrollprize/fiber_hz_vt), the Vesuvius Challenge annotators and the [ScrollGT distribution](https://github.com/jonmarrs/scrollgt/tree/cd496a298e277aeabfc3ede83304f8df869ecc76). No source volumes, original masks or reference skeleton files are bundled.

## Surface extension examples

The [comparison of tracking methods](strips/WIDE_FIGURE.md), [gain and loss examples](strips/PATCH_FIGURE.md) and [strip examples](strips/STRIP_FIGURE.md) use cropped, interpolated, windowed and annotated samples of the public Scroll 5 volumes and numbered grids. They are supplied under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Credit G. Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri, the Scroll 5 segment contributors and the model and annotation contributors above. Mesh access and source details are in the [Scroll 5 grid guide](S5_SHEETS.md), [Scroll 3 study](strips/TRANSFER.md) and [Scroll 1 spiral guide](strips/SCROLL1.md). The synthetic illustration is generated by the simulation. No source mesh, volume, label stack or individual unwrapped CT map is shipped.
