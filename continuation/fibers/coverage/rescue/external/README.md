# First external test of the PHerc. 139 review rule

[**Results on 98 new PHerc. 332 extensions**](RESULTS.md) · [Reproduce the tests](REPLAY332.md) · [Original freeze](https://github.com/waleed2247/papyrus-ridge-tracer/tree/96358a0e465269dc062d6ce9e09a5839dc786049/continuation/fibers/coverage/rescue/external)

The frozen four checks referred 6/8 failures and 1/2 successes in the ten primary ATLAS cases. Later graph tests examined growth coverage and sampling stability separately. The protocol below is the original plan.

Frozen before scoring new surfaces. Development used [these 39 fits](../TRACKS.md) at 13 known sites on PHerc. 139. Those fits, the original 28 extensions and their between-sample perturbations are ineligible for this test.

## Decision

Use [frozen.py](frozen.py) on the same sampled mesh for all signals. Include the starting strip. Sample every fourth point on both axes from the benchmark grid (about 190 µm per sampled step). For previously sampled meshes use the supplied stride-four grid once. Send a fit for review if **any** of these conditions holds.

1. The full OneSheet cutter refuses or keeps less than 80% of eligible quads.
2. OneSheet's winding check has fewer than 30 hits or less than 95% of hits agree on one winding.
3. Fewer than half of all valid sampled vertices get a vote. Include valid vertices outside the available track heights in the denominator.
4. Of eligible quads wholly in the extension, the full cutter retains less than 80%. Keep the full-patch fit, then restrict the tally.

Equality passes. Use integer counts, the [existing cutter](../../../../ONESHEET.md) and OneSheet [v0.20.0 winding semantics](https://github.com/praysimanjuntak/onesheet/blob/v0.20.0/src/winding/link_windings.py) with numbered lattice-unroll tracks, every third numbered point, four-voxel search and patch angle correction. Record track window, source and any departure from the original procedure. No threshold selection, extra fiber conditions, length overrides or dropping alerts. No eligible growth quads means that measurement is unavailable. Missing inputs are unknown, never fabricated as zero support. A true trigger suffices for a definite referral. A pass requires all four checks. Report complete-input results separately from partial bounds.

## Sampling order

Prefer a different scroll. Start with PHerc. 0846A and the published two-sheet seed set in allanon2/vesuvius-mac-2um. Existing public experiments revealed aggregate results on those starts. Use newly generated predictions only. Select by metadata and geometry, never by scores. Use the first 12 non-overlapping valid 40 by 40 rightward extensions per reference in published seed order, 40 known columns, approximately 47.46 µm pitch. Use the existing Papyrus Ridge CT predictor with its usual pilot. Prioritize one complete case per reference if limited. If geometry or public inputs prevent this, use the first available other supported scroll with reference surfaces and fields, in scroll number order among accessible candidates. If necessary test fresh spatially disjoint PHerc. 139 sites separately. For a surface without a seed list, scan valid windows in row-major order, spaced by at least one patch. Avoid training or refitting. Record any unavailable data, duplicates or limitations on coverage.

Before evaluating candidate errors, pin the case identities and generation procedure. Compare the original two triggers against the union of all four on the same fits. Primary outcome is the existing extension benchmark definition, more than 10% wrong or uncovered in growth, using reference spacing, normals and the fixed benchmark scorer. Report the counts of failures referred, successes referred, missed failures and unresolved decisions. Report zero denominators explicitly. A public reference is a geometric comparator, not physical verification. Do not pool scrolls or count adjacent patches as independent replicates.

## Separate diagnostic if a full replication is infeasible

Still measure available triggers on new real patches, and report logical bounds on the full rule. As a separate controlled challenge, use real reference meshes at the same pitch. Pair each unchanged continuation with a gradual switch onto its nearest adjacent sheet, or, when no neighboring sheet can be matched, a displaced copy one local spacing along the normal. Use a half-cosine transition across the entire new width, leaving all starting vertices untouched. State whether a real second sheet or a simulated offset was used. Evaluate the scripted intervention separately from errors in natural predictions. Never replace winding tracks with reference labels, score patch-level totals as vertex locations, or claim a validation from a partial screen or constructed example.
