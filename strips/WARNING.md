# Should we discard a patch when the fiber and CT fits disagree?

**Keep both fits for inspection. A blanket return to CT lost most of the improvement with base CT and increased competitor hits beyond CT alone with wide CT.** This retrospective comparison uses the same 97 directional [Scroll 5 trials](PATCHES.md) in two cubes, including 15 without usable paths. Each estimator has 3,815,196 assessable sites. The tasks share image regions and fitted reference surfaces. Competitor hits are proxies for possible sheet errors.

| CT estimator | Flags | CT hits | Ridge hits | Fallback hits | Mean absolute Y error, CT / Ridge / fallback |
|---|---:|---:|---:|---:|---:|
| Base | 71 | 42.290% | 39.188% | 42.262% | 13.92 / 12.93 / 13.91 |
| Wide | 56 | 22.686% | 21.827% | 22.831% | 6.68 / 6.54 / 6.69 |

We applied one rule without searching thresholds. Starting after the 24 given rows, flag the first rectangle of **8 consecutive outward rows and 3 adjacent columns** with an absolute depth gap of at least **6 voxels at every site** between CT alone and Ridge guidance. Use the same columns throughout. A flag replaces the entire Ridge fit with CT alone, including earlier rows. Otherwise retain Ridge. Only the paired predictions and marching convention enter the flag.

## What the rule sacrifices

Each cell gives tasks / total net hits / largest single-task change in hits. A harm means more hits with Ridge than CT on that task. A win means fewer. We take the absolute change *after* summing within a task. Opposing local changes can cancel.

| CT | Harm avoided | Harm missed | Win lost | Win kept | Ties (flagged) |
|---|---:|---:|---:|---:|---:|
| Base | 10 / 6,938 / 1,841 | 2 / 929 / 768 | 58 / 124,210 / 7,571 | 8 / 1,980 / 524 | 19 (3) |
| Wide | 21 / 13,900 / 2,367 | 10 / 6,561 / 1,589 | 33 / 52,204 / 5,282 | 9 / 1,028 / 247 | 24 (2) |

[Per-task data](warning_cases.csv) also count sites hit only with Ridge (`extra_sites`) or only with CT (`saved_sites`). [Summaries by cube and direction](warning_results.csv) include sustained hit columns and endpoint error.

## Retrospective timing

Compare the first flag completion row with the first completed run of eight Ridge-only hits in any one column, anywhere in the patch. The two events can occur in different columns, even on a net win. Positive lag means the flag came later. All indices start at zero and include the seed rows.

| CT | Tasks with such a run | Both events | Flag earlier / tied / later | Median lag in paired tasks |
|---|---:|---:|---:|---:|
| Base | 64 | 58 | 42 / 0 / 16 | −34 rows |
| Wide | 51 | 40 | 23 / 0 / 17 | −5 rows |

These are spatial offsets on completed maps. The image filters and precomputed paths can use information ahead of the current row. This analysis cannot establish online warning time or the effect of switching trackers mid-patch.

## Reproduce

Generate both saved-map directories as in [the wide comparison](WIDE_FIGURE.md). From the repository root, choose an unused output directory. The script checks all four methods against the corresponding published score rows before reporting the policy.

```sh
python strips/test_fiber_warning.py
python strips/warning_study.py ../patch-runs ../wide-runs ../warning-runs
diff -u strips/warning_results.csv ../warning-runs/warning_results.csv
diff -u strips/warning_cases.csv ../warning-runs/warning_cases.csv
```
