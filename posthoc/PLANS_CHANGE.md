# Change to the scanner plan and to the groups plan: fewer secondary runs (written 2026-12-24, before any result of the runs that it removes)

**Status.** Approved by the author on 2026-12-24, after being told which runs it removes and that the supplement of the article will say so. It changes which secondary runs of
`SCANNER_PLAN.md`, of its notes, and of `GROUPS_PLAN.md` are made. No main count, test, or reading of either plan is removed or changed.

## Why
Time. The tools run on free machines, at most four jobs at once. On the evening of December 24 the jobs still to be run were estimated at about 430 machine hours, nearly half of
them for the runs removed here. None of these decides a reading, and without them the analysis ends sooner.

## What is not run
1. **Stockholm and the people with epilepsy of Bonn (parts A and B, 103 scans):** LST-AI, MindGlide, WMH-SynthSeg, and SAMSEG. FLAMeS and TimeLesSeg stay. The prediction interval
   with nine groups is given for FLAMeS alone.
2. **The 84 scans of the scanner plan outside its primary set:** LST-AI, MindGlide, WMH-SynthSeg, SAMSEG, and TimeLesSeg. FLAMeS stays on all 164 scans, so with it alone are given
   the proportions on the other four scanners, the differences between GE and Siemens, the change on one scanner (`SCANNER_PLAN.md`, secondary analyses 1 to 3), and the pairs of
   sessions with different decisions (`SCANNER_NOTE_2.md`, item 1). The decisions of the five tools on nine of these 84 scans, those of the GE MR750, were reported with the
   confirmation.
3. **The maps of the images of MS3SEG (part C):** MindGlide, WMH-SynthSeg, and TimeLesSeg. FLAMeS, the main count, stays.

The plans say that every analysis will be reported, whatever its direction. That still holds for every analysis but these.

## What stays
- The primary set of the scanner plan (80 scans) with the five tools and TimeLesSeg, and every test planned for them.
- FLAMeS on the 164 scans, with the comparison between a change of scanner and a repeat on one scanner.
- FLAMeS and TimeLesSeg in Stockholm and Bonn, with the main counts and the readings of parts A and B, and the review aid of MSTool-AI.
- FLAMeS against the expert drawings (part C), TimeLesSeg in the people of the study (part D), and the two settings (part E).
- Every count of `PLANS_NOTE.md`, and the two checks of the regions.

## How the programs are used
No sealed program is changed. `groups.py` and `scanners.py` already accept a list of tools that were not run. `scanners.py` is run twice: on the 164 scans with FLAMeS alone, and on
the 80 scans of the primary set with the five tools. `scanners_pairs.py` counts the pairs of sessions with FLAMeS alone, and LST-AI on the scanner model of its training images from
the primary set, as planned. `newer_tool.py` receives the list of the 80 scans. The order of the runs also changed, so that those the article needs most come first. Each part is
still counted once, when all its remaining scans are finished.

## What had been seen
When this note was written, the count of the primary set with FLAMeS, that of `SCANNER_NOTE.md`, and that of the expert drawings of part C had been made and published. Of the rest,
only these had been looked at: how many scans the machines had returned (FLAMeS maps of the 45 people of Stockholm and of 20 of the 58 people with epilepsy), the technical failures,
the registration check, and the Dice of some of the 53 people used to check the installation of TimeLesSeg. No decision of any tool in those scans had been looked at. None of the
runs that this note removes had been started.

## Sealed with this note
`PLANS_CHANGE_2026-12-24.sha256` holds the SHA-256 of this file and carries the timestamp.
