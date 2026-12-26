# Measure endpoint review time

Can an operator correctly resolve more endpoint choices per minute with a forward CT cue? The preregistered human experiment is **ready, with zero human logs collected** at release. Screen tests and generated response fixtures are solely software checks.

## Before inviting readers

Run [the replay](REPLAY.md) privately. The organiser keeps the answers, full review file, rank table, and code. Give each eligible reader one single HTML file from the readers subdirectory. Keep the **field viewer** out of the timed trial. Anyone who has already inspected that viewer or the answers is ineligible. The trial packets contain no fibre key, source names attached to marks, rankings or comparator choices. A visible overlay cannot be blinded.

Start with B1R1 and B1R2, given to different people. Use the next pair for each new block. Assign people before seeing responses. Do not reuse readers across blocks. Participants should be comfortable following papyrus in CT. Record opening and setup time separately with a stopwatch, device type and prior CT experience under an anonymous code. State which setup steps will repeat in production. Keep a log of technical failures, interruptions and withdrawals. Ask permission before sharing any participant data.

## Text to send with one file

> Please open the attached HTML file in a browser when you have a quiet stretch. There are 20 cases. Start at P and follow the same papyrus to A or B. Check nearby sections if helpful. If the sheet splits into faces, they may still be the same sheet. Choose Unsure whenever you cannot tell. Some cases have a green computer suggestion. It may go wrong. Make your own decision. Time runs from Begin through the last decision, including interruptions. Please send the saved JSON back privately and mention any problems opening or using the file. Nothing uploads automatically.

## Scoring

Each block has 20 distinct sites. Two people see the same sites. Each receives ten with and ten without a cue, in complementary assignments. The two readers see identical CT contrast, mark labels and orientation at each site. Counterbalancing within pairs of adjacent tasks limits order imbalance. The cue shows one central path. It does not expose the ten-path decision. Readers do not edit a surface in this task.

Use anonymous codes in place of r01 and r02. Filenames in the example represent the two returned JSON downloads. The first belongs to the R1 assignment.

```sh
python human.py "$W/key.json" --pair 1 r01 first.json r02 second.json
```

Repeat the option in the same command for blocks 2–5. The scorer rejects incomplete logs, inconsistent wall times, duplicate reader codes, missing partners, wrong order and swapped assignment files. File validation cannot authenticate the reader. The coordinator must confirm people and participation. Retain first responses. The scorer cannot detect previous exposure, a changed clock or every loss of attention.

For each condition divide all correct choices by total timed minutes. Wrong and unsure choices consume time and earn zero credit. Report raw wrong and unsure counts, total and hidden time, setup time, interaction counts and each assignment alongside the rate. The result is a pilot until five complete pairs. The full target requires more correct choices per minute with no increase in wrong choices.

The timed experiment tests a visual cue on the full site distribution. It does **not** test the top-20 queue as an intervention. The fixed-budget reanalysis tests prioritisation separately. Do not turn either into a claim of usable mm² per hour. That requires applying decisions, checking the finished patches independently for sheet and writing face, and charging for review, corrections, undo and setup.
