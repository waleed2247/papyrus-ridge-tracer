# Supply local XY cuts

The operator must verify the source, orientation and grid. Use native PHerc. 139 scan 20260102150214 at level 0, 2.399 µm per voxel. Supply complete, unannotated 8-bit grayscale pixels. No overlays, resampling, flips, padding, missing pixels or display transforms. Each 397 × 397 crop has its central pixel at zero-based row and column 198. X increases right, Y down. Use the same centre XY on 1–17 distinct integer Z planes. Include the nearest integer Z of the **original** nominated vertex. Keep each centre coordinate within 96 voxels of it. Every displayed contour must enter the crop.

For an existing native NumPy volume indexed as Z,Y,X, first check that the slice bounds lie inside the volume. Only run the example on the stated source. Calling the writer declares that the crops are native and unannotated.

```python
from continuation.patch_fill.neighbours.session import SiteSession
from continuation.patch_fill.neighbours.fieldkit.local_ct import local_site, write_crops

x, y = 11305, 7520
planes = {z: volume[z, y-198:y+199, x-198:x+199] for z in (40840, 40848, 40856)}
path = write_crops("my-new-cuts", [x,y], "PHerc139 scan 20260102150214 L0", planes)
with SiteSession(segments) as session:
    view = session.inspect(71, 2091, 552, host_diagonal=True)
    section = local_site(view, path)
```

A one-plane manifest for the archived site 4 example follows. The digest covers decoded row-major grayscale bytes, excluding PNG metadata. Recompute it for your pixels. The filenames are the decimal Z values plus .png. Use a short non-sensitive source reference. No source volume is distributed here.

```json
{
  "scan": "20260102150214", "level": 0, "voxel_um": 2.399, "axes": "ZYX",
  "center_xy": [11305, 7520], "native_unannotated": true,
  "source": "PHerc139 archived site 4",
  "planes": [{"z": 40848, "file": "40848.png", "sha256": "3d4112bad7e13265776edd24cf92b5f3854c5aff45565707be0eea6fd71db96a"}]
}
```

The checks cannot detect mislabelled scans, flips, annotations or incorrect origins when a matching hash was supplied. Check the planes in the original viewer. A declared cut or tear supports original-only inspection. No path in this tool edits a mesh.
