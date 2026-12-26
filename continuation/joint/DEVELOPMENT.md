# How the CT growth candidate was chosen

These experiments reused only the 24 original PHerc. 332 graph windows on 16 sources for candidate development. Their results were already known for the published CT baseline. The other 74 windows had published baseline results as well. No candidate predictions on the other windows entered this choice. The new study changes the growth algorithm and leaves prior review rules unchanged.

A 40 by 40 starting strip determines the basis and crop. Positions use L2 XYZ, the crop uses L3 ZYX, and one grid step spans 47.46/9.596 L2 voxels. Each of 40 rows advances three times per new column. The global row coordinate is inherited from its edge point. This assumption can fail when a sheet bends sharply or the coordinate grid shears.

The method estimates the local sheet normal by the leading eigenvector of the full CT gradient structure tensor. It steers the column direction in the forward-normal plane. It also estimates how far one row should rise relative to the next using the transverse component of that same eigenvector. At each substep a tridiagonal solve moves the proposed positions along their local normals to reduce disagreement with those rises. The objective is the squared length of the offset vector plus 1.2 times the squared difference between adjacent offsets and the requested height corrections. Each requested correction is clipped at two L2 voxels. Setting the row weight to zero removes only this correction. Angle smoothing across rows remains in both variants.

## Development record

See [all trials](development.csv). Each row reports 38,400 growth positions. Each patch fails when more than 160 of its 1,600 reference positions are uncovered or distant by the earlier benchmark definition. A better or worse patch has fewer or more such positions than the original adaptive CT pilot. Development used a local NumPy and SciPy point-to-triangle implementation with the same reference normals, lateral threshold and default spacing convention as the public benchmark. Keep official benchmark scores distinct from this selection log.

We inspected CT profiles on the known edges, then tried 21 distinct parameter combinations in three rounds with two baseline comparisons. One duplicate setting in round two, principal2d with smoothing 2.2 and weight 0.4, exactly repeated the earlier counts and appears once. The original fixed wide principal mode is the existing edge marcher forced to use its fourth mode. It retains its own original row relaxation. In the new variants, smoothing is the Gaussian sigma in half-rate tensor grid cells after the initial 0.8-voxel L3 derivative, 1-voxel pooling and decimation by two. Weight controls the adjacent-row penalty. Angles are smoothed with sigma 0.6 rows.

For the following definitions, F, R and N denote forward, row and normal. Pairs such as FN name pooled gradient products.

- Regression sets the target angle to atan2(−FN, NN+1).
- Principal2d uses half of atan2(−2FN, NN+1−FF).
- Both use the cross term of the gradient tensor between the row direction and updated local normal, negated and divided by the normal quadratic form plus 2, for the slope.
- Principal3d uses the leading unit eigenvector v in the F,R,N frame. The target angle is atan2(−vF, vN) modulo π. With u the projection of v onto the updated local normal, the slope is −u vR/(u²+0.001).
- Regularized3d adds 0.08 times the tensor trace to NN before the same eigenvector calculation.

The choice was exploratory. We selected principal3d with smoothing 3.5 and weight 1.2 because it tied for the fewest failed patches, improved 20 of 24 and had 2,951 combined errors. Principal2d with smoothing 2.2 and weight 1.2 had 2,877 errors but seven failures and six regressions. The selected method still made four patches worse. In particular, graph_5500_008 went from 23 to 382 errors and crossed the failure threshold. Offset removal in the selected configuration yielded 3,839 errors and nine failures. Geometry relative to these public graph references does not establish physical sheet identity or transfer to another scan.
