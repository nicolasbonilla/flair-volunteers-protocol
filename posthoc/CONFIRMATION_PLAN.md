# Confirmation of the zone rule on data not used to make it (written 2026-12-04, before any of these counts)

**Status.** Post hoc, outside PROTOCOL_v6. The zone rule was made on 2026-12-04 after looking at FLAMeS marks on 6 study
images (`posthoc/images/`) and counted once on the 147 study people under 50 and the 53 MSLesSeg first visits
(`posthoc/young.jsonl`, `posthoc/ms.jsonl`, manifest `POSTHOC_ZONES_2026-12-04.sha256`, OpenTimestamps). Nothing below
changes a registered result. This plan is timestamped before the confirmation counts are run.

## The rule (frozen: `posthoc/zones.py`, `posthoc/zones_ms.py`, unchanged)
Components and regions as in `code/regions.py`; extent at least 3 mm. For each component: t = position of its centroid along its
nearest lateral ventricle (world y; 0 = 1st percentile, posterior; 1 = 99th percentile, anterior) and d = shortest distance to that
ventricle. Cap: t >= 0.85 and d <= 5 mm. Posterior zone: t <= 0.30 and d <= 12 mm. The pattern (at least 2 of PV, JC, IT) is
recomputed without cap and posterior-zone components.

## Data (none used to make the rule; outputs computed in October-November 2026 for other purposes)
| Set | People | Images | FLAMeS | Anatomy | Reference |
|---|---|---|---|---|---|
| H1 SibBMS controls | 100 healthy (Output/Norm sub-001..100; ages per person not published) | 3D FLAIR, HD-BET skull strip | ensemble of 5 folds, mean >= 0.5 (runs sibbms-ctl-*, 2026-10-24) | SynthSeg 2.0 `--robust` on FLAIR (runs mimics-x*, 2026-11-19) | none (healthy) |
| M1 Lesjak 3D-MR-MS | 30 with MS (openms_patient01..30) | 3D, co-registered | same ensemble (2026-10-17/18) | same | consensus of raters (`_gt`) |
| M2 MSLesSeg held out | 22 with MS (P54..P75) | 3D | same ensemble | same | expert (`_gt`) |
| B bridge | the 53 MSLesSeg first visits already counted | | as counted | SynthSeg on FLAIR instead of on T1 | |

Licences: SibBMS (as published by its provider), MSLesSeg (as in the study), Lesjak 3D-MR-MS CC BY-NC-ND (research use only;
never in the commercial app). What was seen before: SibBMS FLAMeS pattern 19/100 in October 2026 (other settings); Lesjak and
MSLesSeg pattern rates may have been seen in aggregate in October; where the marks sit was never looked at in any of them.

## Outcomes and what counts as confirmed (fixed now)
1. **Healthy (H1).** FLAMeS pattern without and with the rule, exact 95% intervals. *Confirmed* if the rule lowers it (exact
   McNemar, one-sided, p < 0.05 on discordant people). Secondary: the upper limit with the rule below 12% (the study's margin).
2. **Price (M1 + M2 pooled, 52; each set also apart).** Pattern with the rule by the reference segmentation and by FLAMeS.
   *Acceptable* if FLAMeS keeps the pattern in at least 75% of people with MS with the rule (point estimate).
3. **Bridge (B).** Agreement, person by person, of the FLAMeS pattern with the rule when anatomy comes from FLAIR instead of T1.
   Reported as is; a low agreement limits what H1, M1 and M2 say about the study images.
4. Descriptive, same sets: the 15 mm size cut of section 16 E1, for comparison.
Anything else is labelled descriptive. A result that does not confirm is reported with the same weight as one that does.
