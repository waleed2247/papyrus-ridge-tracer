# Can coupling adjacent rows improve growth from one checked strip?

PHerc. 332 retrospective experiment. The earlier [98-case study](../fibers/coverage/rescue/external/RESULTS.md) scored warnings on existing predictions. This experiment makes new surfaces. It changes neither that screen nor any of the locked PHerc. 139 contact submissions.

## Choice and comparison

Use the same 40 by 40 known strip, growth footprint, CT chunks, two previously widened crops and 47.46 µm step for every method. No tracks, fibre labels, scoring references or competing predictions enter the new solve. The solver uses a 3D structure tensor pooled at sigma 3.5 on the half-rate grid. At each substep a tridiagonal solve with weight 1.2 adjusts normal offsets to match the local transverse slope. Run a second time without this correction. Compare both against the published eight-column CT pilot and its fixed wide principal mode. This is an internal baseline comparison.

We used the first 24 graph cases to choose settings. Several configurations were tried. The selected candidate had 2,951 combined errors, six failed cases and four regressions on that development set. Another had fewer combined errors but more failures and regressions. The old scores and meshes of all 98 cases are public and previously examined. The remaining 74 cases are a fixed retrospective check, not blind test data. Keep the two ATLAS groups of five and both later graph groups of 32 visible separately. Source groups and areas can overlap, so do not infer independent trials or unique papyrus area.

## Decision before computing the remaining outcomes

On the 74 comparison cases, look for at least 15% fewer combined errors than the old pilot with no increase in failed cases overall. Report whether row coupling beats the uncoupled variant on total errors. Report wins, ties, losses, both directions of failure transitions, and the worst regression. A failure means more than 160 of 1,600 target positions are uncovered or too far from the reference using the existing pinned upstream scorer and default spacing. Do not count missing results as improvement. Require complete grids for the comparison and reproduce all published pilot counts. Stop on missing geometry or divergent baseline. For illustrations select largest net improvement, median change (lower middle in ascending order), and largest regression on the 74, breaking ties by patch name.

This measures agreement with a particular reference surface. Even perfect agreement cannot certify physical sheet identity. No claim about GrowPatch performance, newly read text, or large continuous surfaces follows from this test.

Candidate SHA-256 `9bc08915cffc995d773d9d796da3bae5bd5360700d13ea0ebd1c8413564f3e40`. Run `PYTHONPATH=.. python -m unittest test_candidate` from this directory with NumPy and SciPy to check the solver on synthetic input.
