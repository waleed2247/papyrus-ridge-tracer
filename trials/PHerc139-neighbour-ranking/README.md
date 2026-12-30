# Can neighbouring turns help find errors on PHerc. 139?

**Papyrus Ridge • 30 December 2026 • Retrospective study**

**Credit.** AndreasHad04 created the VOLUTA 1.2 meshes, located and published the defects, tested the neighbouring-turn idea, and described the 4,000-window comparison used here. Waleed (@waleed2247) proposed using changes in the two adjacent clearances and carried out this separate implementation and analysis with Codex. Andreas reported that about half of 27 locations ranked in the highest 11% on their own turns. The choices, results and interpretation below belong to this replay.

**15 of 27 known defects ranked in the highest 11% of eligible windows on their own turns.** The most useful distinction for an unwrapper was whether the defect already had a nearby mark. Fourteen of 22 marked defects reached that cutoff. Only one of the five unmarked defects did.

The score could help choose where to inspect a mesh. A strong response can also arise at a real tear. No surfaces were changed, no new defect was established and no added text recovery was measured.

[Open the interactive results](PHerc139-Neighbour-Ranking.html) locally after downloading. The table includes misses and the excluded location.

## Which cases were eligible?

We used the [public defect list](https://github.com/AndreasHad04/pherc139-unrolled/blob/6e15b439022713a8629c8861170540dab69c42a0/by_lot.csv) and the [source notes](https://github.com/AndreasHad04/pherc139-unrolled/blob/6e15b439022713a8629c8861170540dab69c42a0/NOTES.md) for native PHerc. 139 scan 20250728140407, 9.362 µm per voxel. Twenty-eight of 43 records have `in_this_version=yes`. The source list represents a set of previously inspected regions.

The sole unscorable location was data row 19, window 7, **t109 at ZYX (17480, 4024, 2123)**. The nearest surviving outer t110 face was 3.024 mm from the pin. All 31 available target vertices in the local footprint lacked outer coverage within 500 µm. The other t109 event in window 2 was scored. We did not assign the excluded case a zero. This is a gap in local mesh support and does not establish physical loss.

The remaining 27 locations comprise 23 jumps and four shortened folds across 26 turns in 13 original inspection windows. Several cases can share the same local damage. The count is descriptive. It does not support an independent-trials statistical test.

## Result at the collaborator’s cutoff

| Published group | In top 11% | Eligible |
|---|---:|---:|
| All | 15 | 27 |
| Jump | 14 | 23 |
| Fold cut short | 1 | 4 |
| Mark nearby | 14 | 22 |
| No mark nearby | 1 | 5 |

The last two rows partition the same 27 events as the two defect types. “Marked” is the published CSV flag. A local mark is a caution about the surface, not a diagnosis. The one unmarked hit was **t110 at ZYX (13392, 1602, 4425)**, already on the published list. It ranked in the top 7.22%. Its strongest edge was at mesh row 742, columns 586–587. The published pin maps to row 741, column 588. A high score nearby does not pinpoint the faulty edge.

| Fraction of highest-ranked windows examined | Known locations inside cutoff |
|---|---:|
| 1% | 1 / 27 |
| 5% | 9 / 27 |
| 10% | 15 / 27 |
| 11% | 15 / 27 |
| 20% | 19 / 27 |

10 of the 13 contributing inspection windows contained at least one hit at 11%. Giving each of these windows equal weight produces a mean within-window capture fraction of 58.2%. Excluding the familiar t064 jump leaves 15/26. The comparison windows overlap and have no exhaustive labels. Neither false-positive rate, precision nor minutes saved can be inferred from the 11% cutoff.

## Why high scores still need CT review

The two clearances can change in opposite directions when a path moves towards a neighbouring turn. A fold, real break, incomplete neighbour or distorted mesh can produce a similar change.

| Known t064 example | Peak change | Upper-tail rank |
|---|---:|---:|
| P78T64, assessed as a tear with same-sheet landing | 138.11 µm | 9.07% |
| Published sheet jump at ZYX (2382, 2115, 4189) | 76.73 µm | 39.57% |
| Earlier comparison at row 86, column 504 | 28.89 µm | 88.88% |

The tear outranked the jump. P78T64 was checked at two neighbouring centres with the same peak and counts as one example. The original jump is part of the 27. The tear and comparison point are development checks outside the 27. The tear interpretation is an assessment by AndreasHad04.

A separate diagnostic used all 15 locations in [by_lot_search.csv](https://github.com/AndreasHad04/pherc139-unrolled/blob/6e15b439022713a8629c8861170540dab69c42a0/by_lot_search.csv). Two other searches had already selected these sites from the same inspection windows. Neither of the two locations called a jump in both readings made the top 11%. Of six with one jump or shortened-fold reading, one made it. Of seven with neither reading reporting those defects, two made it. All three hits had at least one assessment of a passage across air on the same sheet. The two readings are not independent ground truth. These selected locations cannot estimate population accuracy and were never pooled with the 27.

## Calculation

1. Snap each pin to the nearest valid vertex of its stated turn. For this replay, use Euclidean point-to-triangle distances in native XYZ, skipping missing and zero-area triangles. Use top-left to bottom-right diagonals and a maximum search distance of 500 µm to each adjacent turn. All nonzero marks are eligible for measurement.
2. At each supported vertex form the gap difference, distance to t−1 minus distance to t+1. Compute its absolute change across one column. Take the largest change over left endpoints within ±2 rows and ±3 columns. The right endpoint can reach column +4. At least one pair must have support on both sides. An incomplete centre alone need not invalidate the whole search area.
3. Compare the peak with 4,000 random windows scored identically on the same turn. Require an in-bounds search rectangle and a valid central target vertex. Draw with replacement from eligible centres, sharing one draw per turn. Count ties against the pin. The upper-tail fraction is (1 + number of comparison peaks at least as high) / 4,001. Smaller is higher priority. See [the fixed conventions](PROTOCOL.md) and [secondary checks](SECONDARY.md).
4. Check ranks against every eligible centre. The 26 turns contain **12,196,342** such centres. The median upper-tail rank was 8.67% with sampling and 9.49% with the full population. The same 15 passed both ways. The 1,000 simulated redraws also returned a count of 15 each. They measure random-window variation with the data held fixed. They are not new tests.

## Sensitivity to choices

| Convention | Top 11% |
|---|---:|
| Triangle distances, 4,000 same-turn comparisons | 15 / 27 |
| All eligible same-turn centres | 15 / 27 |
| Six edges fully contained in seven columns, 4,000 comparisons | 15 / 27 |
| Nearest vertices instead of triangles, 4,000 comparisons | 13 / 27 |
| Full population matched on nearby marks and usable-pair count bin | 12 / 27 |

The nearest-vertex calculation changes both the measured distance and eligibility. Twelve sites cross the cutoff under both distance definitions. For the matched analysis the bins were 1–17, 18–34 and 35 usable pairs. Mark proximity was recomputed within 150 µm of the snapped centre on the target mesh. This differs from the published flag at the original pin. Treat the result as a sensitivity analysis.

The original distance primitive, random draw, support rules and boundary conventions were not fully specified. Our results support the approximate magnitude of Andreas’s observation. We cannot assert exact agreement on the individual locations.

## How to use the result

Use the ranking to order optional CT checks. Keep original warning marks and independent checks of unmarked areas. Trace both sides of a suspected gap and verify which sheet each end belongs to. Do not shift a surface on this score alone.

The next meaningful comparison would give two reviewers the same time on previously unseen strips, one using existing marks and one using marks plus this ranking. Independently adjudicate unmarked errors located per hour, record tears incorrectly flagged for repair, and retain every unresolved site. Keep reviewers blind to each other's decisions.

## Reproduce

From the extracted folder on Linux use Python 3.12, g++ with C++17 support, curl and the versions in requirements.txt. Use an empty output path and either a clean cache or a local copy of the pinned VOLUTA source.

    python3 -m pip install -r requirements.txt
    bash replay.sh cache new-run

The script checks the public Git blobs, fetches missing inputs, builds local distance fields and checks the output against the included snapshot. Allow roughly 1 GB of working space. The source mesh folders remain unchanged. The Python reference check covers both distances on real windows and synthetic fixtures, plus brute-force checks of the peak search across all eligible centres.

- `replay/primary.csv` includes all 28 current rows, mapped vertices, peak edges, draw counts, eligible population sizes and ranks. `draw7` and `population7` are fractions. Row numbers count data rows from 1 without the header.
- `replay/known.csv`, `replay/followup.csv` and `replay/vertex.csv` keep the three checks separate. `replay/checks.json` records numerical checks.
- `replay/summary.json` reports all cutoffs. `src/pins.json` records the upstream revision, Git file hashes and sizes.

**Attribution and terms.** Source and derived observations from [VOLUTA 1.2, AndreasHad04](https://github.com/AndreasHad04/pherc139-unrolled/tree/6e15b439022713a8629c8861170540dab69c42a0) and PHerc. 139, Vesuvius Challenge / EduceLab, G. Angelotti et al. Derived rankings, tables and chart under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Papyrus Ridge replay code by Waleed, AI-assisted, MIT. The contributors to the source data did not certify this implementation.
