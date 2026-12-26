# Does a larger input window prevent early stops?

Three out of five transport runs ended some rows before the final column. The other two were already complete. Counts include every missing position. The original public CT crop covers a straight extrapolation of the starting edge with a margin. A bending sheet can exceed that margin.

For this follow-up only, take the seed-derived normal and select its largest absolute component in ZYX order. Increase the extent by one 128-voxel level-two chunk on each side of that axis. Keep the other two bounds fixed, preserve sampling phase and use the same transport code. Keep all five original cases, all sites and the same reference scorer. Compare valid output nodes, connected reference area, score and failures against transport on the original crop. Higher completion alone does not establish better tracking. For a net benefit require more connected area, higher mean score and no increase in the number of failed cases. Report individual losses.

This rule follows inspection of the original transport runs. It is a sensitivity study on the same data. No comparison changes the original five-case test. The [extra inventory](extra.json) includes 104 additional 2 MiB CT chunks and can be derived from the starting strips and existing manifest alone.
