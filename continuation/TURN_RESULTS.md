# PHerc0139 turn assignments

See [the procedure and limits](TURNS.md). P is the withheld target. Q is the proposed extension. Both counts paired cells with two confident assignments. Unresolved counts cells with clear P but no confident Q. The final two columns use different denominators.

## All target cells

| Span | Cells | Clear P | Both | Same | Different | Unresolved | Same / clear P | Different / both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 (9 cases) | 14400 | 12547 | 9462 | 9258 | 204 | 3085 | 73.79% | 2.16% |
| 80 (4 cases) | 25600 | 21681 | 14522 | 12610 | 1912 | 7159 | 58.16% | 13.17% |
| 160 (10 cases) | 256000 | 214898 | 130728 | 101481 | 29247 | 84170 | 47.22% | 22.37% |
| 320 (5 cases) | 512000 | 436092 | 172442 | 95666 | 76776 | 263650 | 21.94% | 44.52% |
| All | 808000 | 685218 | 327154 | 219015 | 108139 | 358064 | 31.96% | 33.05% |

| Assignment | Clear | Far | Boundary | Doubtful | Ambiguous | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P | 685218 | 71739 | 0 | 20429 | 30614 | 0 |
| Q | 361156 | 343454 | 2981 | 18391 | 34815 | 47203 |
| Q given clear P | 327154 | 277800 | 1792 | 5095 | 29218 | 44159 |

There are 649,748 measured spacings. On the 327,154 paired cells, mean distance to the nearest turn is 20.34 µm for P and 24.97 µm for Q. Mean P to Q displacement is 188.82 µm. Raw turn IDs differ on 108,139 of these pairs, with 0 such pairs having a winding difference below 0.5. Absolute winding difference reaches 1.5 on 37,365 pairs.

## Directed spacing from 12 through 15 voxels

| Span | Cells | Clear P | Both | Same | Different | Unresolved | Same / clear P | Different / both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 (9 cases) | 2868 | 2868 | 2152 | 2148 | 4 | 716 | 74.90% | 0.19% |
| 80 (4 cases) | 5437 | 5437 | 3828 | 3248 | 580 | 1609 | 59.74% | 15.15% |
| 160 (10 cases) | 50374 | 50374 | 32784 | 27437 | 5347 | 17590 | 54.47% | 16.31% |
| 320 (5 cases) | 120980 | 120980 | 50005 | 29527 | 20478 | 70975 | 24.41% | 40.95% |
| All | 179659 | 179659 | 88769 | 62360 | 26409 | 90890 | 34.71% | 29.75% |

| Assignment | Clear | Far | Boundary | Doubtful | Ambiguous | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P | 179659 | 0 | 0 | 0 | 0 | 0 |
| Q | 88769 | 67202 | 669 | 567 | 3922 | 18530 |
| Q given clear P | 88769 | 67202 | 669 | 567 | 3922 | 18530 |

There are 179,659 measured spacings. On the 88,769 paired cells, mean distance to the nearest turn is 20.20 µm for P and 25.40 µm for Q. Mean P to Q displacement is 180.56 µm. Raw turn IDs differ on 26,409 of these pairs, with 0 such pairs having a winding difference below 0.5. Absolute winding difference reaches 1.5 on 8,302 pairs.

## Individual cases, all target cells

| Case | Cells | Clear P | Both | Same | Different | Unresolved | Same / clear P | Different / both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0139_w056__03_extend_side_k64_s40__L0 | 1600 | 1600 | 1226 | 1226 | 0 | 374 | 76.62% | 0.00% |
| 0139_w056__04_extend_side_k40_s40__L0 | 1600 | 1600 | 1226 | 1226 | 0 | 374 | 76.62% | 0.00% |
| 0139_w056__04_extend_side_k40_s40__L1 | 1600 | 1508 | 1358 | 1358 | 0 | 150 | 90.05% | 0.00% |
| 0139_w056__05_extend_side_k40_s80__L0 | 6400 | 5858 | 3149 | 3103 | 46 | 2709 | 52.97% | 1.46% |
| 0139_w056__05_extend_side_k64_s160__L0 | 25600 | 21184 | 12660 | 10333 | 2327 | 8524 | 48.78% | 18.38% |
| 0139_w056__05_extend_side_k64_s160__L1 | 25600 | 21287 | 12966 | 7676 | 5290 | 8321 | 36.06% | 40.80% |
| 0139_w056__07_extend_side_k40_s320__L0 | 102400 | 78177 | 32486 | 16662 | 15824 | 45691 | 21.31% | 48.71% |
| 0139_w057__04_extend_side_k40_s40__L2 | 1600 | 1433 | 1291 | 1290 | 1 | 142 | 90.02% | 0.08% |
| 0139_w057__04_extend_side_k64_s80__L2 | 6400 | 4331 | 3558 | 3141 | 417 | 773 | 72.52% | 11.72% |
| 0139_w057__05_extend_side_k64_s160__L0 | 25600 | 23453 | 15956 | 11089 | 4867 | 7497 | 47.28% | 30.50% |
| 0139_w057__07_extend_side_k40_s320__L0 | 102400 | 84678 | 44919 | 19367 | 25552 | 39759 | 22.87% | 56.88% |
| 0139_w057__07_extend_side_k40_s320__L1 | 102400 | 100789 | 40254 | 33223 | 7031 | 60535 | 32.96% | 17.47% |
| 0139_w058__03_extend_side_k64_s40__L0 | 1600 | 1010 | 766 | 766 | 0 | 244 | 75.84% | 0.00% |
| 0139_w058__04_extend_side_k40_s40__L0 | 1600 | 1010 | 766 | 766 | 0 | 244 | 75.84% | 0.00% |
| 0139_w058__04_extend_side_k40_s40__L2 | 1600 | 1266 | 1135 | 987 | 148 | 131 | 77.96% | 13.04% |
| 0139_w058__05_extend_side_k64_s160__L0 | 25600 | 19149 | 11615 | 10710 | 905 | 7534 | 55.93% | 7.79% |
| 0139_w058__05_extend_side_k64_s160__L1 | 25600 | 23939 | 15030 | 11311 | 3719 | 8909 | 47.25% | 24.74% |
| 0139_w058__05_extend_side_k64_s160__L2 | 25600 | 22727 | 14700 | 10765 | 3935 | 8027 | 47.37% | 26.77% |
| 0139_w058__06_extend_side_k40_s160__L0 | 25600 | 19149 | 11615 | 10710 | 905 | 7534 | 55.93% | 7.79% |
| 0139_w058__07_extend_side_k40_s320__L0 | 102400 | 77638 | 20731 | 14180 | 6551 | 56907 | 18.26% | 31.60% |
| 0139_w058__07_extend_side_k40_s320__L1 | 102400 | 94810 | 34052 | 12234 | 21818 | 60758 | 12.90% | 64.07% |
| 0139_w059__03_extend_side_k64_s40__L1 | 1600 | 1600 | 761 | 710 | 51 | 839 | 44.38% | 6.70% |
| 0139_w059__04_extend_side_k40_s40__L0 | 1600 | 1520 | 933 | 929 | 4 | 587 | 61.12% | 0.43% |
| 0139_w059__04_extend_side_k64_s80__L1 | 6400 | 6400 | 4232 | 3561 | 671 | 2168 | 55.64% | 15.86% |
| 0139_w059__04_extend_side_k64_s80__L2 | 6400 | 5092 | 3583 | 2805 | 778 | 1509 | 55.09% | 21.71% |
| 0139_w059__05_extend_side_k64_s160__L2 | 25600 | 19268 | 8804 | 5943 | 2861 | 10464 | 30.84% | 32.50% |
| 0139_w059__06_extend_side_k40_s160__L1 | 25600 | 25474 | 18578 | 17001 | 1577 | 6896 | 66.74% | 8.49% |
| 0139_w059__06_extend_side_k40_s160__L2 | 25600 | 19268 | 8804 | 5943 | 2861 | 10464 | 30.84% | 32.50% |
