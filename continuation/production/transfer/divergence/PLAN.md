# Can two disagreeing tracers tell us where to ask for a guide?

This is a retrospective simulation inspired by AndreasHad's suggestion to place a correction where two tracers split. Individual method scores and the earlier single-guide experiment are known. This file fixes the comparison before calculating the paired effect of changing guide placement. There are no new hand labels and we make no claim about other scrolls.

## Pick a point without using the reference

Use all 43 [graph windows](../cases.csv). Compare the original wide CT fit and the uncorrected registered GrowPatch output. At corresponding vertices take the absolute difference along the unit normal of the wide grid, calculated by crossing row and column derivatives. Use centered differences inside and one-sided differences at edges.

Measure the median gap in each complete 11 × 11 growth neighborhood, centered on rows 5–34 and columns 45–74 of the full zero-based grid. Pick the earliest column with a median reaching half the nominal sheet spacing, 13 × 9.4 / 9.596 / 2 voxels. Choose the largest median there and break ties by smallest row. If none reaches the threshold, take the global maximum, then earliest column and smallest row. Report how often that fallback applies.

## Isolate placement

Keep the [earlier experiment](../../../joint/effort/README.md) and its first 21 ranked requests. Compare the new location with the previous fixed point (row 20, column 69) and no guide. Use the same wide, joint and pilot candidates and the same three-voxel margin. GrowPatch only helps locate the guide. No changes to the selector. Simulate the reference point and perturb it by plus and minus three voxels along the reference normal. Exclude the **union** of both 11 × 11 neighborhoods from every arm, even when the guide is unused. Use the same per-case masks for every budget.

The primary comparison uses 21 exact simulated guides with the margin. Require more summed connected reference area than both fixed placement and no guide, with no more failures than fixed placement. Failure means over 10% bad unmasked growth vertices. Report area regressions and threshold crossings. Also report all 43 requests, sensitivity to guide error, the nearest candidate without a margin and the unassisted raw and smoothed GrowPatch baselines. These additional comparisons cannot rescue a failed primary test. Whole-patch agreements can still hide joint errors. Simulated guide requests do not measure work saved by human readers.
