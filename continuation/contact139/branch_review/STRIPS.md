# From a reviewed endpoint to a CT surface strip

This optional exporter was developed **after** the 100 endpoint outcomes were known. Its outputs are candidate geometry for inspection. The frozen endpoint score does not validate the route between points.

## Use a choice from the field viewer

After [the replay](REPLAY.md), open review.html, follow the CT from P, choose A, B or uncertain, then export CSV. Keep the original place IDs and full-resolution XYZ data intact. Use the CSV from the field viewer, not the timed reviewer JSON.

```sh
python strip.py "$W/hundred.csv" "$W" "$W/selected" --reviews /path/to/review.csv
```

For a new CSV use the matching original places file and CT work directory instead of the two benchmark inputs. Each output directory must be new. Use only local inputs from the same run. Read manifest.json to see every selection or refusal. A pending or uncertain row does not generate geometry. If the human prefers a different endpoint from the strong CT vote the exporter declines to construct a strip. The operator's CSV remains authoritative about their choice.

Inspect any output in the **20260102150214** frame. The grid is nine rows across, centred on the existing forward path. Each step in the local chart spans four full-resolution voxels. The nominal width is 76.8 µm. We use a local estimate of brightness change to move the centreline sideways through the neighbouring CT planes. The calculation bounds lateral motion and preserves the centre path. Excessive slope, an incomplete path, insufficient distance advantage, insufficient support at the requested endpoint or missing CT prevent export. No source mesh is overwritten. Do not merge these automatically. A dense, continuous strip can still follow the wrong layer.

## Reproduce the post-test geometry check

```sh
python strip.py "$W/hundred.csv" "$W" "$W/examples" --benchmark
cmp strips.json "$W/examples/manifest.json"
```

This explicit benchmark mode uses the nine strong suggestions at OneSheet refusals. It labels all output as unreviewed. All nine produced strips 1.022–1.228 mm long. **Place 048 is a known endpoint miss against the fibre key.** It also passed these geometry checks. The other eight endpoint choices matched the key. None of the nine complete paths has independent validation of physical sheet or writing face. They are not nine recovered patches.

We round-tripped all 27 coordinate rasters and checked bounding boxes, centre starts and projections into CT. A second build reproduced all nine grid hashes. A simulated CSV export on the two live OneSheet imports skipped an uncertain choice and regenerated the supported strip exactly. The coordinate checks were programmatic. Opening them inside the VC3D desktop application and timing a real operator remain untested.
