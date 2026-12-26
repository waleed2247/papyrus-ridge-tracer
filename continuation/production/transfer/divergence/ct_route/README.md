# CT continuation at a winding disagreement

This is a narrow research tracer. It starts at the common point of two public unrollings, takes a rough bearing toward the **existing spiral-fit-repair branch**, and traces forward on five axial CT views. The other endpoint enters only during scoring. The bearing is a 15-degree bin derived from the supplied source endpoint. This is not a test from XYZ alone. It never overwrites an unrolling.

[Original frozen protocol](PLAN.md) · [Prediction lock](https://github.com/waleed2247/papyrus-ridge-tracer/commit/781dbec57d3df1a5a19633e094d8738302800aeb) · [Development follow-up](JOINT.md)

Credit to Abd Elilah for the [paired places and task](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/main/docs/places_PHerc1451.md) and to [AndreasHad](https://github.com/AndreasHad04/) for [VOLUTA PHerc. 1451](https://github.com/AndreasHad04/voluta-pherc1451), [VOLUTA PHerc. 139](https://github.com/AndreasHad04/pherc139-unrolled) and the scan review. Use the public CT data under the [Vesuvius Challenge terms](https://scrollprize.org/data). The repository contains code and digests. Generate local scorecards and review meshes from public inputs. Treat these as suggestions, with no claim of confirmed sheet identity, correct writing face or time savings.

## Reproduction

Use Python 3.12. The tested versions are NumPy 2.3.5, SciPy 1.17.0, numcodecs 0.18.0 and tifffile 2026.12.12. The two catalogs have fixed byte hashes. Run from this directory. Use a fresh workspace and keep the prediction and assessment phases separate.

```sh
set -eu
python -m pip install numpy==2.3.5 scipy==1.17.0 numcodecs==0.18.0 tifffile==2026.12.12 requests
python -m unittest discover
mkdir inputs
for id in 1451 0139; do
  curl -fLsS "https://tauil-abd-elilah.github.io/spiral-fit-repair/places/PHerc${id}_all_places.csv" -o "inputs/$id.csv"
done
python slabs.py inputs ct
python experiment.py run inputs ct routes
cmp routes/lock.json lock.json
python export_routes.py routes lock.json ribbons
```

This retrieves CT slabs with byte-range requests. A missing Zarr chunk is filled only on an explicit NoSuchKey response with the expected zero-fill header. Other failures stop completion. The original CT lock covers 20 disclosed and 24 additional locations. Existing routes are not replaced. For the development arm only, use the M7 data on the original twenty.

```sh
python surface_data.py inputs/1451.csv m7
python joint.py inputs/1451.csv ct m7 joint
python export_routes.py joint joint/lock.json joint_ribbons
python check_joint.py inputs/1451.csv routes joint compare.csv
```

The second arm uses a common tilt estimate across five rows. Never treat them as five independent confirmations. TIFXYZ files contain the central plane and four nearby CT traces in scan voxels at the original resolution. The footprint is only about 77 µm across. A ribbon can end early when rows part. X and Y are rotated back into global scan coordinates. The two sample intervals per step describe the nominal grid, not local arc length.

## After independent readings

The command below calculates choices for **all** cases. Keep its output away from reviewers until their choices have been recorded. In the table, source means spiral-fit-repair, other means VOLUTA and open means the method did not distinguish the two by the fixed margin. The first twenty rows are the previously disclosed cases. No accuracy can be inferred from the extra 24 without adjudication.

```sh
python experiment.py evaluate inputs routes lock.json decisions.csv
```

check_joint.py uses the original twenty only. It checks the original CT route hashes and that both arms used the same CT manifest. Its peak separation is measured up to the later closest approach of the two routes. It is possible to reach the right place via the wrong sheet. Inspect all intervening CT planes and stop using the proposal where support fails. The trajectory beyond a scored mark has no implied validation.
