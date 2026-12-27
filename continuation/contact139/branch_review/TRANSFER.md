# Transfer test on Abd Elilah’s 94 fibre comparisons

Plan dated 27 December 2026. Freeze before fitting any of the additional cases. The [selection and fibre key](https://tauil-abd-elilah.github.io/spiral-fit-repair/places/places_fibres_through_P.csv) are public in a single file. Use only scroll and place IDs for selection. A separate input check used fibre IDs for overlap counts and compared the 16 overlapping labels to the original key. The test lead has seen the older hundred results including the 081 miss. Geometry counts and CT prefetch precede this plan. This is a prespecified reanalysis of public labels. No prospectively blinded participants.

## Draw and scope

Use [Abd Elilah’s catalogues](https://tauil-abd-elilah.github.io/spiral-fit-repair/places/all/) at their original common point P in native 2.399 µm coordinates. Exclude the 16 PHerc. 139 rows sharing the ordered pair of candidate marks with [OneSheet’s hundred](https://github.com/praysimanjuntak/onesheet/tree/b31533357aa4cba115859fa6005002cdd0aab821/src/winding/plans/follow-hundred), regardless of P. No other exclusions. Report the remaining 57 PHerc. 139 and 21 PHerc. 1451 rows separately and together. Some share endpoints or fibres or lie near old cases. Count rows, and repeat after keeping only the lowest numeric place per identical ordered mark pair per scan. No claims of statistical independence.

## Frozen decisions

Use branch.py and the CT walker as of [d7833ea](https://github.com/waleed2247/papyrus-ridge-tracer/tree/d7833ea795076c5d59c739fa62a0eacea6aaf0c1/continuation/contact139/branch_review), with identical sampling, axes, smoothing, offsets, votes and acceptance thresholds. Use scan 20260102150214 for 139 and 20260319101107 for 1451, both at level 1. A weak preference always abstains.

1. **Fixed frame.** The original 300-step chart includes 43 and 10 rows respectively. Record the other 14 and 11 as structural abstentions. The 1451 run is a transfer with only the source and volume dimensions changed.
2. **Longer view.** Preserve every fixed-frame output. Only for an out-of-length chart, increase the last longitudinal index from 300 to the smallest even integer at least 50 level-one samples past the farther projected mark. Do not move P, alter transverse width, interpolate new seeds or change the scorer. Count an invalid frame as an abstention. Retry transport errors without changing inputs. Stop for missing or corrupt CT.

Hash all predictions before scoring. Report matches, errors and abstentions on the full denominators. Count each named source as a constant baseline both overall and restricted to the same answered rows. The primary question is whether strong calls beat the better constant on those rows, strictly, on **each** scroll under the fixed frame. The secondary question is whether longer views add more matches than errors. Show which source was chosen. Do not use thresholds selected on these labels, an error-free claim, or an automatic correction. These tests measure endpoint preference only. The original hundred, case 081 investigations and any human trials are separate.

## SHA-256 inputs

- Public list of 94 — `6d0ed33ea7735498b9475240aa83a0689616e3448d1ee9f54bc902ec7e9a304a`
- OneSheet hundred.csv — `282f60657fa3940a60ad543964edddb30a985052cae324ed8b356e59e9a53fa5`
- 139 test triplets — `8f9079afd675e0b047f2d2443d0a9c506ac8fdb76a9edb608471413f6486092b`
- 1451 test triplets — `18088f172118bcb5aa3cf151ec454ac4f67224bbf38131fb475db2e36956bada`

The source catalogues use the hashes in [catalog.py](../../production/transfer/divergence/ct_route/catalog.py). Thanks to Abd Elilah, AndreasHad ([139](https://github.com/AndreasHad04/pherc139-unrolled), [1451](https://github.com/AndreasHad04/voluta-pherc1451)), Pray Apostel and the Vesuvius Challenge fibre tracers.
