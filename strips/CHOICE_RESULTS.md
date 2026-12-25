# Starting-band selection results

All methods here use CT alone after the starting band. Better and worse count tasks with fewer or more competitor hits than narrow regression. The hit percentage pools assessable sites. Sustained counts tracks with eight consecutive hits. Near is the fraction of all test positions within six voxels of target. MAE is absolute Y error in voxels. See [design and caveats](CHOICE.md).

| Scroll | Method | Tasks | Hits | Sustained | MAE | Near | End MAE | Better | Tied | Worse |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S5 | narrow regression | 97 | 42.290% | 78.33% | 13.916 | 34.41% | 26.522 | 0 | 97 | 0 |
| S5 | narrow principal | 97 | 29.835% | 67.69% | 9.131 | 46.99% | 14.548 | 75 | 1 | 21 |
| S5 | wide regression | 97 | 39.613% | 74.12% | 12.732 | 36.76% | 24.633 | 63 | 5 | 29 |
| S5 | wide principal | 97 | 22.686% | 52.50% | 6.675 | 57.06% | 11.359 | 75 | 3 | 19 |
| S5 | band | 97 | 22.915% | 51.28% | 6.861 | 57.55% | 11.982 | 80 | 9 | 8 |
| S3 | narrow regression | 201 | 14.597% | 46.21% | 12.554 | 40.88% | 21.540 | 0 | 201 | 0 |
| S3 | narrow principal | 201 | 16.449% | 49.74% | 13.746 | 39.99% | 20.797 | 85 | 1 | 115 |
| S3 | wide regression | 201 | 12.497% | 40.07% | 11.637 | 44.03% | 20.746 | 128 | 14 | 59 |
| S3 | wide principal | 201 | 15.742% | 45.13% | 14.404 | 42.90% | 22.227 | 99 | 9 | 93 |
| S3 | band | 201 | 12.637% | 39.66% | 11.628 | 45.01% | 19.444 | 112 | 43 | 46 |
| S3 sensitivity | narrow regression | 191 | 14.139% | 45.59% | 12.381 | 41.42% | 21.021 | 0 | 191 | 0 |
| S3 sensitivity | narrow principal | 191 | 16.559% | 49.98% | 13.761 | 40.35% | 20.905 | 79 | 1 | 111 |
| S3 sensitivity | wide regression | 191 | 12.185% | 39.52% | 11.520 | 44.71% | 20.389 | 122 | 13 | 56 |
| S3 sensitivity | wide principal | 191 | 15.736% | 45.00% | 14.358 | 43.41% | 22.360 | 93 | 8 | 90 |
| S3 sensitivity | band | 191 | 12.655% | 39.69% | 11.595 | 45.40% | 19.238 | 105 | 42 | 44 |

## By cube

The four selection columns count choices. No eligible tasks were available for two other Scroll 3 cubes. See the [exclusions](TRANSFER_RESULTS.md). Each line reuses the same tasks for the baseline and the band choice.

| Cube | Tasks | narrow regression | narrow principal | wide regression | wide principal | Baseline hits | Band hits | Baseline MAE | Band MAE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| s3_00994_00494_01994_512 | 10 | 0 | 0 | 5 | 5 | 23.217% | 12.297% | 15.862 | 12.265 |
| s3_00994_02494_01494_512 | 44 | 10 | 2 | 26 | 6 | 15.510% | 14.863% | 14.666 | 14.235 |
| s3_01994_01494_00994_512 | 6 | 2 | 0 | 3 | 1 | 12.712% | 11.501% | 20.632 | 18.468 |
| s3_01994_01994_01494_512 | 16 | 2 | 0 | 10 | 4 | 15.035% | 11.221% | 10.892 | 9.312 |
| s3_02994_02494_01994_512 | 58 | 2 | 2 | 38 | 16 | 9.935% | 7.959% | 7.474 | 6.513 |
| s3_04494_00994_01494_512 | 67 | 15 | 1 | 41 | 10 | 17.355% | 16.422% | 14.744 | 14.189 |
| s5_06994_00994_04994_512 | 75 | 4 | 2 | 22 | 47 | 46.624% | 29.376% | 13.509 | 7.413 |
| s5_07994_01994_05494_512 | 22 | 1 | 0 | 5 | 16 | 29.274% | 3.512% | 15.304 | 4.980 |
