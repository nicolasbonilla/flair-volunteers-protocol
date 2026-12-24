# Confirmation v2: the images were processed twice, and one published sentence about it was wrong (2026-12-24)

This note corrects the public record. No count, criterion, or conclusion changes.

**What was wrong.** Amendment 2 of `CONFIRMATION_PLAN_v2.md`, the commit of 2026-12-06 that published the plan (a4db08a), and the README said that no image of
these sets had been downloaded or processed at that moment. That was false: a first run had already processed most of them.

**What happened (UTC).**

| When | What |
|---|---|
| 2026-12-05, 11:44 | The plan is closed and its SHA-256 is sent to be timestamped; the Bitcoin block that holds it, 978882, is dated 12:35:09 (`CONFIRMATION_PLAN_v2_2026-12-05.sha256.ots`). |
| 2026-12-05, 12:30 | Amendment 1 is sent to be timestamped (block 978891, dated 14:04:03). |
| 2026-12-05, 12:41:55 | The first image is downloaded: people with MS (Cornell), on a machine with 16 GB of memory. 19 of the 20 scans end without a result; 1 is complete. |
| 2026-12-05, 13:30:06 | The first image of a healthy control (Bonn) is downloaded. |
| 2026-12-06, 13:58 | Last output of this run: 115 of the 119 scans of healthy controls. The project in which it ran is closed, and its files are archived. |
| 2026-12-06, 20:11:10 | The plan and amendments 1 and 2 are published here, with the wrong sentence. The AI system that ran the analysis had lost the record of the first run from its working memory and took the run as never started. |
| 2026-12-06, 20:53:40 | Amendment 3 is published. The second run, from the images on and on other machines, ends on December 8. **It is the only one that was counted.** |
| 2026-12-24 | The first run is found while every decision is being repeated from the stored maps by a second program, written from the text of the article. |

**What was known of the first run when the second was counted.** The logs of the work sessions hold only the number, size, and time of its files and the state of its machines.
No row or map of it had been opened, and neither the zone rule nor any count had been applied to it.

**What this means.** The rule, the outcomes, and the criteria were fixed before any of these images was downloaded: the plan was closed and sent to be timestamped 57 minutes before the first download.
The public proof alone shows less: the block that holds the plan is dated 7 minutes before that download, and the date of a block is approximate. The plan also became public only when most of the images
had been processed once. A reader therefore depends on that timestamp and on this note, not on the date of publication.

**The two runs compared** (`posthoc/compare_runs.py`, rows of the first run in `posthoc/conf2_run1/rows_run1.jsonl`, result in `results/confirmation_two_runs.json`):

| Tool | Scans completed in both | Whole row the same | Decision different | Pattern in Bonn, first run and counted run |
|---|---|---|---|---|
| FLAMeS | 105 | 105 | 0 | 37 and 37 of 76 |
| MindGlide | 104 | 104 | 0 | 28 and 28 of 76 |
| WMH-SynthSeg | 104 | 104 | 0 | 74 and 74 of 76 |
| SAMSEG | 104 | 104 | 0 | 8 and 8 of 76 |
| LST-AI | 104 | 7 | 8 | 33 and 34 of 76 |

The 11 scans that failed in the first run failed in the second, too. LST-AI does not repeat its own maps exactly, as the three runs of `lst3_noise.py` had shown.
The maps kept from the confirmation are those of the first run; the later post hoc analyses that read maps of these people use FLAMeS alone.

**A second, smaller point.** The images of the 30 development people of `work/PROTOCOL_v6.md` were downloaded on 2026-11-27 from 07:36 UTC, after the first freeze and 13 minutes before the protocol
was published here (07:49:30). They are in no estimate, and that first trial of the programs had failed without giving a result. "Before any image of the people analyzed was downloaded" is exact; "before any image of the study
cohorts was downloaded", as the README said, was not.
