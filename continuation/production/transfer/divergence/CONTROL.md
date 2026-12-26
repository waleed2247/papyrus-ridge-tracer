# Does a split guide add anything to the stronger surface?

The [first comparison](PLAN.md) gave a better result for the guarded CT selector with 21 exact guides at the split. Refined GrowPatch alone did better still. This exploratory follow-up is fixed **after** seeing those comparisons, including per-mesh scores, and before computing the following guide decisions. It is neither a holdout nor a new primary endpoint.

Start with refined GrowPatch. Use the same 43 masks and locations as before. Only request a point on the 18 windows where the measured median separation reaches half a sheet. There is no fallback request. Compare fixed and split locations on those same windows. Switch to wide CT only if its closest triangle is more than 3 voxels nearer to the guide than the refined GrowPatch mesh. Keep the refined surface otherwise. No other candidates, retuning, deformation or retries. Simulate the exact point and both signed three-voxel errors as before.

Report area, errors, failures, switches and regressions against leaving the refined surface untouched. Include a per-window maximum-area choice on the same 18 windows as an unreachable reference ceiling. A useful intervention should increase connected area and avoid any new failed windows compared with no clicks. Check the exact and both perturbed results separately. Do not recommend deployment if only perfect guides help.
