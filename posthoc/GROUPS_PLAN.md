# Two more groups, one expert reading, and a newer tool: analysis plan (written 2026-12-23, before any of these counts)

**Status.** Approved by the author on 2026-12-23. Parts A and B and the drawings of part C were approved as written that day; the maps of part C, the
newer tool (D), and the two settings (E) were added the same evening, on the author's instruction to use the most advanced tools available, before any
image was downloaded for this plan. Written after the results of the study were known and before any result of SCANNER_PLAN.md. It lies outside
PROTOCOL_v6, CONFIRMATION_PLAN_v2, and SCANNER_PLAN and changes nothing in them. Order: approval, timestamp, publication in the study repository; only then
are the images and masks downloaded, and the tools run.

## Questions
- **A. Does the high proportion of NIMH return on the same scanner model in another hospital?** FLAMeS maps met the brain DIS pattern in 89% of the
  healthy adults younger than 50 at NIMH (GE Discovery MR750) and in 27% at Leipzig. No scanner of SCANNER_PLAN's primary set is a GE scanner.
- **B. Is the excess limited to healthy volunteers?** Every group so far with the margin as its yardstick was healthy.
- **C. Do independent experts call normal what the two periventricular zones set aside, and do the tools mark it?** The zones were drawn from our own
  look at 4 images.
- **D. Is the excess, or its dependence on the scanner, absent in a newer tool that was designed to work whatever the scanner and the contrast?** TimeLesSeg,
  released in May 2026 and trained on synthetic scans made from nine segmentations, was found on 2026-12-23, after the study. Its developers report that it
  tends to oversegment periventricular lesions.
- **E. Do two choices of the study change its result?** FLAMeS was run without test-time mirroring, its default, and LST-AI was read with the same regions as
  every other tool instead of the region labels it can write itself.

## Data (read so far: file names, tables, headers, sidecar files, and articles; no image of A and B)
**A. Stockholm** (OpenNeuro ds000201, version 1.0.3, CC0): the 45 adults aged 20 to 30 years (23 men, 22 women) with a FLAIR and a T1w image in one
session; the earliest such session. GE Discovery MR750 3 T, 8-channel head coil, "Sag CUBE T2 flair", 3D, 1.2 mm stored at 0.6 x 0.47 x 0.47 mm,
repetition, echo, and inversion times 6 s, 126 to 130 ms, and 1.86 s (NIMH: 4.8 s, 116 to 117 ms, and 1.44 to 1.45 s). People with a current or past
psychiatric or neurological illness, hypertension, or diabetes were not enrolled, and "four young participants were excluded from all analyses due to
pathological findings on MRI" [Tamm et al., Sci Rep 2017;7:12236; Nilsonne et al., Sci Rep 2017;7:9422].

**B. Bonn, people with epilepsy** (OpenNeuro ds004199, version 1.0.6, CC0): the 58 people with a focal cortical dysplasia type II, a 3D FLAIR, and the age
bands of the controls already counted there (21 to 65 years; 34 men, 24 women). Siemens 3 T, 1 mm; 34 with the FLAIR protocol of those controls and
24 with an earlier one (repetition, echo, and inversion times 7 s, 372 ms, and 2.22 s). Neuroradiologists of the hospital had read each MRI before
surgery: a dysplasia suspected in 52, no pathological change in 5, another change in 1. The providers drew the lesion of every one of the 58, on the
grid of the same FLAIR [Schuch et al., Sci Data 2023;10:475]. Neither the table nor the article names MS; these people are therefore called "people with
epilepsy", never "people without MS".

**C. MS3SEG** (figshare 10.6084/m9.figshare.30393475, CC BY 4.0): 100 people with MS, 18 to 55 years, 1.5 T, axial 2D FLAIR with slices of 5 to 7 mm. A
trained specialist drew, and a neuroradiologist reviewed, three classes in three files: ventricles, *normal* hyperintensity ("thin periventricular rims in the
anterior and posterior horns of lateral ventricles where CSF contamination is physiologically normal", or symmetric changes of age), and MS lesion [Bawil et
al., Sci Data 2026;13:867]. The FLAIR images are used for the maps of the tools that need no other image.

**D and E. The study's own scans:** the 154 people of its primary population (147 analyzed), with the regions stored for each; the 164 scans of SCANNER_PLAN;
and, to check the installation, the 53 people of MSLesSeg already used for that [Guarnera et al., Sci Data 2025;12:920; CC BY 4.0].

## What was seen before
The Bonn controls belong to the confirmation of 2026-12-05 and are reported there (FLAMeS 37 of 76). No image of Stockholm or of the Bonn patients has
been downloaded for this study. MS3SEG was downloaded in October 2026 for other work of the author, not published, on the accuracy of four of these tools; the
class of MS lesions was used there, and the class of normal hyperintensity was never counted or compared with a map. Images and masks will be downloaded again
and the maps made again. TimeLesSeg has been run on its developers' example and, to measure the time it takes, on one scan of each site of the study, whose
maps were not counted. LST-AI's own labels and FLAMeS with mirroring have not been run on any scan of the study.

## Processing
**A and B.** The chain of the study, unchanged, as in SCANNER_PLAN.md: the same five tools, settings, model files, regions, registration check, and
`code/scan_decide.py`, on the same free machines, whose check that plan requires (its result is given in SCANNER_NOTE_3.md). These scans wait until the primary
set of SCANNER_PLAN is finished. **C.** FLAMeS (skull removed with SynthStrip, as in the study), MindGlide, WMH-SynthSeg, and TimeLesSeg, on the FLAIR image that
shares the grid of the drawings. **D.** TimeLesSeg [Caselles-Ballester et al., arXiv 2605.07955, not peer reviewed]: code of 2026-10-16 (commit ad4333cea93b),
weights 1.0.0 (Zenodo 10.5281/zenodo.20310951), FLAIR image as published, its two models averaged, and no test-time mirroring, as for FLAMeS. Before any
count, its median Dice in the 53 people of MSLesSeg must lie within 0.05 of the published median (0.61, FLAIR only); if it does not, that is reported and
the cause is looked for. The decision is that of the study (`newer_tool.py`). **E.** FLAMeS with mirroring in 30 scans drawn at random, 15 per site
(`mirroring.tsv`); LST-AI 1.2.0 run again on the 147 people as its users run it, so that it also writes its own region labels.

A scan is run again only if it stopped for a technical reason; the first complete result counts. A failed registration check is a failure of every tool, never
a negative; an empty map is a decision. Each part is counted once, when all its scans are finished.

## A. Main count and fixed readings
The proportion of the Stockholm participants whose FLAMeS maps, as produced, meet the pattern, with its exact 95% CI, read against the 12% margin of the
study (above, below, or inconclusive). It is then compared, with Fisher's exact test and Holm's correction for two comparisons, with FLAMeS at the ages
of 19 to 30 years at the three Siemens sites (33 of 121) and at NIMH (24 of 28), and the two differences are given with 95% CIs.

- Higher than the Siemens sites, no difference from NIMH: "On the scanner model of NIMH in another hospital, the proportion was again higher than at the
  three Siemens sites at the same ages; no difference from NIMH was shown."
- Higher than the Siemens sites and lower than NIMH: "On the scanner model of NIMH in another hospital, the proportion lay between those of the three Siemens
  sites and that of NIMH at the same ages, and differed from both."
- Not higher than the Siemens sites and lower than NIMH: "The high proportion of NIMH did not return on the same scanner model in another hospital."
- Neither: "The proportion on the scanner model of NIMH in another hospital could not be told from that of NIMH or from that of the three Siemens sites."

None of these shows that the scanner model is or is not the cause: the people, the head coil, and the sequence differ too.

## B. Main count and fixed readings
The proportion of the 58 people whose FLAMeS maps meet the pattern **after leaving out every mark that touches the lesion drawn by the providers**, with
its exact 95% CI, read against the 12% margin. Given with it, without a test: the count with every mark; the 34 with the protocol of the controls, and
their difference from the controls; the other 24; and the 5 whose MRI had been read as without pathological change.

- Above the margin: "The excess is not limited to healthy volunteers: it was also found in people examined for epilepsy, without the marks on their own
  lesion."
- Below it, or inconclusive: said with the same weight.

These are not people suspected of having MS, and no open data set of migraine or of other conditions often mistaken for MS was found (search of
2026-12-23: every OpenNeuro data set of 15 people or more, and other repositories by keywords).

## A and B, secondary (descriptive)
The four other tools as produced; FLAMeS with the zone rule, with the 15-mm minimum size, and with each mark counted in one region only; marks per person,
volume, and empty maps; failures with bounds. The eight groups of healthy adults of the study become nine with Stockholm, and the prediction interval for a
new site (`site_prediction.py`, model unchanged) is given again for every tool next to the one with eight.

## C. Main counts and fixed readings
**The drawings alone** (`expert_normal.py`). Share of the regions of at least 3 mm drawn as *normal* whose center lies in the two zones (limits of `zones.py`,
unchanged), the same share of those drawn as MS lesion, and the difference between them, with 95% intervals from people drawn with replacement (10,000).
Secondary: the same shares of the volume. The masks do not name the left and the right ventricle, and their slices are thicker than 3 mm; the program says how
both are handled. A mask whose ventricles do not diverge towards the back is left out and counted.

- Interval of the difference above zero: "The two zones held a larger share of what the experts drew as normal than of what they drew as lesion."
- Below zero, or across it: said with the same weight.

**The maps** (`expert_marks.py`). Share of the regions drawn as *normal*, and of those drawn as MS lesion, of which FLAMeS marked at least half, with 95%
intervals drawn in the same way: "FLAMeS marked x% of the regions that the experts had drawn as normal and y% of those they had drawn as MS lesion", whatever
the values. Secondary: regions touched by a single voxel, and volume; what the marks of the tool touch (a drawn lesion, only something drawn as normal, or
neither); and the same for the three other tools.

The experts called normal, among others, the rims at the horns of the ventricles, so a large share in the zones is expected; what is not known is how large it
is, and how much of what they call lesion lies there. These counts say nothing about healthy people or about 3D images.

## D. Main count and fixed readings
The proportion of the 147 people whose TimeLesSeg maps meet the pattern, with its exact 95% CI, read against the 12% margin.

- Above it: "The excess was also found with a tool released in 2026 that was designed to work whatever the scanner and the contrast."
- Below it: "The excess was not found with" that tool. Inconclusive: said with the same weight.

Given with it: the two sites and their difference with its 95% CI ("again higher at NIMH than at Leipzig" only if the interval lies above zero); the number of
the 20 people of SCANNER_PLAN whose decision was not the same on the four scanners, with its exact 95% CI and the test of that plan, outside its family of
four; each scanner; marks, volume, and empty maps; and the groups of A and B. TimeLesSeg joins the five tools in the tables under its own heading, as added after the
results were known.

## E. Counts, without a reading
FLAMeS: how many of the 30 decisions change with mirroring, in which direction, with the exact 95% CI. LST-AI: the proportion of the 147 whose map meets the
pattern with its own labels (one region for each lesion), against the margin; how many decisions change when the same map is read with the regions of the
study; and how many changed from the run of the study to this one.

## Also
The review aid of MSTool-AI, the author's research software (`periventricular_zones.py`, as published), is run on the FLAMeS maps of A and B, and the zone it gives
to each mark is compared with that of the frozen program, as was done for the scans of the study (a check of that software, not a result).

## Size
With 45 usable scans in A, 29 or more people with the pattern give the reading "again higher", 20 to 28 "between", and 19 or fewer "did not return". A true
proportion of 27% would give "did not return" in 99% of studies, one of 89% "again higher" in more than 99%, and one of 50% "between" in 78%. In B, 13 of 58
are enough to be above the margin; a true proportion of 30% would show it in 92% of studies, and one of 20% in only 37%. In D, 27 of 147 are enough to be above
the margin and 9 or fewer are needed to be below it; a true proportion of 25% would show the first in 98% of studies, and one of 5% the second in 80%.

## What will be reported
Every analysis above, whatever its direction, in the article or its supplement, labelled as planned after the results of the study were known.

## Sealed with this plan
`groups.py`, `without_lesion.py`, `expert_normal.py`, `expert_marks.py`, `newer_tool.py`, `own_settings.py`, their tests `test_groups.py` and
`test_newer_tool.py`, `power_groups.py` (the figures of the section Size), `../code/groups_worklist.py` and `../code/newer_tool_worklist.py`, and their lists
`groups_people.csv` and `groups.tsv` (103 scans), `newer_tool.csv` and `newer_tool.tsv` (154 people), and `mirroring.tsv` (30 scans). `site_prediction.py`, written earlier the same day, is
published with them.
