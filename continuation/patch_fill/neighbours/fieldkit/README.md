# PHerc. 139 · Review with spiral-fit-repair

Use these tools after generating a surface, before deciding to redraw it. They read Abd Elilah’s [v1.3 starting pack](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/releases/download/v1.3/PHerc0139_start_w068-w072_z00900-10700.zip). You can review a point, mark the band you would follow in CT, and give those XYZ coordinates back to the developer. No code in this workflow writes a surface. A point collection is a set of bookmarks.

## One short trial

Open [place 290](../results/PHerc139-290.json) in a disposable copy of the matching project using your normal point-collection workflow. The JSON follows the example files in the pack. We checked the structure and coordinates. Import in VC3D itself still needs testing. The [ten-site file](../results/PHerc139-endpoints.json) includes 290, so choose one file.

Use PHerc. 139, volume `20260102150214`, level 0, scale factor 1. Go to w071, row 307, and trace the band over several slices from the two ends toward column 1948. Report whether you can follow a continuous sheet, the turns differ, there is a tear or you cannot tell. If a line departs, give the first column and a slice. The centre is a suspect mesh point. Do not use it to identify the correct sheet in advance.

| Mesh grid | Native X | Native Y | Native Z |
|---|---:|---:|---:|
| Left, col 1944 | 7606.125 | 16159.375 | 7483.25 |
| Centre, col 1948 | 7584.5 | 16083.5 | 7477 |
| Right, col 1954 | 7557 | 15968.375 | 7468.375 |

The original marker at (7585, 16077, 7488) locates the nearby vertex. The exact centre above differs by 30.68 µm. Grid columns do not correspond directly to scanner X, and this mesh row crosses several Z slices. No same-sheet claim has been made. The example was chosen after seeing the geometry because the ends are close together.

## Coverage and evidence

- We matched [197 place IDs](../MARKERS.md) and kept reasons for all 93 exclusions. All 104 eligible windows stayed on hold. [Larger square boundaries](../ANCHORS.md) found no additional supported rims.
- A separate [endpoint search](../ENDPOINTS.md) nominated ten cases with two short strips worth inspecting, 42 with only one and 52 with neither. All 20 proposed endpoint coordinates were reproduced using full neighbouring meshes. The ten interiors are unresolved.
- [Source locations](../results/locations.csv) · [All decisions](../results/decisions.csv) · [Warning counts](../results/coverage.csv) · [Rim search](../results/anchors.csv) · [Endpoint table](../results/spans.csv)
- The upstream [flat mesh triangulation](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/17ec34771d0240a442ec66f35553ed5acb1309a4/spiralrepair/flatten.py#L82-L98) joins top right to bottom left. The host profile now uses that split for geometry too. It changed some [clearances and support counts](../results/host.csv) on the earlier six examples. All six decisions stayed on hold, and all preview coordinates were identical. The previous profile remains available for replay.
- The six known examples, the 104 diagnostics and any cases selected from them are development data. They do not estimate performance on other sites. No operator has yet demonstrated time savings or accepted a machine correction through this interface.

## Try the host API

From the repository root, use Python 3.12, NumPy and Pillow. We tested NumPy 2.3.5 and Pillow 13.0.0. Keep the original `support.tif`, `others_agree.tif`, marker CSV and JSON. An ordinary export without the sidecars is unsupported. Only the five original winding folders are recognised, with the three inner windings eligible as targets.

```python
from pathlib import Path
from continuation.patch_fill.neighbours.session import SiteSession
from continuation.patch_fill.neighbours.markers import locate

pack = Path("/path/to/PHerc0139_start_w068-w072_z00900-10700")
markers = {m.place: m for m in locate(pack)}
with SiteSession(pack / "segments") as session:
    view = markers[290].inspect(session)
    print(view.report["decision"], view.report["reasons"])
    if "ridge" in view.previews:
        layer = session.overlay(view, "ridge", diagnostic=True)
        print(layer.rc.shape, layer.before.shape, layer.preview.shape)
```

Use one session per worker. Reuse it for nearby points on the same winding. To use an independently nominated coordinate call `session.inspect(71,307,1948,host_diagonal=True)`. Set `tear=True` on either inspection call for a known cut. The overlay API returns detached, read-only arrays for a temporary drawing layer only. Both absolute indices in `rc` are zero based, row first. `before` and `preview` are XYZ voxels. Discard on any source change, case change or stale-view error. Only request diagnostic overlays when the user explicitly wants to inspect a rejected alternative.

## Build a new review

Prepare a [native XY crop manifest](LOCAL_CT.md). Pick a physical target and intended sheet from independent context before generating any overlays. Keep the output outside both input folders. Use the plate shown here as a development example only.

```sh
PACK=/path/to/PHerc0139_start_w068-w072_z00900-10700
export OPENBLAS_NUM_THREADS=1
python -m continuation.patch_fill.neighbours.fieldkit new "$PACK" /path/to/cuts/manifest.json --place 290 --out review-290
```

The new folder contains three files.

1. **trace-only.html** contains CT with no candidate vertices or contours. For a prospective check send only this page and independent target context first. Do not show the proposed endpoints to a reviewer meant to work independently. A mark can encode the intended band. If the band cannot be identified, choose Unclear.
2. **comparison.html** shows the original and native diagnostic redraws on the same pixels. Release this page after recording the first response. The reviewer can mark failures, select a preference, report assistance and enter review time. A declared tear suppresses the redraws.
3. **case.json** records the input files, held decision or review suggestion, metrics and identifiers. Keep it with the organiser.

`--center TURN ROW COLUMN` replaces `--place` for a new native site. Use `--tear` to block all redraws. For cases unrelated to the existing studies, keep all eligible consecutive nominations and record skips. Use different reviewers and independent physical regions to evaluate benefit. The interface cannot certify blinding, provenance or reviewer independence.

## Receive a review

Use **Save review** to download JSON, including partial answers. **Resume** reloads it into the same page. There is no upload, remote storage or automatic recovery after closing. The JSON includes free-text notes and view history. Check content before sharing. The recorded views indicate what was displayed and cannot prove attention.

```sh
python -m continuation.patch_fill.neighbours.fieldkit read review-290/comparison.html trace-response.json --trace --out marks-before
python -m continuation.patch_fill.neighbours.fieldkit read review-290/comparison.html comparison-response.json --out marks-after
```

Always supply the matching full comparison HTML as the first argument, even for the trace step. The checker validates the case set, available options, frame indices, pixel bounds and XYZ mapping. It rejects a different study, duplicate pins or altered coordinates. Keep the original JSON for the reviewer's notes. Empty submissions are recorded as unanswered. No automatic score or approval is assigned.

- `cases.csv` and `summary.json` cover every case. `marks.csv` gives plane hashes, pixels, native XYZ and nearest distances to finite contour segments within that plane, in µm. A short distance to a different visible turn is possible. These exploratory measurements cannot prove identity or 3D accuracy.
- `review-points.json` appears only when pins exist. Its structure follows the source pack’s VC3D point collections. Use it as a new, temporary layer. Never mix a reviewer’s marks with production controls.
- In the portable example, `Ridge-CT-Desk.html` is the full comparison page. It opens at site 4, Z 40736. All six examples were previously seen. The sampled-peak control targets the largest archived 11 × 11 Ridge displacement. The native maximum may be elsewhere. Vertical cuts are resampled. Use the full scan to confirm.

## Reproduce

```sh
RIDGE_START_PACK="$PACK" python -m unittest discover -s continuation/patch_fill/neighbours -t .
python -m continuation.patch_fill.neighbours.bookmarks --place 290 > check-290.json
python -m continuation.patch_fill.neighbours.verify_pairs "$PACK" continuation/patch_fill/neighbours/results/spans.csv
python -m continuation.patch_fill.neighbours.test_session reference "$PACK/segments" --host-diagonal
python -m continuation.patch_fill.neighbours.test_session session "$PACK/segments" --host-diagonal
```

Measured on one Linux AMD EPYC 9V74 worker using one OpenBLAS thread. The six-site host-profile run took 14.76 seconds without caching and 12.31 seconds in a new session. The second pass took 14.96 seconds and 0.61 seconds respectively. [All four fingerprints](../results/timing.jsonl) matched. These are individual timings with uncontrolled filesystem caching, excluding installation, CT, overlays, rendering and operator time. Each query rechecks source file hashes.

For the archived six-site replay use the [original geometry instructions](../README.md#run-locally). Regenerate the [host sensitivity table](../results/host.csv) with `python -m continuation.patch_fill.neighbours.host_check "$PACK/segments" local-six/report.json`. The optional `fieldkit archive` subcommand takes the previous six-site CT viewer and its matched native diagnostics. The portable edition can verify every section directly without that older file.

Waleed, AI-assisted development and evaluation. Thanks to Abd Elilah for spiral-fit-repair. Scans from G. Angelotti et al., [Vesuvius Challenge](https://scrollprize.org/data#how-to-cite). [MIT code](../../../../LICENSE) · [CC BY-NC 4.0 data derivatives](https://creativecommons.org/licenses/by-nc/4.0/).
