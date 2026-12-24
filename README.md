# Automated lesion locations on 3D FLAIR in adult volunteers: timestamped protocol, code, and result rows

Nicolás Bonilla Vargas, MSc (Physics), Munich, Germany · ORCID [0009-0006-6155-4391](https://orcid.org/0009-0006-6155-4391)

This repository was published to fix a study protocol in public, with an independent timestamp, **before any image of the people analyzed was
downloaded** (those of 30 people set aside for development had been, 13 minutes earlier; they are in no estimate). It is not an entry in a trial registry. It now also holds the analysis code as run, the result of every tool in every person,
and the record of every later change. No MRI scan is redistributed here: all scans come from open data sets named in the protocol.
`posthoc/images/` holds pictures of three slices of five of them (CC0), made to see where FLAMeS marks lay before the zone rule was written.

The report is "Unreviewed Automated Multiple Sclerosis Lesion Maps Often Place Healthy Adults in the Brain Dissemination-in-Space
Pattern", a manuscript that has not been peer reviewed.

The protocol is [`work/PROTOCOL_v6.md`](work/PROTOCOL_v6.md). It asks how often the unreviewed output of five public lesion-segmentation
tools (FLAMeS, LST-AI, MindGlide, WMH-SynthSeg, SAMSEG) places lesions in at least two of the periventricular, juxtacortical and
infratentorial regions in adult volunteers imaged with 3D FLAIR. It is not a diagnostic study and makes no clinical recommendation.

## Recompute the results

```
pip install numpy scipy statsmodels nibabel pytest
python reproduce.py        # recomputes ten result files from the per-person rows and compares them with the stored ones
python -m pytest code      # 111 tests of the region rules, the statistics and the pipeline, on artificial data
python -m pytest posthoc   # 56 tests of the programs of the plans in posthoc/, on artificial data
```

None of them needs an image or a network connection.

## Result rows

| File | One line per | Used for |
|---|---|---|
| `results/decisions.csv` | scan and tool: status, pattern, regions, component counts, volume | Table 2, main outcomes |
| `results/exploratory/rows/` | scan and tool: pattern at each minimum lesion size; new components between visits | protocol section 16 |
| `results/lst3_rows.jsonl` | scan and LST-AI run (three runs) | run-to-run variation |
| `posthoc/young.jsonl`, `posthoc/ms.jsonl` | scan and tool: pattern with and without the two periventricular zones | Table 3, study data |
| `posthoc/young_pos.jsonl`, `posthoc/ms_pos.jsonl` | scan: position, distance, size and region of every component of at least 3 mm | Figure 3 |
| `posthoc/conf2/` | scan and tool: the confirmation data sets | Table 3, confirmation |
| `results/set_aside_rows.json`, `results/ventricle_volumes.json` | scan: what the 18 scans set aside by the registration check gave, and the ventricle volume of every scan | eMethods, registration check |
| `results/brightness_healthy.json`, `results/brightness_ms.json` | component of at least 3 mm: brightness against the unmarked white matter, size, regions, zone | eTables 2 and 14 |
| `posthoc/app_equivalence/` | scan: components whose zone differs between the software and the study code | software check |

The result files computed from them are `results/results.json`, `results/prespecified_extra.json`, `results/lst3_noise.json`,
`results/exploratory/e_results.json`, `posthoc/conf2/CONFIRMATION_RESULTS_v2.json`, `posthoc/site_adjusted.json`,
`results/posthoc_2026-12-23.json`, `results/set_aside_scans.json`, `results/brightness.json` and `results/confirmation_two_runs.json`.

Four more hold totals only and are computed from the providers' public participant tables, so their programs need the network:
`results/provider_screening.json` (people kept as healthy by their providers), `results/race_ethnicity.json`,
`results/people_of_every_set.json` (age, sex and dates of every data set) and `results/pan_visit_interval.json`. The program of the same
name in `code/` writes each one.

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
| `posthoc/SCANNER_NOTE_3_2026-12-23.sha256` | A third note to that plan (`posthoc/SCANNER_NOTE_3.md`): the check of the installation of the five tools on free machines, before any result of the plan. |
| `posthoc/GROUPS_PLAN_2026-12-23.sha256` | A second plan (`posthoc/GROUPS_PLAN.md`): healthy adults of Stockholm, people with epilepsy of Bonn, regions drawn by experts as normal and as lesion in people with MS, and a tool released in 2026, with their programs and work lists. Timestamped before any of its images was downloaded, except those it names. |
| `posthoc/PLANS_NOTE_2026-12-24.sha256` | A note to both plans (`posthoc/PLANS_NOTE.md`), written after two critical readings of the draft and before any result of either plan was seen, except the count of the expert drawings of part C: counts given next to the planned ones (each mark counted once, scans set aside by the registration check, another scanner against a repeat, the place of the marks, contact in millimeters) and one correction, with their programs. |
| `posthoc/WORDING_2026-12-24.sha256`, `posthoc/WORDING_2026-12-24b.sha256`, `posthoc/WORDING_2026-12-24c.sha256` | The programs that turn the counts of the scanner plan and of the groups plan into the sentences and tables of the article, with a sentence for each result that the plans allow, the program that draws the figure, and those that join what the machines returned. Written, corrected twice after critical readings of the text, and timestamped each time before any result of either plan was opened (the expert drawings of part C had been counted); the last version is the one used. The programs are published with the results. |

The analyses of December 23, 2026 were added after all results were known and have no earlier timestamp; the paper labels them post hoc,
except the exploratory figures of protocol section 16 that an earlier draft had left out.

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

## Licences

Code: MIT (see `LICENSE`). Protocol text and result rows: CC BY 4.0. The participant lists and tables derive from the CC0 participants
tables of the OpenNeuro data sets named in the protocol; the rows of MSLesSeg derive from a CC BY 4.0 data set. The scripts that draw
the figures are not included. Code and text were written with an AI system (Claude Code, Anthropic) under the author's direction; see
section 12 of the protocol.
