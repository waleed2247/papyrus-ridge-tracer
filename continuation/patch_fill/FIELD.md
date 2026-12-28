# Existing gaps in eleven public surfaces

[Download the Paris CT comparison](https://raw.githubusercontent.com/waleed2247/papyrus-ridge-tracer/main/continuation/patch_fill/real-gap.html) · [All 974 components](natural-components.csv) · [Run Studio](README.md#surface-studio)

**One proposal, eleven refusals, zero independently confirmed repairs.** We searched the original TIFXYZ coordinates without deleting any points. A missing grid coordinate may reflect a processing decision, a mask boundary or a real discontinuity. Neither physical damage nor a need for repair follows from absence alone.

| First applicable outcome | Paris 4, ten segments | PHerc. 1667, one segment |
|---|---:|---:|
| Touches the grid edge | 10 | 10 |
| Bounding box exceeds 7 rows or columns | 0 | 642 |
| Cannot centre an 11 × 11 window near an edge | 0 | 0 |
| A second gap enters that window | 0 | 300 |
| Isolated but spacing fails | 0 | 11 |
| Proposal available for inspection | 1 | 0 |

This exploratory census includes fitting segments. It is separate from the frozen test of whole 7 × 7 replacements. The masked benchmark pass rate cannot be assigned to this new mode. These surfaces do not represent all scrolls or all unwrapper edits.

## Paris 4, segment 20231022170901

The missing point at zero-based row 206, column 1196 is in scan 20230205180739. All 120 measured vertices in the window stayed fixed. Completed edge lengths span 155.67–163.08 µm with median 159.31 µm. The missing coordinate has no ground truth. Download the HTML and open locally. The box marks the point and its joins within a 27 × 27 neighbourhood. Follow the raw XY band across all three planes before enabling overlays. Input absence is treated as zero in the difference panel, so a bright difference is expected regardless of correctness. A continuing surface on one view cannot establish writing-face alignment.

## Why all eleven 1667 proposals failed

Every one of the eleven windows had a pair of **existing** edge lengths whose ratio exceeded three. The original check requires all edges between 0.5 and 1.5 times the same median, so no fill preserving the known vertices can pass. For example, row 564, column 3111 has 14 missing points and intact edges ranging from 1.87 to 1,501.80 µm. Inspect the original segmentation over a larger area. Do not override the check by automatically switching to full replacement.

## Reproduce

Run from this directory with the [Studio dependencies](README.md#surface-studio). Use two new directories.

```sh
python fetch.py data
python natural.py data census
python test_studio.py
```

Compare census/components.csv with [the published rows](natural-components.csv), and census/paris-window.json with [the demo input](paris-window.json). Input hashes are checked before scanning. Float arithmetic can vary by platform. Component IDs are per segment. The centre is the lower index of the two middle indices for an even extent. The detector uses eight-connected triplets of −1. Other missing points inside the centred window disqualify the site. The proposal hash covers the entire 11 × 11 × 3 little-endian float32 array in row-major order.

For a single component, Ridge first estimates the full interior from the two rings. A least-squares correction minimizes squared second differences of the residual, including mixed derivatives, subject to the measured coordinates. Only missing points are written. The same grid checks apply as for whole replacement. Use `--gaps-only` instead of `--replace` with the [proposal CLI](README.md#try-a-proposal), without a guide. The CT preview still requires human verification before copying. The software test uses a synthetic grid and a stub viewer. It does not evaluate sheet accuracy.

## Independent field reports wanted

[Report a public case](https://github.com/waleed2247/papyrus-ridge-tracer/issues/new?title=Surface%20field%20report). Choose a site you already intended to repair **before** seeing a suggestion. Include rejected and unsupported cases. If sharing is permitted, report the scroll, segment, scan, zero-based row and column, mode, CT judgement at the joins and writing face, outcome (accepted, revised, rejected or blocked), time including inspection and rework, and what you would normally do. Record usual-workflow time only if observed. Keep unpublished surfaces, private data and protected regions out of public reports. No acceptance is expected.

[Data credits and licences](README.md#credit) apply to the cropped coordinates, screenshot and CT viewer. The source scans and meshes belong to their respective contributors.
