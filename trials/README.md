# Surface review trials · 28 December 2026

Waleed (@waleed2247) with AI-assisted implementation and evaluation. Four surface studies. No repair has independent human confirmation.

[PHerc. 814 paired benchmark](PHerc814/paired/) compares eight natural gaps with eight masked controls. The CT correction improved the image scores but increased coordinate error in seven controls. [Test another method](PHerc814/paired/BENCHMARK.md) or [download the offline viewer](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/paired/PHerc814-Paired-Review.html).

| Findings | Offline viewer |
|---|---|
| [PHerc. 139 · red markers in w068–w072](PHerc139.md) | [35 XY views across seven sites](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc139-Review.html) |
| [PHerc. 814 · CT Mend gap 25](CT-Mend.md) | [21 views across three orientations](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/CT-Mend-814.html) |

[PHerc. 814 cross-scan study](PHerc814/) includes an [offline comparison](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/PHerc814-Review.html) and [replay archive](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/PHerc814-Research.zip). A correction improved the fine-scan profile measure and lost native seam agreement on all three fully covered sites. The tool defaults are unchanged. [Cross-scan checksums](PHerc814/SHA256SUMS)

Download each HTML file, then open it locally. No installation or network access is required to view the comparisons. [Viewer checksums](SHA256SUMS)

## Reproduction

Use a scratch copy of this directory. The scripts write local files and regenerate the viewers. Use a separate environment for each project.

1. Download the [PHerc. 139 v1.3 pack](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/download/v1.3/PHerc0139_start_w068-w072_z00900-10700.zip) and extract its top-level folder here. Verified archive SHA-256 is `f8fe659ad2dcb3873803e74998a1c1fa9a7d96d129c513a8bd6b1a8c922ac953`.
2. Put a clean [CT Mend checkout](https://github.com/eddieran/vesuvius-ct-mend/tree/2e95fcde6d2c56e4945c953ba44e335b6963acee) here as `vesuvius-ct-mend-main`. In that directory use its Python 3.11 instructions to run the online demo and repeat offline. Leave only these two matching trial outputs in the checkout. Keep the pinned demo cache.
3. Back in the scratch directory use Python 3.12 with the [Ridge dependencies](../continuation/patch_fill/requirements.txt). Set PYTHONPATH to the absolute path of [continuation/patch_fill at 83921b2](https://github.com/waleed2247/papyrus-ridge-tracer/tree/83921b297190ac047c524395da6e0dc8ccb802c8/continuation/patch_fill). The remaining commands use that environment.

```sh
set -e
export OPENBLAS_NUM_THREADS=1
python -B marker.py
python -B red.py
python -B support.py
python -B ct.py
python -B more.py
sha256sum -c ct-checksums.txt
python -B cuts.py
python -B make.py
sha256sum -c SHA256SUMS
```

The CT scripts fetch public native Zarr chunks for scan 20260102150214. Check all seven scan arrays are present. Checksum differences can arise from software versions or image encoding. Investigate any mismatch before claiming byte-identical results.

## Sources and terms

- [Vesuvius Challenge CT scans](https://scrollprize.org/data#how-to-cite), Giorgio Angelotti et al. PHerc. 139 scan 20260102150214 at 2.399 µm and PHerc. 814 scan 20250804134230 at 9.362 µm.
- [TAUIL-Abd-Elilah / spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/tag/v1.3), [sheetwalk](https://github.com/musicowololo-source/sheetwalk) and [AndreasHad04](https://github.com/AndreasHad04/pherc139-unrolled) for the winding pack and comparison locations.
- [Ran / CT Mend](https://github.com/eddieran/vesuvius-ct-mend/tree/2e95fcde6d2c56e4945c953ba44e335b6963acee) and [tifxyz-gapfill](https://github.com/ARaggedyHeart/tifxyz-gapfill/tree/be7ac6cc0cbceb7043df73731e21bee76b9fc764) by Recordline contributors.

Cropped CT, screenshots, data and derived overlays are under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Changes include subsampling, candidate interpolation, cropping, triangle intersections and projected overlays. Original scripts are under the [repository MIT licence](../LICENSE). No full volumes, source meshes or private correspondence are included here.
