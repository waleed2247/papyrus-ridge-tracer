# How many guides does a surface extension need?

A researcher has time to check a few places where CT fits disagree. Where should they place a point? Can one mark choose a better surface, without manually redrawing the extension?

**The primary test failed.** On 43 new PHerc. 332 windows, our planned three-voxel margin cut failures from 15 to 13 with 21 simulated requests, but lost 0.20 mm² of connected reference area. The simpler, prespecified nearest-surface alternative gained 1.72 mm² and cut failures to 11. Guiding all 43 with that alternative still gave 0.90 mm² more and one fewer failure. We have **no evidence yet of actual human time saved**.

[Run the offline reader](#try-a-human-reading) · [Selection and decision plan](PLAN.md) · [43 new cases](new43.csv) · [98 earlier cases](prior98.csv) · [All comparisons](summary.csv) · [CT examples and solver](../README.md)

![Connected reference area and failures at every request budget, including the failed primary and the nearest-surface alternative](area43.svg)

## What changed with a fixed budget?

The guide here is an exact reference coordinate. Every requested point costs one, even if all three answers coincide or the original surface stays selected. An error is a position too far from the reference or left uncovered. Larger area and fewer errors and failures are better.

| Selection | Requests | Connected mm² | Errors | Failed / 43 | Area up / down vs no guide |
|---|---:|---:|---:|---:|---:|
| Fixed wide | 0 | 115.90 | 7,070 | 15 | 0 / 0 |
| Ranked, margin **primary** | 21 | 115.70 | 7,279 | 13 | 4 / 4 |
| Margin everywhere | 43 | 115.83 | 7,235 | 13 | 6 / 5 |
| Peak separation, nearest | 21 | 116.20 | 7,113 | 14 | 10 / 4 |
| Uniform random, nearest, expectation | 21 | 117.18 | 6,642.2 | 12.56 | 9.77 / 3.91 |
| Ranked, nearest **secondary** | 21 | 117.62 | 6,534 | 11 | 11 / 5 |
| Nearest everywhere | 43 | 118.52 | 6,194 | 10 | 20 / 8 |

At 21 requests, nearest changed 16 meshes. Five lost area, 11 gained and the remaining 27 tied. Four failing cases passed, and no passing case failed. This recovered **66% of the extra area and four of the five rescues** available from asking for all 43. That comparison spends 22 fewer requests. It does not preserve all of the gain.

The ranking's advantage over random selection was only 0.44 mm². Even a uniform subset of 21 has a 15.8% chance of including at least four of the five rescues, conditional on this set of exact-guide outcomes. This is the hypergeometric tail for five successes in a population of 43, sampling 21 without replacement. It is descriptive and says nothing about new scrolls. The larger gain over no guides combines the effects of requesting points and ranking them.

| Ranked requests | Margin mm² / failures | Nearest mm² / failures |
|---:|---:|---:|
| 10 | 115.48 / 13 | 116.79 / 12 |
| 21 | 115.70 / 13 | 117.62 / 11 |
| 32 | 115.83 / 13 | 118.64 / 10 |
| 43 | 115.83 / 13 | 118.52 / 10 |

Moving every simulated guide by −3 or +3 L2 voxels along its reference normal gave 117.18 / 12 and 118.53 / 11 for nearest at 21. Real misunderstandings at a contact can be much larger. The 74 earlier comparison windows gave 194.00 / 36 without guidance, 196.80 / 34 at 37 nearest requests and 195.76 / 33 at 74. Those were already studied. The other 24 development windows stay separate in the tables. There is no pooled win rate.

## What was frozen?

- [Plan, inputs and ranking code](https://github.com/waleed2247/papyrus-ridge-tracer/commit/ce7ea63c36d1deb0ad5a6f8c965304b713e85773) preceded the fits. [Forecast hashes, ranked queue and scoring code](https://github.com/waleed2247/papyrus-ridge-tracer/commit/5526220d00b2f87134b1482982a872cb307f6594) preceded the new scores. Selection used graph geometry and CT availability. The first 900 source IDs yielded 157 eligible unused meshes after exclusions. We retained 43 different sources with sampled vertices separated by at least two grid steps from all earlier windows and one another. These are related automatic meshes in the same region of one scroll.
- The solver sees the 40 × 40 seed and CT. Each of three fits extends 40 columns. The [refusal log](fits43.csv) includes two pilot, three wide and three joint refusals over six cases. The planned fallback used the first complete fit in pilot, wide, joint order. No case was dropped.
- [Ranking](policy.py) uses only the overall and local disagreement between wide and joint CT. The peak comparator uses the largest vertex separation among all three pairs. A guide chooses the fit with the closest extension triangle among wide, joint and pilot. The primary rule requires a reduction over wide strictly greater than three L2 voxels. The secondary rule uses the closest fit with ties in that stated order. Neither deforms a mesh.
- The [scorer](evaluate.py) excludes rows 15–25 and columns 64–74 at their intersection on every 40 × 80 grid. This is the 11 × 11 block around the simulated point at row 20, column 69. All indices start at zero. Of 1,479 remaining growth positions, at least 148 uncovered or distant positions constitute a failure. The [upstream tolerance](../README.md#what-was-measured) is unchanged.
- [Area](area.py) sums reference triangles from the 1,377 eligible quads per case. All four corners must pass and quads must connect by shared edges to the first new column. The denominator over 43 windows is 132.98 mm². This measures agreement with the reference. It cannot establish physical sheet identity, legibility, unique papyrus area, continuous large-scale unwrapping or superiority over a production method. An automatic mesh may itself change sheets.
- These cases are separate from ScrollGT fibre scoring, the earlier warning studies and the blind PHerc. 139 contact trial. A second local numerical implementation checked all 129 new surface scores, 258 guide choices and 792 rows of request curves. External verification is still welcome.

## Check the tables without downloading CT

From this directory, use Python 3.12 and NumPy. All destinations should be new.

```sh
D=$(mktemp -d)
python compare.py "$D/tables"
cmp summary.csv "$D/tables/summary.csv"
python plot.py "$D/tables/curves43.csv" "$D/area43.svg"
cmp area43.svg "$D/area43.svg"
```

The tables give exact uniform-order expectations for additive metrics. Simulated seconds and abstentions are zero placeholders. The script prints the original pass conditions for every setting. Only the 43-window center result with the margin determines the primary result.

## Rebuild from public inputs

Follow [the 98-case replay](../REPLAY.md#all-98-cases) in the parent directory through creation of the original predictions in `$W/out`. Keep the same environment, cache, solver revision and working directory variable. The selection uses the entire pinned graph cache from the preparation step. Then run the following from `continuation/joint/effort`.

```sh
python -m unittest test_policy test_reader test_human
python fresh.py "$W"
cmp fresh.csv "$W/f/manifest.csv"
python fit.py "$W" "$W/fits" --jobs 1
cmp fits43.csv "$W/fits/predictions.csv"
python policy.py "$W/fits" "$W/ranks.csv" --cohort new
cmp queue43.csv "$W/ranks.csv"
python evaluate.py "$W" "$W/fits" "$W/new43.csv" --new
python evaluate.py "$W" "$W/out" "$W/prior98.csv"
cmp new43.csv "$W/new43.csv"
cmp prior98.csv "$W/prior98.csv"
```

## Try a human reading

This is a prospective test of **human guide placement on already scored cases**. It is possible to know the answers from public files. Ask a reader who has not examined the targets to use only the shuffled offline reader. Do not show the queue, case scores or surface proposals beforehand. Log any prior familiarity. Preserve ambiguity and incomplete responses. Keep each person's CSV separate and private unless they agree to share it.

```sh
python reader.py "$W" "$W/reader.html" $(seq -f 'fresh_%03g' 0 42) --pred "$W/fits" --session 1
```

Use a Pillow build with WebP support to generate the reader. Open the local HTML in a browser. Each case shows a seed and five oblique CT slices. Trace the same sheet by eye from the turquoise endpoint. Click its middle in the gold band on the central slice, or choose **Ambiguous**. A valid click locks immediately. Blue pixels have no data and cannot receive marks. One target band is partly masked. Download the CSV before closing. Each download includes all prior answers. No data are sent by the page.

The timer measures elapsed wall time from image display to response, including interruptions and excluding navigation and loading. It cannot measure the full cost of repairing or accepting a mesh. Partial sessions are useful for testing the interface. They receive no cohort score. Run the command below with the latest download, or pass several disjoint CSVs from the same reader. Repeated IDs, unknown cases and marks off the available central arc are rejected.

```sh
python human.py "$W" "$W/fits" "$W/reading" /path/to/pherc332-marks.csv
```

**Prospective comparison.** Use the previously frozen priority at 21 requests and nearest as the lead human analysis, chosen after the simulation. The three-voxel margin stays in the report. For each complete 43-case session compare the same decisions at 0, 21 and 43 requests. Keep wide for abstentions and unrequested cases. Charge abstentions their full recorded time. Report area, failures, errors, regressions, abstentions, requests and elapsed seconds, including peak and uniform-order controls. For a positive result require more area than zero guides, at least as much as all 43, no more failures than either, and less recorded time than all 43. Report individual sessions, including failures. Never select the best reader.

This replays a subset of the same reading, so it cannot prove end-to-end labor savings. A human mark is about 1.4 mm from the seed and can fall outside the fixed simulated exclusion block. The real mark is placed without reference geometry. To measure actual work saved we still need operators to edit matched cases, record corrections and time, and have the resulting surfaces independently judged.

Append `--export 21` or `--export 43` to the command with a fresh output directory to write all 43 selected TIFXYZ meshes and a manifest, using nearest. This requires responses for every requested ID. Mesh selection and export use no target scores. A complete session also triggers a separate report from the published score table. **Coordinates are PHerc. 332 scan 20251211183505 at level 2, 9.596 µm per voxel**, with nominal 47.46 µm grid spacing. Check the [format and limitations](../REPLAY.md#use-your-own-checked-strip) before using them.

[Data, image terms and credits](../REPLAY.md#attribution) · [MIT code](../../../LICENSE). Developed with OpenAI Codex.
