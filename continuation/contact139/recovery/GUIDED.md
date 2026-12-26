# Frozen second experiment • one simulated guide point

The [automatic method](README.md) traded two gains for two losses on the first 20 registered walks. After inspecting those outcomes, we checked how much one point at 1.5 mm could tell us. On those same 20 cases the following rule changed one patch, for 7 passes instead of 6, with no losses. On AndreasHad's 12 development cases it gave 5 passes instead of 2. These are retrospective results. The first sample is used up.

## Intervention

- Extend the same [registered draw](REGISTRATION.md) from the first 20 to the first 40 using the original hash ordering and all original exclusions. Verify the first 20 against their commitments. Use only draws 21–40 in this test, renumbered 1–20. If there are fewer, report the shortfall. Each is on a separate fibre, at a separate place and at least 700 voxels from all earlier selected seeds. Lock inputs before running. No replacements, tuning or score-based exclusions.
- Fit the original solver and frozen automatic recovery with CT and a seed only. Then simulate a reviewer identifying **one** XYZ point at exactly 1.5 mm along the evaluation walk, rounded to the nearest voxel. The [simulator](make_guide.py) receives the walk. The [guide filter](guide.py) receives the two grids and that one point. It cannot see the rest of the walk.
- Keep the original unless the CT proposal lies within 3.5 voxels of the guide and improves proximity by at least 2 voxels. Reject a guide projected less than 50 voxels from the centre. Blend only in a corridor towards the guide. Use the same edge and angle refusal limits as in the original trial. No choice between multiple guide locations.
- Record hashes of all three outputs before scoring. Run the same strict walk as the first trial. The primary target is more 2 mm passes than the original with no pass lost. Report the original, fully automatic and one-guide results, capped length, changed vertices, rejected edits and cases where the proposal harms the result. Report how many guides were needed, including unused guides.

## Interpretation

Every trial in this arm consumes a simulated guide. Supplying a known point on the reference line makes this an optimistic, assisted experiment. Only the final 0.5 mm of the 2 mm target follows that point. The guide arm has more information than the two unassisted arms. A positive result would warrant human review, without establishing any saving in labour or advantage over manual correction. This trial cannot rescue a failed automatic test.
