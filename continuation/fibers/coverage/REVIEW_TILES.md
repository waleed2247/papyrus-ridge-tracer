# Does low fiber support help choose where to look?

In this post hoc exercise, reviewing the lowest-support window at each growth distance put **55.07%** flagged target cells in the review area. Using the untraced presence field gave **50.51%**. Random review at the same distances gave **45.21%**. Each method reviewed 30,272 sites. These are expected rates over ties on the same public cases used for development.

| Target width | Eligible distance bands | Review sites | Share of eligible sites reviewed | Local trace support | Raw presence | Random |
|---|---:|---:|---:|---:|---:|---:|
| 40 | 45 | 2,880 | 20.00% | 10.02% | 8.97% | 4.88% |
| 80 | 40 | 2,560 | 10.00% | 34.34% | 31.90% | 26.51% |
| 160 | 200 | 12,800 | 5.00% | 49.00% | 44.44% | 40.11% |
| 320 | 188 | 12,032 | 2.62% | 76.71% | 70.87% | 64.27% |
| All 28 cases | 473 | 30,272 | 4.01% | 55.07% | 50.51% | 45.21% |
| 24 distinct proposals | 423 | 27,072 | 3.86% | 56.20% | 51.69% | 46.20% |

Of 808,000 target sites, 755,840 could compete for selection. We excluded 815 incomplete windows containing 52,160 sites and 51,746 benchmark flags. Twelve of 485 depth bands had no complete window. None had just one. Missing regions already deserve separate inspection. These results apply only to the remaining windows.

There were ties for lowest support in 318 of 473 bands and ties for lowest raw presence in 433. The local rule yielded more flagged cells than random in 21 cases, matched it in one, and yielded fewer in six. Against raw presence the corresponding counts were 17, three and eight. Cases reuse locations and adjacent cells are correlated. The percentages pool reviewed sites, giving greater weight to longer extensions.

On the [pictured w059 case](../../FIGURES.md), the five least-supported windows contained 93 of the 170 flagged cells at a cost of reviewing 320 of 1,600 sites. The raw presence rule did better here with 123 expected flags. A random choice at matched distances gave 34. This example was already known to be difficult.

## Review exercise

Divide each requested grid into disjoint 8 × 8 windows, about 0.38 × 0.38 mm at nominal spacing. Within each eight-column band of growth, retain only windows with a predicted position at every site. Skip bands with fewer than two complete windows.

Each method selects **one window per eligible band**. The locations compared are at the same range of distances from the approved edge.

- **Local trace support** selects the window with the fewest sites near a trace, using the six-voxel radius.
- **Raw presence** selects the window with the fewest sites above the same field threshold on the predicted surface, before tracing.
- **Random** selects uniformly among complete windows in the band.

Give tied minima equal probability. The tabulated counts are exact expectations over that choice, up to display rounding. The number of [wrong or uncovered target cells](EVALUATION.md) at the corresponding indices is measured after selection. A larger percentage means the operator would encounter more flagged cells for the same reviewed area. The exercise does not measure correction success or time saved.

## Reproduce

Run from this directory with the existing support map and [benchmark label](EVALUATION.md) folders. Set `MAPS` to the folder containing the per-case support NPZ files.

```sh
python test_review_tiles.py
python review_tiles.py "$MAPS" "$WORK/wrong" "$WORK/review_tiles.csv"
cmp review_tiles.csv "$WORK/review_tiles.csv"
```

The [case table](review_tiles.csv) records eligibility, ties and expected counts. For pooled percentages, sum each method’s expected counts before dividing by the sum of `review_cells`. For duplicate removal use the rows marked `unique_representative=1`, retaining the narrower approved band when proposal geometry repeats.
