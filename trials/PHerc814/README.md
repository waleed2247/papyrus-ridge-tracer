# PHerc. 814 · What survives a change of scan?

**The CT correction improved a depth-profile measure on a separate acquisition. It failed the test for adopting a repair.** In all three fully measured gaps, the corrected points better matched the fine scan's surrounding papyrus and the texture across the seam became less consistent in the original scan. Papyrus Ridge keeps its existing defaults.

Waleed (@waleed2247) · AI-assisted analysis and independent numerical replay · 28 December 2026

[Offline viewer](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/PHerc814-Review.html) · [Research archive](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/PHerc814-Research.zip) · [Per-gap CSV](https://github.com/waleed2247/papyrus-ridge-tracer/blob/main/trials/PHerc814/cases.csv) · [Replay guide](https://github.com/waleed2247/papyrus-ridge-tracer/blob/main/trials/PHerc814/REPLAY.md)

Download the HTML and open it locally. The viewer contains seven registered through-depth sections, 28 surface panels and 35 XY planes. The archive contains code, frozen candidate arrays, metrics, a second implementation and input hashes. The full scans remain with the Vesuvius Challenge.

![A section where profile and seam scores disagree](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/trials/PHerc814/fine.png)

*Segment 20250930083742 shows the largest seam loss in the supplementary set. The vertical direction is exaggerated. The two curves are proposed positions, and the rings mark holes in the input. This example illustrates the conflict. All 14 cases are available.*

## What was tested

We filled genuine holes in the 9.362 µm public mesh using frozen Ridge interpolation. Using only 2.399 µm CT for the correction, we estimated the typical intensity profile of the intact outer two rings. A smooth displacement along each missing vertex's normal sought a better match to this template. All measured vertices were preserved byte for byte. Maximum motion was 23.9901 µm or less. We then compared the locked grids on a separate 1.129 µm acquisition.

**Profile correlation** measures how closely a depth profile through the predicted point resembles those on the intact rim in the fine scan. **Seam agreement** compares the orientation of texture on opposite sides of the gap on the original scan. Both are unitless and higher is better within each measure. They test different properties. A second scan can repeat a physical feature of the wrong sheet. No correct writing face, physical repair, additional readable area, letters or operator time saving has been established.

## Original seven gaps

Of 34 PHerc. 814 sites in CT Mend's natural-gap set, seven passed the existing Ridge geometry filters. They contained 252 missing vertices on segment 20250926165636. All seven passed local registration into the middle acquisition. Only gaps 30 and 32 fit completely inside the fine volume bounds. Both failed the local fine registration and coverage requirements. Gap 30 had 49 of 72 rim profiles and 36 of 41 paired interior profiles. Gap 32 had 9 of 72 and 0 of 38. A separate check confirmed that 155 required blocks were absent from the public object listings. **No original gap was eligible for a complete fine-scan comparison.**

| Original gap | Ridge | Corrected | CT Mend | Gapfill |
|---|---:|---:|---:|---:|
| 06 | 0.3512 | 0.3451 | 0.3580 | 0.3975 |
| 07 | 0.1195 | 0.0680 | 0.1780 | 0.2849 |
| 09 | 0.1411 | 0.1675 | 0.1258 | 0.1298 |
| 10 | 0.0670 | 0.0687 | 0.0660 | 0.0886 |
| 17 | 0.3244 | 0.3594 | 0.2932 | 0.3407 |
| 30 | 0.3737 | 0.3736 | 0.3952 | 0.4135 |
| 32 | 0.1871 | 0.1119 | 0.1904 | 0.1708 |
| **Mean seam agreement** | **0.2234** | **0.2135** | **0.2295** | **0.2608** |

All four columns are diagnostic proposals. CT Mend flagged 06 and 17 for inspection. Gapfill refused 06. A separate retrieval of native block 32/32/17 completed the chart for 32. On the earlier six available charts, the Ridge to corrected mean went from 0.2295 to 0.2304. Including 32 reversed that small gain. These results provide no basis for superiority to either alternative.

## Seven other meshes

After the coverage failure, a separate plan selected seven more real gaps with 255 missing vertices. A screen of 11 other 2025 meshes identified 29 geometrically eligible windows inside the fine volume. For each mesh we kept its most central qualifying window when the outermost normalized XY radius was at most 0.70. Selection used geometry before viewing these fine CT profiles. The fit and primary thresholds were fixed before scoring. The original cases retain their outcomes. Other repair tools were compared only in the original set.

| Segment | Rim / 72 | Interior | Profile, Ridge → correction | Seam, Ridge → correction |
|---|---:|---:|---:|---:|
| 20250925222237 | 70 | 40/40 | 0.010 → 0.380 | 0.226 → 0.275 |
| 20250925212701 | 72 | 31/34 | −0.067 → 0.377 | 0.149 → 0.154 |
| **20250928235953** | 72 | 35/35 | −0.031 → 0.255 | 0.241 → 0.228 |
| **20250930083742** | 72 | 37/37 | 0.016 → 0.450 | 0.418 → 0.270 |
| **20250926051122** | 72 | 33/33 | −0.028 → 0.264 | 0.222 → 0.215 |
| 20250925161630 | 72 | 39/40 | 0.100 → 0.522 | 0.401 → 0.473 |
| 20251001060526 | 72 | 35/36 | 0.116 → 0.246 | 0.286 → 0.317 |

**Bold segments** have every required profile under all three depth offsets. Their mean correlation rose from −0.0145 to 0.3227. The mean gains at −6, 0 and +6 µm were +0.2121, +0.3372 and +0.2729. Every complete case improved at each offset. All three lost seam agreement, averaging 0.2936 to 0.2378.

The other four rows use the predeclared secondary analysis restricted to shared valid unshifted positions. Across all seven, 250 of 255 interior positions and 502 of 504 rim profiles were usable for this diagnostic. The equal-site mean rose from 0.0165 to 0.3563. Mean seam agreement across all seven fell from 0.2776 to 0.2760. **The decision required at least five complete sites and no mean seam loss. Both requirements failed.** The seven sites come from one scroll. Neither individual vertices nor scans count as independent scrolls.

## Does the direction or location matter?

These exploratory controls were designed after scoring and cannot change the decision.

- **Direction.** Reversing every displacement preserves its magnitude and the smoothness of the displacement field, including the boundary. On the same 250 interior positions the mean correlation fell to −0.0427. The original correction scored higher at all seven gaps.
- **Location.** On the 248 positions available for every placement, the mean scores were 0.0148 for Ridge, 0.0081 for the mean shift, 0.0262 for random reassignment and 0.3541 for the fitted displacement. At each gap all 199 reassignments scored below the fitted proposal. Reassignment also disrupts smoothness. The trials share data and do not provide 1,393 independent observations.

These results support a location-specific signal that transfers between acquisitions. Validation still requires someone to trace the correct physical sheet independently, especially at the three sites where the measures disagree. The correction was never applied to a source mesh. The experiment stopped before ink testing.

## Verification and limitations

The 9.362 → 2.399 µm map uses the official inverse affine plus inverse thin-plate spline, revision 2. On 45 confirmed holdout patch matches the median residual was 3.002 µm and the 90th percentile 5.829 µm. The 2.399 → 1.129 µm link uses the revision 1 inverse affine. Leave-one-landmark-out error on its 11 points had a 90th percentile of 6.581 µm. Only 99 of 255 proposed supplementary positions were inside their convex hull. Local registration passed on all seven supplementary sites, but these checks cannot bound sheet identity or local registration error at each missing point.

Separate software recomputed site selection, baseline coordinates, registration checks, sampling, scores and controls with the same public data and transform helper. A saturated 255 rim profile exposed a numerical error in the original normalization. Floating-point noise gave a constant profile nonzero influence at one site. Both implementations now treat smoothed 25-sample profiles with range below 10⁻⁹ as zero. The original results remain in the archive. No coverage or decision changed. After that fix the largest available profile disagreement was below 6 × 10⁻¹⁵ and seam disagreement below 5 × 10⁻⁸. A fresh refit matched both original prediction manifests byte for byte. The lock history is local and does not constitute an external preregistration or human validation.

## Credits and reuse

[Papyrus Ridge](https://github.com/waleed2247/papyrus-ridge-tracer/tree/6ea5730720858459d00c906ea015045194189505/continuation/patch_fill) · [Ran / CT Mend](https://github.com/eddieran/vesuvius-ct-mend/tree/2e95fcde6d2c56e4945c953ba44e335b6963acee) · [Recordline contributors / tifxyz-gapfill](https://github.com/ARaggedyHeart/tifxyz-gapfill/tree/be7ac6cc0cbceb7043df73731e21bee76b9fc764)

[Giorgio Angelotti et al., Vesuvius Challenge scans and data terms](https://scrollprize.org/data#how-to-cite). PHerc. 814 acquisitions 20250804134230, 20260309142202 and 20260521123630. CT crops, sampled surface and mesh derivatives, contrast windows, overlays and screenshots are provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Original scripts use the repository MIT licence. Third-party tools retain their respective terms.
