# The same healthy people on several scanners: analysis plan (written 2026-12-23, before any of these counts)

**Status.** Written after the results of the study were known. It lies outside PROTOCOL_v6 and CONFIRMATION_PLAN_v2 and changes nothing in
either. Approved by the author on 2026-12-23. Order: approval, timestamp, publication in the study repository; only then are the images
downloaded.

## Question
FLAMeS maps met the brain DIS pattern in 27% of the healthy adults younger than 50 at Leipzig (Siemens Verio) and in 89% at NIMH (GE
Discovery MR750). Each site had its own scanner, protocol, and people, so the study could not tell them apart. **When the people are the
same, does the decision still change with the scanner and its protocol?**

## Why this needs no reader
Whether a brain meets the pattern is a property of that brain. If the maps of one person meet the pattern on one scanner and not on another,
at least one of the two decisions is wrong about that brain, unless the brain changed between the visits (from the first to the last of the
four primary scans, median 235 days, range 21 to 455). This does not tell which decision is wrong, and four equal decisions can all be wrong.

## Data
ON-Harmony, OpenNeuro ds004712, version 2.0.1 (CC0) [Warrington et al., Sci Data 2025;12:609]: 20 healthy adults (13 men, 7 women; 19 to 50
years), none with a current or previous neurologic disorder, each imaged on six 3 T scanners (one person on five). The 3D FLAIR is stored
under the name T2w; every sidecar file gives FLAIR in the series description, 3D acquisition, and an inversion time of 1.65 to 1.87 s. A
session is eligible with one 3D FLAIR and one T1w: 164 of 165.

| Scanner | People | Sessions | FLAIR echo time, ms | Voxel, mm |
|---|---|---|---|---|
| **Philips Achieva (Nottingham)** | **20** | 25 | 284.9–291.1 | 1.0 |
| **Philips Ingenia (Nottingham)** | **20** | 25 | 321.8–334.0 | 1.0 |
| **Siemens Prisma, 32 channels (Oxford)** | **20** | 30 | 397.0 | 1.0 |
| **Siemens Prisma, 64 channels (Oxford)** | **20** | 30 | 397.0 | 1.0 |
| Siemens Trio (Oxford) | 10 | 15 | 396.0–397.0 | 1.0 |
| GE Signa Premier (Nottingham) | 10 | 15 | 103.6–109.5 | 1.0 |
| GE Signa Premier (Oxford) | 10 | 15 | 98.9–101.5 | 1.0; 1.3 × 1.0 × 1.0 in 6 of the 10 people |
| GE Discovery MR750 (Nottingham) | 9 | 9 | 88.7–90.5 | 1.0 |

The four scanners in bold imaged all 20 people: they are the **primary set**, with the first session on each (the one numbered 001, whatever
its date), 80 scans. Nine people have five more sessions on one of their scanners. The image of the MR750, stored as FLAIR, is what the
provider calls a "3D FLAIR without T2w": that scanner could not run the "3D T2w FLAIR" of the others.

## What was seen before
The nine MR750 scans belong to the confirmation of 2026-12-05 and are reported there (FLAMeS 0 of 9, seven empty maps; the other tools 4 to 8
of 9). Their stored decisions are used; they appear only in secondary analysis 1 and enter no comparison. Four slices of each of their FLAIR
images were looked at on 2026-12-23, because of the empty maps. No other image of this data set has been downloaded. File names, image
headers, sidecar files, the list of visit delays, and the provider's article were read on 2026-12-23 to write this plan. The provider's table
of image-derived measures (`all_idps.csv`) was not opened and will not be used.

## Processing (the chain of the study, unchanged)
`cloud/vm_scans.sh`: the same five tools with the same settings, the same programs (containers pinned by digest), the same model files
(pinned SHA-256), regions from SynthSeg on the T1w of the same session, the registration check, and `code/scan_decide.py`. The only change is
where it runs: free processor-only machines (Kaggle), on which the containers are unpacked instead of started with Docker. Before any other
image is downloaded, that installation must reproduce the stored decision of every tool in two scans of the study, one from each site; differences
between maps, if any, are reported. If FLAMeS does not reproduce its two decisions, nothing is downloaded until the cause is found and
reported. If another tool cannot run there, that is reported and the others go on.

A scan is run again, with the same settings, only if it stopped for a technical reason; the first complete result counts. A scan that fails
the registration check is a failure of every tool, never a negative. An empty map is a decision (pattern not met), not a failure. The primary
analysis is computed once, when its 80 scans are finished, and the secondary analyses once, when all are.

## Primary analysis (FLAMeS as produced, 20 people on the same four scanners)
1. **Estimate.** The number of the 20 people whose four scans, one on each scanner, did not all give the same decision, with its exact 95% CI.
   It counts every cause of change, the repetition of the scan included: in our simulation, four identical scanners with 30% each give 7 to
   11 such people on average. The number of people who met the pattern on none, one, two, three, and four scanners is given with it.
2. **Test.** Whether the proportion of people with the pattern differs between the four scanners: Cochran's Q, with its distribution obtained
   by exchanging the scanners within each person (100,000 random exchanges, seed 20261223), P < .05.

**Fixed reading.** Only the test answers the question of this plan.

- P < .05: "The proportion of healthy people placed in the pattern differed between scanners, each with its own protocol, in the same people."
  This does not separate a scanner from its protocol and does not show that they explain the difference between the two study sites.
- Otherwise: "No systematic difference between these four scanners was shown." Changes of decision are then not attributed to the scanner,
  however many they are.
- If three or fewer people change, the test is given but not read: "FLAMeS gave the same decision on the four scanners in N of 20 people (a
  met the pattern, b did not); with so few changes the test could not show a difference."

**Failed scans.** A person with a failed scan leaves both analyses. The estimate is then given with its smallest and largest possible value
over what the failed scans could have said, and the test is repeated with all of them counted as met and as not met. With fewer than 15
complete people the test is not read. Failures are listed by scanner and tool.

## Secondary analyses (descriptive)
1. The proportion on each of the eight scanners with its exact 95% CI, the number of empty maps, and every decision of every person (one
   figure, a row per person).
2. GE against Siemens, the two vendors of the study sites, in the ten people imaged on both GE Signa Premier and both Siemens Prisma: four
   paired differences with 95% CIs, without P values. Ten people cannot settle it; this is said now.
3. Change on one scanner: for each of the nine people with six sessions on one scanner, the chance that four of the six, drawn at random, do
   not all give the same decision. Its mean is given next to the share of the same people whose decision changed on the four primary scanners;
   the two figures agree when a change of scanner adds nothing.
4. The two primary analyses for the four other tools as produced (Holm's correction over four tests; a tool that could not be run enters with
   P = 1), and for FLAMeS with the zone rule, with the 15-mm minimum lesion size, and with each component counted in one region only. The P
   values of these three variants are not adjusted and confirm nothing.
5. The number of components of at least 3 mm and the marked volume of FLAMeS, both as log(1 + value), volume in microliters: how much varies
   between people, between scanners, and in the rest (first sessions, four scanners), and between sessions (mean over the nine people).

## Size
With 20 people, 10 with a changed decision would give an interval of 27% to 73%. The test detects 27% and 89% (the two study sites) on two
pairs of scanners almost always, 5% and 50% almost always, 30% and 60% in 74% to 88% of simulated studies, and 27% and 49% (Leipzig and the
Bonn sample of the confirmation) in 46% to 60%. A result without a difference would therefore speak against a difference between these
scanners as large as that between the two sites, but would not show that scanners agree.

## What will be reported
Every analysis above, whatever its direction, in the article or its supplement, labelled as planned after the results of the study were
known. If FLAMeS marks almost nothing on all four scanners, or gives the same answer on all of them, that will be said, and the difference
between the two study sites will stay unexplained.

## Sealed with this plan
`SCANNER_PLAN_2026-12-23.sha256` holds the SHA-256 of this file and of the programs and lists that apply it, and carries the timestamp: `scanners.py` (the
counts), `run_rules_scanners.py` (the frozen zone rule of `zones.py` and the 15-mm size of `code/e_rows.py`), their tests, `power_scanners.py`
(the figures of the section Size), `scanners_people.csv` (the 164 scans), and `scanners.tsv` (their addresses and checksums).
