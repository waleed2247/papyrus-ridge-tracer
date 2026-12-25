# Frozen Scroll 5 test · 25 December 2026

Only these two evaluation cubes will be used. They were outside the training set of the reference mask model. Both are public and were absent from local development data. Public baseline tables have been read. The packed model mask for the second target had been returned as Base64 during a file availability check. No held-out mask was decoded, analyzed or tuned against and no held-out skeleton was acquired before recording this protocol.

| Target | Published Loomline merge-penalized ERL | Published Loomline raw ERL | Minimum acceptable raw |
|---|---:|---:|---:|
| s5_13497_01497_02497_256 | 12.16 | 38.57 | 34.713 |
| s5_16997_03997_04497_256 | 10.02 | 30.11 | 27.099 |

**Primary goal.** On each cube separately the v2 merge-penalized ERL must exceed Loomline strictly and raw ERL must be at least 90% of Loomline. Use the original scorer's two-decimal row and the published two-decimal reference. Both conditions must hold on both cubes. Ties on penalized ERL fail. Do not aggregate or substitute cubes. If any condition fails, report that the primary goal failed.

**Secondary comparisons.** Report raw and merge-penalized ERL against the connected-components floor on each cube, together with splits, merges, coverage, precision, component counts and uncertain foreground count. Preserve full score rows and source hashes.

**Method.** Use trace_v2.py and the unchanged sibling trace.py recorded in freeze.sha256. Run each mask once and store the predicted labels before accessing its skeleton. Verify exact foreground identity. Use the original ScrollGT v3 scorer, tolerance 2 voxels, commit cd496a298e277aeabfc3ede83304f8df869ecc76, to evaluate each prediction once. Published comparisons come from baselines/BASELINES.md at that commit and each target's meta.json. No parameter, label or algorithm adjustment after this freeze. Technical interruptions may be resumed for unscored targets from saved predictions. Any deviation must be documented.
