# Directional detection on the ten public 256³ cubes

All counts follow the shipped center adjustment. A pair gives strict / wide matches at two and four voxels. The filtered queues offer ten or up to fifty distinct predicted IDs per cube. Reference identities and predicted labels are local to a cube.

| Group | Pool | Candidates | Y dominant | Y hits | All hits | IDs with hits | Reference fibers | One-to-one | First 10 | Up to 50 |
|---|---|---|---|---|---|---|---|---|---|---|
| Development | Ridge | 876 | 252 | 24 / 107 | 40 / 308 | 37 / 269 | 36 / 257 | 36 / 257 | 11 / 47 of 60 | 25 / 175 of 300 |
| Development | Three axes | 874 | 257 | 24 / 112 | 40 / 322 | 38 / 286 | 36 / 255 | 36 / 255 | 13 / 48 of 60 | 27 / 181 of 300 |
| Development | Union | 1158 | 332 | 33 / 151 | 54 / 436 | 42 / 291 | 40 / 271 | 40 / 271 | 12 / 49 of 60 | 26 / 181 of 300 |
| Scroll 1 follow-up | Ridge | 282 | 65 | 1 / 25 | 10 / 99 | 9 / 92 | 9 / 89 | 9 / 89 | 0 / 12 of 20 | 4 / 48 of 100 |
| Scroll 1 follow-up | Three axes | 272 | 66 | 2 / 26 | 10 / 94 | 9 / 89 | 9 / 84 | 9 / 84 | 1 / 12 of 20 | 6 / 48 of 100 |
| Scroll 1 follow-up | Union | 328 | 80 | 2 / 34 | 12 / 114 | 10 / 92 | 10 / 89 | 10 / 89 | 1 / 12 of 20 | 6 / 51 of 100 |
| Scroll 5 held out | Ridge | 91 | 10 | 1 / 3 | 7 / 24 | 7 / 23 | 7 / 23 | 7 / 23 | 4 / 9 of 20 | 7 / 22 of 85 |
| Scroll 5 held out | Three axes | 112 | 24 | 2 / 12 | 11 / 37 | 11 / 36 | 11 / 35 | 11 / 35 | 5 / 10 of 20 | 11 / 35 of 99 |
| Scroll 5 held out | Union | 156 | 28 | 3 / 14 | 13 / 47 | 12 / 36 | 12 / 35 | 12 / 35 | 5 / 11 of 20 | 12 / 35 of 100 |

One-to-one counts are the maximum cardinality of a matching between predicted IDs and supporting reference fibers over all eligible paths. They are retrospective capacity diagnostics. No annotation enters the queues.

## Equal queue sizes on the two Scroll 5 mask holdouts

After observing that some queues ran out before fifty, we repeated the count at the shortest available prefix per cube (41 and 44). This secondary check uses the same frozen ordering and exactly 85 suggestions per method.

| Pool | Strict hits | Wide hits | Distinct strict fibers | Distinct wide fibers |
|---|---|---|---|---|
| Ridge | 7 | 22 | 7 | 22 |
| Three axes | 10 | 32 | 10 | 31 |
| Union | 11 | 29 | 11 | 28 |

## Individual cubes at the strict tolerance

| Cube | Pool | Candidates | Y dominant | Y hits | All hits | IDs with hits | Reference fibers | One-to-one | First 10 |
|---|---|---|---|---|---|---|---|---|---|
| s1_00497_01497_03997_256 | Ridge | 161 | 1 | 0 | 2 | 2 | 2 | 2 | 0 |
| s1_00497_01497_03997_256 | Three axes | 158 | 1 | 0 | 2 | 2 | 2 | 2 | 1 |
| s1_00497_01497_03997_256 | Union | 196 | 2 | 0 | 2 | 2 | 2 | 2 | 0 |
| s1_00497_02497_02997_256 | Ridge | 136 | 69 | 8 | 11 | 11 | 10 | 10 | 3 |
| s1_00497_02497_02997_256 | Three axes | 133 | 66 | 9 | 11 | 11 | 11 | 11 | 4 |
| s1_00497_02497_02997_256 | Union | 187 | 94 | 11 | 14 | 12 | 11 | 11 | 3 |
| s1_00997_02497_02997_256 | Ridge | 161 | 87 | 5 | 6 | 5 | 5 | 5 | 4 |
| s1_00997_02497_02997_256 | Three axes | 158 | 85 | 5 | 7 | 6 | 6 | 6 | 4 |
| s1_00997_02497_02997_256 | Union | 207 | 109 | 7 | 9 | 6 | 6 | 6 | 4 |
| s1_08997_02997_02497_256 | Ridge | 154 | 65 | 1 | 5 | 5 | 5 | 5 | 0 |
| s1_08997_02997_02497_256 | Three axes | 145 | 66 | 2 | 5 | 5 | 5 | 5 | 1 |
| s1_08997_02997_02497_256 | Union | 180 | 80 | 2 | 7 | 6 | 6 | 6 | 1 |
| s1_10997_02997_02997_256 | Ridge | 128 | 0 | 0 | 5 | 4 | 4 | 4 | 0 |
| s1_10997_02997_02997_256 | Three axes | 127 | 0 | 0 | 5 | 4 | 4 | 4 | 0 |
| s1_10997_02997_02997_256 | Union | 148 | 0 | 0 | 5 | 4 | 4 | 4 | 0 |
| s5_03997_01497_03997_256 | Ridge | 126 | 0 | 0 | 2 | 2 | 2 | 2 | 1 |
| s5_03997_01497_03997_256 | Three axes | 128 | 0 | 0 | 3 | 3 | 3 | 3 | 2 |
| s5_03997_01497_03997_256 | Union | 156 | 0 | 0 | 3 | 3 | 3 | 3 | 2 |
| s5_07997_02997_05497_256 | Ridge | 104 | 58 | 6 | 6 | 6 | 6 | 6 | 0 |
| s5_07997_02997_05497_256 | Three axes | 106 | 58 | 6 | 6 | 6 | 6 | 6 | 1 |
| s5_07997_02997_05497_256 | Union | 120 | 62 | 7 | 7 | 6 | 6 | 6 | 1 |
| s5_13497_01497_02497_256 | Ridge | 44 | 7 | 1 | 4 | 4 | 4 | 4 | 3 |
| s5_13497_01497_02497_256 | Three axes | 58 | 15 | 1 | 7 | 7 | 7 | 7 | 4 |
| s5_13497_01497_02497_256 | Union | 80 | 18 | 2 | 8 | 8 | 8 | 8 | 4 |
| s5_14997_01497_01497_256 | Ridge | 188 | 37 | 5 | 13 | 11 | 11 | 11 | 3 |
| s5_14997_01497_01497_256 | Three axes | 191 | 47 | 4 | 11 | 10 | 8 | 8 | 1 |
| s5_14997_01497_01497_256 | Union | 292 | 65 | 8 | 19 | 13 | 12 | 12 | 2 |
| s5_16997_03997_04497_256 | Ridge | 47 | 3 | 0 | 3 | 3 | 3 | 3 | 1 |
| s5_16997_03997_04497_256 | Three axes | 54 | 9 | 1 | 4 | 4 | 4 | 4 | 1 |
| s5_16997_03997_04497_256 | Union | 76 | 10 | 1 | 5 | 4 | 4 | 4 | 1 |
