# OneSheet health versus extension failure

See [the protocol and limits](ONESHEET.md). A low-retention flag means less than 80% of eligible quads were kept. Refusals are counted separately. The failure column uses the original extension benchmark, before cutting.

| Span | Cases | Failures flagged | Failures refused | Failures passed | Nonfailures flagged | Nonfailures refused | Nonfailures passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 9 | 0 | 0 | 1 | 3 | 0 | 5 |
| 80 | 4 | 3 | 0 | 1 | 0 | 0 | 0 |
| 160 | 10 | 9 | 1 | 0 | 0 | 0 | 0 |
| 320 | 5 | 4 | 1 | 0 | 0 | 0 | 0 |
| All | 28 | 16 | 2 | 2 | 3 | 0 | 5 |

## Individual traces

| Case | Trusted / valid | Kept / eligible | Retention | Pieces | Decision | Wrong area | Failed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0139_w056__03_extend_side_k64_s40__L0 | 192 / 260 | 76 / 161 | 47.20% | 1 | flag | 0.25% | no |
| 0139_w056__04_extend_side_k40_s40__L0 | 144 / 200 | 119 / 119 | 100.00% | 1 | pass | 0.25% | no |
| 0139_w056__04_extend_side_k40_s40__L1 | 144 / 200 | 119 / 119 | 100.00% | 1 | pass | 0.0% | no |
| 0139_w056__05_extend_side_k40_s80__L0 | 449 / 600 | 99 / 459 | 21.57% | 1 | flag | 22.58% | yes |
| 0139_w056__05_extend_side_k64_s160__L0 | 1208 / 2240 | 526 / 1961 | 26.82% | 4 | flag | 33.52% | yes |
| 0139_w056__05_extend_side_k64_s160__L1 | 2033 / 2240 | 843 / 1961 | 42.99% | 2 | flag | 53.79% | yes |
| 0139_w056__07_extend_side_k40_s320__L0 | 2930 / 6835 | — / 6335 | — | — | refused | 60.86% | yes |
| 0139_w057__04_extend_side_k40_s40__L2 | 144 / 200 | 119 / 119 | 100.00% | 1 | pass | 2.88% | no |
| 0139_w057__04_extend_side_k64_s80__L2 | 612 / 720 | 397 / 561 | 70.77% | 1 | flag | 18.23% | yes |
| 0139_w057__05_extend_side_k64_s160__L0 | 2043 / 2240 | 943 / 1961 | 48.09% | 4 | flag | 37.21% | yes |
| 0139_w057__07_extend_side_k40_s320__L0 | 4540 / 7200 | 1599 / 6699 | 23.87% | 2 | flag | 74.2% | yes |
| 0139_w057__07_extend_side_k40_s320__L1 | 4576 / 5349 | 2499 / 4912 | 50.88% | 3 | flag | 54.61% | yes |
| 0139_w058__03_extend_side_k64_s40__L0 | 192 / 260 | 58 / 161 | 36.02% | 1 | flag | 9.75% | no |
| 0139_w058__04_extend_side_k40_s40__L0 | 144 / 200 | 0 / 119 | 0.00% | 0 | flag | 9.75% | no |
| 0139_w058__04_extend_side_k40_s40__L2 | 144 / 200 | 119 / 119 | 100.00% | 1 | pass | 5.63% | no |
| 0139_w058__05_extend_side_k64_s160__L0 | 1905 / 2240 | 1015 / 1961 | 51.76% | 1 | flag | 28.31% | yes |
| 0139_w058__05_extend_side_k64_s160__L1 | 1717 / 2240 | 961 / 1961 | 49.01% | 3 | flag | 47.04% | yes |
| 0139_w058__05_extend_side_k64_s160__L2 | 1600 / 2240 | 611 / 1961 | 31.16% | 4 | flag | 35.3% | yes |
| 0139_w058__06_extend_side_k40_s160__L0 | 1677 / 2000 | 793 / 1739 | 45.60% | 1 | flag | 28.31% | yes |
| 0139_w058__07_extend_side_k40_s320__L0 | 4750 / 6581 | 2606 / 6065 | 42.97% | 6 | flag | 65.9% | yes |
| 0139_w058__07_extend_side_k40_s320__L1 | 5349 / 7200 | 2094 / 6699 | 31.26% | 8 | flag | 78.64% | yes |
| 0139_w059__03_extend_side_k64_s40__L1 | 192 / 260 | 161 / 161 | 100.00% | 1 | pass | 4.81% | no |
| 0139_w059__04_extend_side_k40_s40__L0 | 144 / 200 | 119 / 119 | 100.00% | 1 | pass | 10.62% | yes |
| 0139_w059__04_extend_side_k64_s80__L1 | 612 / 720 | 561 / 561 | 100.00% | 1 | pass | 29.58% | yes |
| 0139_w059__04_extend_side_k64_s80__L2 | 454 / 720 | 258 / 561 | 45.99% | 1 | flag | 35.66% | yes |
| 0139_w059__05_extend_side_k64_s160__L2 | 1121 / 2240 | 362 / 1961 | 18.46% | 3 | flag | 61.21% | yes |
| 0139_w059__06_extend_side_k40_s160__L1 | 1703 / 1998 | 1377 / 1736 | 79.32% | 1 | flag | 15.5% | yes |
| 0139_w059__06_extend_side_k40_s160__L2 | 893 / 2000 | — / 1739 | — | — | refused | 61.21% | yes |
