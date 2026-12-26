# Complete the five direct comparisons

The original GrowPatch rerun and second run are [tabulated here](first-two.csv). The second run matched 90.42 and smooth reached 95.69 with 552 fewer errors. The first run differed from the published score and smooth improved its error count by just 69. To check this variation, extend both already frozen postprocessors to every remaining 320-column extension in this family. No change to placement, eligibility, parameters, correction, geometry test or area rule.

| Trial | Location | Status at this decision |
|---|---|---|
| A | w056 L0 | Original test, also informed smooth |
| B | w057 L1 | Second test after freezing smooth |
| C | w057 L0 | Direct outputs unobserved |
| D | w058 L0 | Direct outputs unobserved |
| E | w058 L1 | Direct outputs unobserved |

For C, D and E show unmodified, snap and smooth on every target. Check each method against its own unmodified GrowPatch with exactly the [previous three criteria](FOLLOWUP.md). The primary follow-up question is whether **smooth** passes all three checks on **each** of C, D and E. No substitutions. An incomplete run cannot count as a pass. In addition compare aggregate score, bad sites, failure count and connected area on all five as a description, keeping the published G numbers separate. Show both directions of threshold crossings and any lost area. Retain standard upstream placement and report its coverage before bridging. Keep the checked band fixed. This follow-up uses already public benchmark locations with known published scores and known CT-only results. It does not involve human guides or test physical sheet identity.
