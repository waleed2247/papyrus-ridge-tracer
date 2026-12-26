# PHerc. 332 • Two endpoints on one sheet

Frozen before inspecting hand paths, running CT predictions or scoring. Inputs selected after inspecting Sheetstack geometry and masks only. Public references are known to the community. This is a fixed-method public benchmark, not an organizer blind test.

## Primary test

Can a person with two good points on a nearly axial sheet recover a section between them? Use every one of the 51 public slice annotations on PHerc0332 scan 20251211183505. Place a window at the arc midpoint, then one on either side at offsets of 1,668 native voxels where a full window fits. Windows measure 1,000 voxels (2.399 mm) along the reference. Endpoint selection uses reference length. The predictor sees two interpolated positions and the level 2 CT only. No interior coordinates, neighbouring hand tangents, winding count, confidence mask or learned weights enter the fit. No training. No changes to the method after opening the test. Report incomplete availability and every unsupported pair.

Compare the centre of the proposed strip against the manual path. Primary outcome is the count of full windows with a symmetric maximum nearest distance at most 38 µm, using samples no more than one native voxel apart along each polyline. This is a positional tolerance, close to four level 2 samples. Count refused strips as failures. Report valid and stable separately. A valid bridge must stay in bounds, have nontrivial contrast, bounded steps and nonzero CT support. Stability means two smoothing choices differ by at most four level 2 voxels everywhere on the central row. Stability is only a review hint.

Controls get identical endpoints. Use a straight chord, the earlier local CT walk starting at the first point and oriented toward the second, and a full two-endpoint intensity path with identical curvature cost but no structure-tensor alignment. The walk uses the same endpoint to set orientation and length and is free to miss it. Internal success target is more complete passes than each control AND at least half of all windows complete. Report wins and regressions against the strongest control and results by source line. Windows are correlated. No inference of correct writing face, recovered area, speedup or superiority to VC3D.

## Application

Make separate candidate TIFXYZ strips between the central endpoints at all 166 preselected uncertain runs on Brilliant Nodes' Sheetstack. Do not modify any original mesh or trust mask. Report refusals and differences to existing geometry only. These places have no assumed answer. A mask gap can occur on a correctly placed page. The centre row is the only row with checked endpoints. Lateral extension is exploratory. No assignment to a writing face or whole-sheet guarantee. No VOLUTA defect lists enter this experiment.

## Provenance

[Official inputs and evaluation region](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md) · [Sheetstack](https://github.com/brilliantnodes/sheetstack/tree/9e9e61e72201efe08045a73d6d4b9b3de830f5ba/pages) · [Data terms](https://dl.ash2txt.org/LICENSE.txt).

Data used in this work come from EduceLab-Scrolls, University of Kentucky, and Vesuvius Challenge contributors, including the PHerc0332 manual slice-line annotators. See Parsons, Parker, Chapman, Hayashida & Seales (2023), [EduceLab-Scrolls](https://doi.org/10.48550/arXiv.2304.02084). Source data stay local. The MIT license applies to our code. AI-assisted development with OpenAI Codex.
