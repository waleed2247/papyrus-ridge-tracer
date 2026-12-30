# Can a larger rim rescue a held patch?

On the [same 104 PHerc. 139 marker centres](MARKERS.md), enlarging a centred square from 31 × 31 through 91 × 91 points **added zero supported target rims**. This is a development test of enclosing evidence, with no proposed edit.

| Result under the [prewritten rule](ANCHOR_PLAN.md) | Centres |
|---|---:|
| First target rim at radius 15 | 1 |
| First target rim at radius 18 through 45, step 3 | 0 |
| No supported target rim in range | 103 |
| First eligible target rim also meets both neighbouring checks | 0 |

Only place 4020 on w071, row 2070, column 925 qualified on the target. Its 432 fixed points all had opposing neighbours and at least 36.77 µm of clearance. However, at 261 positions the nearest face on w072 lacked reliable support. Geometry can look plausible when important evidence is absent.

The search checked 1,078 complete windows. Some larger windows contain missing coordinates. We never used a larger window as input to the fixed Ridge solver. These findings apply to the tested centred squares, their fixed four-point rims and the existing evidence rule. They do not settle whether other shapes or short trace endpoints could help.

From the package or repository root, set PACK to the original unpacked v1.3 starting pack. Use the same environment as the marker locator.

```sh
python -m continuation.patch_fill.neighbours.anchors "$PACK" > anchors.csv
python -m unittest continuation.patch_fill.neighbours.test_anchors
```

Each row retains the original place ID. A numeric weak_r column counts unsupported target vertices on that radius’s rim. The values edge and incomplete record unavailable full windows. Blank means untested or inapplicable. Only the first supported target rim receives a neighbouring-mesh query. Both adjacent meshes are used in full with the host diagonal. Weak, unbracketed and below-30 µm counts may overlap. The any_failure column counts their union.

Vesuvius Challenge, G. Angelotti et al. Mesh and marker derivatives from Abd Elilah’s spiral-fit-repair under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). AI-assisted development and analysis by Waleed. Code under the repository MIT licence.
