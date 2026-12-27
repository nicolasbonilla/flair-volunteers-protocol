# Automated lesion locations on 3D FLAIR in adult volunteers: timestamped protocol, code, and result rows

Nicolás Bonilla Vargas, MSc (Physics), Munich, Germany · ORCID [0009-0006-6155-4391](https://orcid.org/0009-0006-6155-4391)

This repository was published to fix a study protocol in public, with an independent timestamp, **before any image of the people analyzed was
downloaded** (those of 30 people set aside for development had been, 13 minutes earlier; they are in no estimate). It is not an entry in a trial registry. It now also holds the analysis code as run, the result of every tool in every person,
and the record of every later change. No MRI scan is redistributed here: all scans come from open data sets named in the protocol.
`posthoc/images/` holds pictures of three slices of five of them (CC0), made to see where FLAMeS marks lay before the zone rule was written.

The report is "Unreviewed automated lesion segmentation and the 2024 McDonald criteria for multiple sclerosis: dissemination in space in
healthy adults", a manuscript that has not been peer reviewed. Tables and figures are named below as in that report; the files written
before December 24, 2026 name those of earlier drafts.

The protocol is [`work/PROTOCOL_v6.md`](work/PROTOCOL_v6.md). It asks how often the unreviewed output of five public lesion-segmentation
tools (FLAMeS, LST-AI, MindGlide, WMH-SynthSeg, SAMSEG) places marks in at least two of the periventricular, juxtacortical and
infratentorial regions in adult volunteers imaged with 3D FLAIR. It is not a diagnostic study and makes no clinical recommendation.

The question came from the author's own research software for MRI in multiple sclerosis, [MSTool-AI](https://www.mstool-ai.com), whose unreviewed maps met the
criterion in healthy volunteers. MSTool-AI now assesses the criterion only after a reader has confirmed the map, and it labels the marks in the two zones studied here. The
author has an interest in it; it produced no estimate of the study, and it is not approved for clinical use.

**To run the same check at your own site,** with your scanner, your protocol, and your program, see [`site_check/README.md`](site_check/README.md).

## Recompute the results

```
pip install -r requirements.txt      # the versions with which the stored files were computed
python reproduce.py        # recomputes the result files from the per-person rows and compares them with the stored ones
python -m pytest code      # tests of the region rules, the statistics and the pipeline, on artificial data
python -m pytest posthoc   # tests of the programs of the two plans of December 23, 2026, and of the two checks of the regions, on artificial data
python -m pytest article   # tests of the sentences written before the results of those plans and of that check
python -m pytest site_check  # tests of the program that repeats the check at another site, on artificial heads
```

None of them needs an image or a network connection. `cloud/kaggle/` holds the programs that ran on free machines for the two plans of
December 23, with a description, and lists every package of the environment in which FLAMeS ran.

## Result rows

| File | One line per | Used for |
|---|---|---|
| `results/decisions.csv` | scan and tool: status, pattern, regions, component counts, volume | Table 2, main outcomes |
| `maps/` | scan: the maps that the tools drew in the healthy people, the regions, and the alignment, in the archives attached to the release [`maps-1.0`](../../releases/tag/maps-1.0); the folder holds their description, the checksums of the images they came from, and the comparison of every decision taken again from them | `maps/README.md` |
| `results/exploratory/rows/` | scan and tool: pattern at each minimum lesion size; new components between visits | protocol section 16 |
| `results/lst3_rows.jsonl` | scan and LST-AI run (three runs) | run-to-run variation (Supplementary Table 3) |
| `posthoc/young.jsonl`, `posthoc/ms.jsonl` | scan and tool: pattern with and without the two periventricular zones | Fig. 4, Supplementary Tables 8 and 19, study data |
| `posthoc/young_pos.jsonl`, `posthoc/ms_pos.jsonl` | scan: position, distance, size and region of every component of at least 3 mm | Fig. 3 |
| `posthoc/conf2/` | scan and tool: the independent data (called confirmation in the plans and in the code) | Fig. 4, Supplementary Tables 9 and 19 |
| `posthoc/conf2_run1/` | scan and tool: a run of the same data on December 5 and 6 that was cut short and never counted | `posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md` |
| `results/set_aside_rows.json`, `results/ventricle_volumes.json` | scan: what the 18 scans set aside by the registration check gave, and the ventricle volume of every scan | Supplementary Methods, registration check |
| `results/brightness_healthy.json`, `results/brightness_ms.json` | component of at least 3 mm: brightness against the unmarked white matter, size, regions, zone | Supplementary Table 14 |
| `posthoc/app_equivalence/` | scan: components whose zone differs between the software and the study code | software check |
| `posthoc/scanners_primary/` | scan: the 80 scans of the primary analysis, FLAMeS (decisions, zone rule, minimum size, FLAIR contrast, marks), and their count | `posthoc/SCANNER_PLAN.md`, primary analysis |
| `posthoc/scanners/` | scan and tool: the 164 scans of the same 20 people on six scanners, FLAMeS on all of them and the four other tools on the 80 of the primary set | `posthoc/SCANNER_PLAN.md`, secondary analyses; `posthoc/PLANS_CHANGE.md` |
| `posthoc/groups/` | scan and tool: Stockholm, the people with epilepsy of Bonn, the maps against the expert drawings, TimeLesSeg | `posthoc/GROUPS_PLAN.md` |
| `posthoc/groups/planned/` | the same rows as `posthoc/groups/`, with the scans that failed the registration check as failures in every count, as the plan says; `posthoc/groups.py` reads these | `posthoc/GROUPS_PLAN.md` |
| `posthoc/scanners_primary/outlines/`, `posthoc/scanners/outlines/`, `posthoc/groups/outlines/` | picture: the ventricles and the cortex outlined on the FLAIR image (three levels) of each scan that failed the registration check, viewed without the marks and before its decision was known; what was seen is in the `viewed_` file of the same folder (`on`: the outlines lie on the ventricles) | `posthoc/PLANS_NOTE.md`, item 2 |

The result files computed from them are `results/results.json`, `results/prespecified_extra.json`, `results/lst3_noise.json`,
`results/exploratory/e_results.json`, `posthoc/conf2/CONFIRMATION_RESULTS_v2.json`, `posthoc/site_adjusted.json`,
`results/posthoc_2026-12-23.json`, `results/set_aside_scans.json`, `results/brightness.json`, `results/confirmation_two_runs.json`,
`results/random_exact.json` and `results/deep_gray.json`.

The programs in `posthoc/` also write `results/practical_questions.txt`, `results/site_prediction.json`, `results/volunteers.json`,
`results/marks_known.json` (`marks_known_data.py`), `results/expert_normal.json`, and `results/contrast_groups.json` (`contrast_groups.py`, which reads the FLAIR
images from OpenNeuro and needs the stored regions).

Five more hold totals or need files of the providers, so their programs need the network: `results/review_counts.json` (`posthoc/review_counts.py`),
`results/provider_screening.json` (people kept as healthy by their providers), `results/race_ethnicity.json`,
`results/people_of_every_set.json` (age, sex and dates of every data set) and `results/pan_visit_interval.json`. The program of the same
name in `code/` writes each of these last four.

`posthoc/app_equivalence/SUMMARY.md` gives 9,203 components because it was written on December 4 and includes data sets of the withdrawn
confirmation (below). The paper counts 4,790, in its own data sets only: `study.jsonl`, `ms.jsonl`, `conf2-h.jsonl` and `conf2-m.jsonl`.

## What was fixed in advance, and how to check it

Each `.sha256` file lists the SHA-256 of the files it covers; the `.ots` file next to it is its public OpenTimestamps proof.

| File | What it fixes, and when |
|---|---|
| `freeze/MANIFEST_2026-11-27.sha256` | Methods, code and work lists, before the 30 development people were processed. Files changed since are listed in section 14 of the protocol. |
| `freeze/MANIFEST_2026-11-27b.sha256` | Every file of the timestamped protocol, before any primary-analysis image was downloaded. Later manifests in `freeze/` cover the changes of sections 15 and 16. |
| `results/RESULTS_2026-12-04.sha256`, `results/EXPLORATORY_2026-12-04.sha256` | The prespecified and the exploratory results, when they were computed. |
| `posthoc/POSTHOC_ZONES_2026-12-04.sha256` | The post hoc zone rule and its counts in the study data. |
| `posthoc/CONFIRMATION_PLAN_v2_*.sha256` | The confirmation plan and its amendment 1, before any of its images was downloaded; amendments 2 and 3 (process only), before the counted run and before any outcome was read, but after a first run that was cut short and never counted (`posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md`). One set named in the plan, 60 people with MS whose 2D images the author already had from another project, could not be processed and gave no count. |
| `posthoc/CONFIRMATION_RESULTS_v2_*.sha256` | The confirmation results: the count of December 8, 2026, and its correction the same morning (`posthoc/CONFIRMATION_v2_NOTE_2026-12-08.md`). |
| `posthoc/SCANNER_PLAN_2026-12-23.sha256` | The plan of one more analysis, the same 20 healthy people on several scanners (`posthoc/SCANNER_PLAN.md`), with the programs that count it and the list of scans. Written after the results of the study were known; timestamped before its images were downloaded, except the nine it names. |
| `posthoc/figure_scanners.py` | The figure of that plan and the rule for which person is shown with images, written before those images were downloaded. |
| `posthoc/SCANNER_NOTE_2026-12-23.sha256` | A note to that plan (`posthoc/SCANNER_NOTE.md`): one more count, in the participants of the ages of the students read by physicians in MRi-Share, on the same scanner model. Written and timestamped before the images of the plan were downloaded. |
| `posthoc/SCANNER_NOTE_2_2026-12-23.sha256` | A second note to that plan (`posthoc/SCANNER_NOTE_2.md`): three descriptions without a test (pairs of sessions whose decisions differ, LST-AI on the scanner model of its training images, FLAIR contrast) and their programs. Written and timestamped before the images of the plan were downloaded. |
| `posthoc/SCANNER_NOTE_3_2026-12-23.sha256` | A third note to that plan (`posthoc/SCANNER_NOTE_3.md`): the check that the five tools, run on other machines, repeat stored results. Timestamped before any result of the plan. |
| `posthoc/GROUPS_PLAN_2026-12-23.sha256` | The plan of four more checks (`posthoc/GROUPS_PLAN.md`): healthy adults of Stockholm on the scanner model of NIMH, people with epilepsy of Bonn, expert drawings of normal and lesion hyperintensity, and TimeLesSeg, a tool released in May 2026; with their programs and lists. Timestamped before its images were downloaded, except the expert drawings and the scans of the study that it names. |
| `posthoc/PLANS_NOTE_2026-12-24.sha256` | A note to both plans (`posthoc/PLANS_NOTE.md`), written after two critical readings of the draft and before any result of either plan was seen, except the count of the expert drawings of part C: counts given next to the planned ones (each mark counted once, scans set aside by the registration check, another scanner against a repeat, the place of the marks, contact in millimeters) and one correction, with their programs. |
| `posthoc/PLANS_CHANGE_2026-12-24.sha256` | A change to both plans (`posthoc/PLANS_CHANGE.md`), made to save computing time and before any result of the runs that it removes: the four other tools are not run in the groups of Stockholm and Bonn, neither they nor TimeLesSeg on the 84 scans outside the primary set of the scanner plan, and only FLAMeS on the images of part C. No main count, test, or reading changes. |
| `posthoc/WORDING_2026-12-24.sha256`, `posthoc/WORDING_2026-12-24b.sha256`, `posthoc/WORDING_2026-12-24c.sha256` | The programs that turn the counts of the scanner plan and of the groups plan into the sentences and tables of the article (`article/`), with a sentence for each result that the plans allow, the program that draws the figure, and those that join what the machines returned. Written, corrected twice after critical readings of the text, and timestamped each time before any result of either plan was opened (the expert drawings of part C had been counted). The files kept here are those of the last list (c). `article/scan_text_five_tools.py` was written after the count of the five tools (December 27): it names the tool in the sentences on the four scanners, which spoke of FLAMeS only, and adds the two tools with which the decision changed in most people. |
| `posthoc/TEXT_BEFORE_SCANNER_RESULT_2026-12-24.sha256` | The article, its supplement, its tables, and its letter as they were before the count of the scanner plan was opened. The texts themselves are not in this repository. |
| `posthoc/SCANNER_RESULTS_PRIMARY_2026-12-24.sha256` | The rows of the 80 scans of the primary set of the scanner plan and their count with FLAMeS, made once on December 24, 2026, at 10:08 UTC. It also gives, on these 80 scans, the FLAMeS rules and the variances that the plan places among the secondary analyses. |
| `posthoc/SCANNER_RESULTS_STUDENTS_2026-12-24.sha256` | The count of `posthoc/SCANNER_NOTE.md` (participants aged 19 to 30 years), made once from the same rows on December 24, 2026, at 11:43 UTC. |
| `posthoc/GROUPS_RESULTS_2026-12-25.sha256` | The rows of parts A and B of the groups plan (Stockholm, and the people with epilepsy of Bonn) and their count, made once on December 24, 2026, at 23:31 UTC. Parts C, D, and E were counted later, when their own runs had ended (below). |
| `posthoc/GROUPS_D_RESULTS_2026-12-26.sha256` | The rows of part D of the groups plan (TimeLesSeg: 154 people of the study, the 80 scans of the primary set of the scanner plan, and the groups of Stockholm and Bonn), the check of its installation in 53 people of MSLesSeg, and their count, made once on December 26, 2026, at 09:22 UTC. |
| `posthoc/SCANNER_FLAMES_RESULTS_2026-12-26.sha256` | FLAMeS on the 164 scans of the same 20 people on six scanner models: its marks, the zone rule, the scans viewed after they failed the registration check, and the counts of items 1 to 5 of `posthoc/PLANS_NOTE.md`, made once on December 26, 2026, at 16:26 UTC. |
| `posthoc/GROUPS_E_RESULTS_2026-12-27.sha256` | The rows of part E of the groups plan (FLAMeS with its default mirroring in 30 scans; LST-AI run whole in the 147 people, with its own region labels) and their count, made once on December 27, 2026, at 00:30 UTC. |
| `posthoc/SCANNER_RESULTS_2026-12-27.sha256` | The rows of the scanner plan (FLAMeS on the 164 scans, the four other tools on the 80 of the primary set) and the counts that the plan places among the secondary analyses, made once on December 27, 2026, at 12:57 UTC. |
| `posthoc/GROUPS_C_RESULTS_2026-12-28.sha256` | The count of part C of the groups plan: how much FLAMeS marked of what experts had drawn as normal and as MS lesion in 100 people with MS, made once on December 27, 2026, at 23:26 UTC. |
| `posthoc/REGION_CHECK_2026-12-24.sha256` | The plan of a check of the regions given by the software (`posthoc/REGION_CHECK_PLAN.md`): the author, who is not a physician and knew the results, assigns them again, mark by mark, without seeing them. Written after the results of the study were known; timestamped before any mark was shown for it. It covers the programs, their tests, the sentences for each possible result (`article/region_text.py`), and the order of the marks (`region_check_order.csv`), which is published with the answers because it says to which person each mark belongs. |
| `posthoc/REGION_LABELS_2026-12-24.sha256` | The plan of a second check of the regions (`posthoc/REGION_LABELS_PLAN.md`), without a reader: the regions of every mark are assigned again with the complete anatomical labels of WMH-SynthSeg, drawn on the FLAIR image itself, and of SAMSEG. Written after the results of the study were known; timestamped before any of these regions was looked at. It covers the programs, their tests, and the sentences for each possible result (`article/region_labels_text.py`). |
| `posthoc/REGION_LABELS_ROWS_2026-12-24.sha256` | The checksum of the regions of every mark with the labels of the other two programs, timestamped as soon as the free machine returned them. Only the number of scans (223) and of errors (0) had been looked at; the regions are published with their count. |

The analyses of December 23 and 24, 2026 that no plan names were added after the results of the study were known and have no earlier
timestamp; the paper labels them post hoc, except the exploratory figures of protocol section 16 that an earlier draft had left out.

```
sha256sum -c freeze/MANIFEST_2026-11-27b.sha256      # in a checkout of commit 1161d01, every line must say OK
ots verify freeze/MANIFEST_2026-11-27b.sha256.ots    # OpenTimestamps client
```

A file that was amended later no longer matches its earlier manifest. Each earlier version of `posthoc/CONFIRMATION_PLAN_v2.md` is the
present file cut before the heading of the next amendment; the replaced run scripts are kept in `cloud/` under their own names.

## Corrections and withdrawn work

- `posthoc/CONFIRMATION_PLAN.md` (2026-12-04) says that the zone rule was made after looking at 6 study images. Six people were selected,
  5 images could be drawn, and 4 were opened before the rule was written.
- The confirmation counted under that plan was withdrawn; its counts and the reasons are in
  `posthoc/WITHDRAWN_CONFIRMATION_2026-12-04.md`. The paper does not use them.

- The images of the second confirmation were processed twice, and amendment 2, the commit of December 6, 2026, and an earlier version of this
  page wrongly said that none had been processed when its plan was published here. The plan was closed and sent to be timestamped before the
  first of them was downloaded. The first run was cut short and never counted; four of the five tools gave the same decision for every scan
  completed in both runs. Dates and comparison: `posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md`, `results/confirmation_two_runs.json`.
- `posthoc/SCANNER_PLAN.md` says that one of the 20 people was imaged on five scanners; all were imaged on six.
- The same plan says that the providers' table of image-derived measures (`all_idps.csv`) would not be used. On December 24, before the count,
  two review sessions opened it and read only its column names and the voxel sizes of each scanner, with which Table 1 of the paper was corrected.
- Section 12 of the protocol says that the logs and the exact record of what was run are public with the study. The scripts, work lists,
  checksums, and result rows are; the machine logs are not.

## Licences

Code: MIT (see `LICENSE`). Protocol text and result rows: CC BY 4.0. The participant lists and tables derive from the CC0 participants
tables of the OpenNeuro data sets named in the protocol; the rows of MSLesSeg and MS3SEG derive from CC BY 4.0 data sets. The programs
that draw the figures with data are in `article/figures/`; those with images need the scans, which are not redistributed. The pictures of brain slices in `posthoc/` come from CC0 images. Code and text were written with an AI system (Claude Code, Anthropic) under the author's direction; see
section 12 of the protocol.
