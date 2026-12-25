# Method, exposure and failure modes

## Ridge v2.1

Ridge consumes a binary mask. It finds local maxima of smoothed cross-sectional density in three orientations. It keeps the Z family and the better-supported transverse family, using four samples along each of 121 candidate directions to choose the local tangent. The tracer greedily matches adjacent observations with a cost for displacement, tangent change and skipped sections. It discards chains shorter than seven samples. Compatible ends can share a label across a gap of up to 26 voxels. Interior guide points help assign IDs but never create foreground.

The method keeps compact 26-connected components intact. In five-voxel bands along their principal axis, every voxel must be within 20 voxels of its band centroid and the maximum band population must be below 500. Larger contacts use local assignments to smoothed guides. Among up to twelve samples within seven voxels, longer tracks receive a modest distance preference. Competing IDs within 0.6 weighted distance units trigger abstention. Unassigned foreground receives separate connected-component IDs and an unresolved flag. It counts in the score. A reused ID across empty space is a hypothesis. The review exporter splits disconnected pieces again.

The assumptions can fail in highly twisted layers, large contacts, adjacent parallel fibers or at a crop boundary. A narrow merged pair can survive the compactness rule. Splitting a strand can help the penalized score even as it reduces useful continuity. There is no winding classifier.

## Repair

[Repair](REPAIR.md) uses the stable Ridge chains and a different instance construction. It splits thin contacts by regrowing eroded cores and tests candidate short gaps with tip alignment. It can unite existing IDs, introduce foreground, or both. The new foreground is explicitly marked. Never treat it as observed material. The two methods have separate outputs and complete scores on every cube. Selecting the better result after seeing each target would inflate performance.

## Exposure

The six development cases are the three S1 targets whose Z origins start at 00497 or 00997 and the three 256³ S5 cross-scroll targets. Geometry selection used their annotated scores, including trial component widths, guide support, ambiguity margins, link rules and endpoint extrapolation. The two 256³ S5 held-out cubes were the subsequent [local test](ridge2/PROTOCOL.md) of the original v2. Thirteen more cases used the same frozen v2 without parameter changes. [The CSV](scores/comparison.csv) records these as development, frozen or follow_up. This classification describes the original experiment only.

The two-case test required a strictly better merge-penalized ERL and at least 90% of Loomline raw ERL on each cube. **The original test failed.** Its raw scores were 33.77 / 38.57 and 22.37 / 30.11 relative to Loomline. Penalized pairs were 15.74 / 12.16 and 10.73 / 10.02. Published baselines had been seen in advance. The local hashes lack external timestamping. Prediction hashes were recorded before acquiring the two skeletons. The complete later replay is separate from that original evaluation. The six development label hashes in the manifest were calculated during replay and compared to saved predictions.

## Why retain two versions?

The original v2 code is preserved in `ridge/` and `ridge2/`. Its hashes can be checked with `(cd ridge2 && sha256sum -c protocol.sha256 && sha256sum -c freeze.sha256)`. NumPy may choose a different order for equal-cost links when using different vector instructions. On the two frozen targets, disabling AVX-512 changed some v2 labels and secondary metrics even though both headline ERLs stayed unchanged at two decimals.

v2.1 keeps the same rules and uses stable ordering for the two sorts in link selection and smoothing. Compare `ridge/trace.py` and `portable/ridge/trace.py`. All targets had been observed when this implementation change was made. [The dispatch check](dispatch.json) compares two NumPy settings on one host. The label and flag files for all three v2.1 examples agreed byte for byte across these settings. The same two settings also produced identical Repair outputs on the two S5 held-out cases. A clean CLI replay with NumPy AVX-512 disabled matched the original Repair label digest, packed flags and full scorecard on s3_00994_01994_00494_512. Differences in floating point, eigenvectors or nearest-neighbor ties are still possible elsewhere.

## Reading the measures

Both expected run lengths divide the sum of squared contiguous run lengths by the total scored reference length. The penalized version drops runs from any ID that touches multiple annotated fibers. A label touching k different reference fibers contributes k−1 merge events and, for k above one, a single merged ID. Thus a reduction in events need not mean fewer contaminated IDs. Splits count additional runs within a stretch, including breaks at uncovered points. Coverage measures the fraction of annotated length reached. Voxel precision measures how much positive volume lies near the skeleton. It is sensitive to strand thickness. No score here measures reading accuracy or human time saved.
