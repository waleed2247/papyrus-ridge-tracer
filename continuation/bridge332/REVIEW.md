# What a reviewer saw on PHerc. 332

**A strong visual preference can coexist with poor geometric accuracy.** We tested how our paired visualizations might reveal the tracer. The result prompted a single-trace editor and a timed pilot with an external reference for scoring.

## Internal image review

One reviewer associated with this project reviewed every exported pair in the offline [Sheetstack comparison](https://github.com/waleed2247/papyrus-ridge-tracer/tree/43390e6f6a277c2db782ea715b3262b79db3a7fc/continuation/bridge332). Each pair compares the raw, low-confidence geometry of Brilliant Nodes' Sheetstack against a Papyrus Ridge strip between the same two central points. The reviewer reports judging the scan images without consulting the assignment key. The release had already illustrated the first three sites with names. Each method appeared on the left exactly 76 times. Names were concealed in the viewer, but the visual styles were distinguishable.

| Choice | Sites |
|---|---:|
| Papyrus Ridge alone | 150 |
| Both acceptable | 2 |
| Sheetstack alone | 0 |
| Neither | 0 |
| Uncertain | 0 |

The reviewer recorded no possible face drift flags. This cannot rule out face errors. We matched all 152 distinct IDs to the original issued key and regenerated the assignment from the seed. The 14 refused sites from the initial set of 166 were never presented. This is a selected subset with known uncertainty in the comparison surface. The comparison does not represent the rest of Sheetstack.

The viewer recorded 1,080.82 seconds of visible time in total, median 3.34 seconds per site. 109 sites accumulated less than five seconds. Idle and revisit time can count. Slice visits were not logged. The task was preference selection. We did not measure editing time, distinct operators, verified recovered area or sheets corrected. Only aggregate data are public.

## Could display style identify the method?

We checked after seeing the preferences. A simple choice of the brighter flattened image would identify Papyrus Ridge in **148/152** pairs. Counting mesh segments in the three cuts would identify it in **152/152**. Segment count is available in the rendered data. It is a sign of differing mesh resolution, not a claim that a reviewer counted segments. These tests cannot tell us which visual cues drove the choices.

We therefore checked a different, already scored set of 153 public path windows. For the 113 exported central paths we measured mean CT intensity at the same longitudinal sample positions on each Papyrus path and its endpoint chord. **All 113 were brighter than their chords. Only 14 passed the complete 38 µm distance test.** Maximum error was lower than the chord on 74 of the 113. This post-hoc comparison uses the predictor's own section and a straight chord instead of Sheetstack. It cannot determine the accuracy of the 152 pairs. It explains why brightness alone is unsafe as an acceptance rule.

[Per-path cue check](cues.csv) · [Two-point results](manual.csv) · [Reproduction](REPLAY.md)

## Repeat the checks

After the full demo and benchmark in REPLAY.md, run the following in continuation/bridge332. An operator supplies their own completed response.

    python reviewcheck.py full/review response.csv local-summary.json
    python cuecheck.py predictions manual.csv check-cues.csv
    diff -u cues.csv check-cues.csv

The first command also accepts a kit with review.html at its root and key.csv in coordinator/. It refuses duplicate, incomplete and mismatched rows. The second test requires no operator responses.

## What changes in the next experiment

The [timed correction pilot](PILOT.md) shows a single line in CT. The operator edits it and the scoring script reconstructs the finished native XYZ path from logged actions, including undo and reset. Time includes failures. The reference is withheld during editing. Performance is assessed on separate stretches of the same assisted reference lines. An independent operator on the complementary assignment would allow both starts to be tried at each identical site.
