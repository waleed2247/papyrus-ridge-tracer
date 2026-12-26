# Crop exit on the first run

The complete-grid comparison in [the original plan](PLAN.md) **stopped before scoring**. On next_4500_005 the fixed wide baseline had only 1,482 valid growth positions. The pilot used wide regression and had 1,600. Directly checking the two new modes on that same seed showed that both hit the edge of the tensor crop. We did not inspect the new errors before specifying the following replacement analysis. The complete-output requirement already failed.

## Separate comparison

Keep all CT inputs, seed geometry, settings, solver code, metrics and selection criteria fixed. For the fixed wide baseline, the uncoupled method and the coupled method, keep the old pilot's entire prediction if a method leaves the available crop or the new solver encounters no gradient support. Record individual refusal flags and verify exact equality to the pilot in those cases. Do not compare only cases where a method returned geometry. Any other exception, incomplete pilot, or baseline mismatch still stops the experiment.

Recompute the original targets on these fallback policies, retaining all 74 comparison cases. Also report worst-case combined errors and failures for the new solver, charging every refused growth all 1,600 errors and a failure. These are bounds, not measurements. Continue to report counts by group and the 24 development cases separately. The solver itself still raises on an unsafe input. Retaining a pilot does not make it reliable.
