# Selective correction on continuous GrowPatch surfaces

Prospective rule and comparison, retrospective inputs. Historical A–H meshes, reference outcomes and aggregate smoothing results are already known. This is a test of a new selection policy on those same inputs. No claims of fresh sites or independent sheet identity.

## Locked inputs and controls

Use the eight [previously registered runs](../REPLAY.md) on PHerc. 139 (20250728140407 L0). Match the GrowPatch hashes in ../original/scores.csv and ../additional/scores.csv. Each filled rectangle has 320 rows, 40 checked columns and 320 extension columns at 47.46 µm intervals. For all eight compare unchanged GrowPatch, the existing full coherent update and selective.py. No CT prediction, retracing, reference-based filtering, change of seeds or threshold adjustment.

For a matched three-way test also run the [tiled blend by Udeme Ekanem](https://github.com/udemex10/vesuvius-surface-patches/tree/d3c61e784fad8b75001ce43e18de0d3cb8fb5856/growpatch-blend/scripts). Use the central 16 rows [152,168) of A, C, D, the first L0-location cases of windings 56, 57, 58. Each strip keeps all 360 columns, about 0.71 mm wide and 15.2 mm of growth. The limited width controls CPU cost. These three windows have cached M7 neighbourhoods. Run each method anew on exactly that strip, including its own checked band. Do not pool these with the eight full surfaces. Do not infer whole-surface superiority from the strips.

Use Udeme's original tiled_blend, explicitly locked spacing 32 voxels and mode shared with default upsampling. Global XYZ, same M7 L0 foreground. Require populated data for every tile sample (112 voxels in all axes around seed) and report solved tiles, abstentions and runtime. Reject missing support. Use the actual denser blend output, also bilinearly upsample raw, coherent and selective by the same factor as controls. Restore the checked strip identically in each dense result through the last checked column. Compare on the same original reference points. Also report unresampled GrowPatch. No averaging across grid resolutions.

## Locked policy

Take the previous coherent displacement estimated from single-ridge M7 profiles and calibrated on the checked strip. Rank disjoint 40 by 40 growth blocks (16 by 40 on strips) by mean squared positive excess of absolute displacement above half a voxel. Retain at most the top quarter, breaking ties in row-major order, and require energy at least 0.025 voxel². Ramp the displacement inside the selection over four grid intervals. Use the prior triangle guard and a two-voxel displacement limit. No valid calibration means no edit. The cap is a proposed review budget, not a confidence certificate.

## Decision and time

For each arm count erroneous reference positions (no coverage within three tangential voxels or absolute normal error at least half nominal layer spacing). Use global nearest triangles, identical physical reference area and four-connected passing quads from the first growth column as in ../../crop_check.py. A window fails above 10% errors. Report gains, harms and newly failed windows. Sum areas per task, not unique papyrus. Windows are correlated. In the matched comparison success requires greater total connected area and fewer total errors than both resampled GrowPatch and blend with no new failed case relative to either. Full-surface success separately requires the same against GrowPatch and edits in at most a quarter of review blocks. Report the dense all-block coherent control even if it wins.

Count review blocks containing any changed growth vertex relative to matching GrowPatch. In resampled grids assign substeps to the block of the next original vertex. Report connected area gained per touched block. These are opportunities to inspect changes, not actual corrections. Compare time thresholds as 3600 × (A / B − 1) seconds per comparator hour at unchanged area, where A and B are aggregate connected areas. Negative values mean a required speedup. Record CPU method wall times separately. No human productivity claim without actual timed work and independent quality adjudication. Keep the raw failures and abstentions.
