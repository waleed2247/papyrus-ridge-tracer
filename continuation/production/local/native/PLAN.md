# Direct VC3D output | PHerc. 332 transfer plan

Freeze this code before running on any native surface. We already know the earlier registered GrowPatch and smooth scores. All 53 historical PHerc. 332 extensions (10 ATLAS and 43 graph) in [cases.csv](../../transfer/cases.csv) are included. These are short extensions, 40 × 40 new positions per case at 47.46 µm. The scan differs from the one used to develop the long-surface CT repair. This is a transfer and interoperability test on familiar inputs.

## Prediction

Read only each original run/growpatch directory for geometry. Input coordinates are in scan 20251211183505 L2. A checked rectangular generation-one strip is on the left by construction. Select generation one explicitly, or if the channel is unavailable or ambiguous, recover the original rectangle from run/seed using grid_offset, documenting any such need. Never use the registered output, hidden patch positions, score maps or annotation points for fitting. Preserve the full valid footprint and all seed nodes. Use the approved edge's central inscribed square, at most 80 analysis points across. Resample the local base to about 47.46 µm without bridging missing geometry. Outside support leave the input unchanged. A short window or failed geometric check may abstain.

Run the prior M7 smoother on the fine grid. Run wide and transport CT forecasts from the resampled seed alone. Use the published PHerc. 139 local proposal unchanged except for scan pitch and size. Return only displacement to original vertices. Protect seeds, holes and their immediate boundaries. Diminish displacement if the native geometry guard fails. Retain the native smooth-only copy as an ablation. A changed output always requires review.

## Decision

Project all native surfaces using the original wrapper transformation only after fitting. Require exact raw-baseline coordinate reproduction, matching pre-fill coverage, unchanged native seeds and registered checked strip. Count all targets including abstentions. Report the two label families separately and combined. Primary comparison is against untreated native GrowPatch. To pass require fewer aggregate errors, increased connected area, higher mean score, and zero newly failed windows across all 53. Report fixes, new errors and patch-level regressions even if the aggregate passes. Use the same decision criteria separately against native smoothing alone and disclose registered smooth performance as context. No tuning or dropped cases after freezing. Numerical or input format issues must be logged and repaired separately from the decision method. These are public reference proxies, with no claim about operator time or physical sheet identity.

## Prior work and scope

[Original registered comparison, credits and data sources](../../transfer/README.md). [Previously frozen local correction](../PLAN.md). Only code and numeric summaries belong in this repository.
