# Confirmation of the zone rule on free data never processed by this study (written 2026-12-05, before any of these counts)

**Status.** Post hoc, outside PROTOCOL_v6. Replaces the confirmation of 2026-12-04 (`CONFIRMATION_PLAN.md`, sets H1, M1, M2),
whose counts stay on record but are withdrawn from the paper for three reasons found after it was run:
1. **Licences.** H1 (SibBMS) and M1 (Lesjak 3D-MR-MS, CC BY-NC-ND) are not free data; the paper and the software use free data only.
2. **Training overlap.** The FLAMeS paper (PMC12140514) lists the Ljubljana (Lesjak) data among its training sets, so M1 measured
   FLAMeS partly on cases it was trained on.
3. **M2 was misdescribed.** The 22 held-out MSLesSeg people were called "3D"; MSLesSeg reports a mean slice thickness of 2.61 mm
   (SD 0.62) at 1.5 and 3 T (PMC12126551). M2 was also already counted on 2026-12-04, so it cannot confirm anything now.

## The rule (frozen, unchanged since 2026-12-04)
`posthoc/zones.py` SHA-256 18540b30b7004811f42104ad4b0be91c4b3f5d82118ed00cc10ccff5c5b63c3b; `posthoc/zones_ms.py`
e4c3e42ab61e0c9d34c81f27cf8ac71b30d17be9056f32a92d1d775125bd5aff; `code/regions.py`
7af5ade5a88d08bc4b58f9b608f95c170a12ed361e51df57a87a16b43f612f5b. Components and regions as in the study; extent at least 3 mm.
Cap: t >= 0.85 and d <= 5 mm. Posterior zone: t <= 0.30 and d <= 12 mm. The pattern (at least 2 of PV, JC, IT) is recomputed without
cap and posterior-zone components.

## Data (all CC0 or CC BY 4.0; none ever processed by this study or by the zone rule)
| Set | People | Images | Licence | Reference |
|---|---|---|---|---|
| **C-H, primary** Bonn, OpenNeuro ds004199 v1.0.6 | all 85 healthy controls (ages in 5-year bands, 21-65) | Siemens Trio 3 T, 3D FLAIR 1 mm isotropic, identical protocol; T1w 0.8-1 mm | CC0 | none (healthy) |
| C-H2, secondary | 34 healthy: ds004712 v2.0.1 (9), ds004332 v1.3.0 (10, still runs only), ds004958 v1.0.0 controls (7), ds007908 v1.1.0 controls (8) | four other 3 T scanners, 3D FLAIR 0.8-1.05 mm | CC0 | none |
| **C-M, primary price** Cornell, ds007908 v1.1.0 | 20 with MS | Siemens Prisma 3 T, 3D FLAIR 0.8 mm | CC0 | none: FLAMeS only |
| C-M2, descriptive | 60 with MS, Muslim et al. (Mendeley 8bctsm8jz7 v1) | 2D FLAIR, 1.5 T, about 20 sites | CC BY 4.0 | consensus of three readers |

First visit only. Not in the public training sets of FLAMeS (ISBI 2015, Ljubljana, MSSEG-2016) or LST-AI (Munich, own data); FLAMeS
also used five unnamed private sets, which cannot be checked. What was seen before: Muslim was processed in October-November 2026
for another project (`toolbench/`, FLAMeS on skull-stripped input), where aggregate lesion figures may have been seen; where its
marks sit was never looked at. Bonn, the C-H2 sets and Cornell were never downloaded.

## Processing (the study's own chain, unchanged)
The chain of PROTOCOL_v6 (`cloud/vm_scans.sh`, SHA-256 92ef82d5b8f3a509bfb5b7d19721c077634a11999882a5cc54f98d6b5a28aa22): the five
tools as their developers document, anatomy from SynthSeg 2.0 on the T1w moved to the FLAIR grid, the registration check; a failed
scan is a failure of every tool, never a negative. Work lists carry the checksum of each pinned file. Spot machines launched only by
`cloud/launch_study.sh` after the author's approval of the printed worst-case cost.

## Outcomes and what counts (fixed now)
1. **Healthy, primary (C-H, 85).** FLAMeS pattern as produced and with the rule, exact 95% intervals. *Confirmed* if the rule lowers it
   (exact McNemar, one-sided, P < .05 on discordant people). Secondary: the upper limit with the rule below 12%; the same in the 66
   people whose age band ends at 45 years or less.
2. **Price, primary (C-M, 20).** FLAMeS pattern with the rule. *Acceptable* if FLAMeS keeps the pattern in at least 75% of the people
   with MS in whom it meets it as produced (point estimate), reported with its exact interval (wide with 20 people; said now).
3. **Descriptive.** C-H2 as in 1; C-M2 by the reference and by FLAMeS, labelled out of domain (2D, 1.5 T); every tool's pattern as
   produced in C-H and C-H2 (an independent look at the registered result; not a test); the 15 mm size cut of section 16 E1.
A result that does not confirm is reported with the same weight as one that does. The counts of 2026-12-04 are cited only as
withdrawn, with the reasons above.

## Amendment 1 (2026-12-05, before any image of these sets was processed or counted)
C-M2 (Muslim et al.) is not processed. Reading its file headers (metadata only) showed that every image stores a voxel of
1 x 1 x 1 mm and no orientation, while the provider's table gives 5 mm slices 4.9-8.5 mm apart and no in-plane pixel size. The
rule's distances (3, 5 and 12 mm) cannot be measured without inventing the geometry, which would change the method. Recorded as
"not processable: files without geometry". Nothing else changes. Process notes, not rule changes: `cloud/vm_scans.sh` gained an
option to run FLAMeS only (C-M; no outcome uses the other tools in MS) and to gzip uncompressed NIfTI after its checksum; the
study's exact scripts are kept as `cloud/vm_scans_study_92ef82d5.sh` and `cloud/launch_study_study_bfa28ef6.sh`.

## Amendment 2 (2026-12-06, process only, before any image of these sets was downloaded or processed)
The research cloud that ran the study (project `mstool-research`, bucket `gs://mstool-research-data`) was closed on 2026-12-06
when its credit ran out; its contents are archived in private Kaggle datasets (49,892 of 49,892 objects verified). The author
approved running this confirmation in a Google Cloud project lent to him, `mstool-p2-gemini-1206` (budget alert 25 EUR; this
run's ceiling 20 USD). What changes, and only this:
1. **Where.** `cloud/launch_study.sh` and `cloud/supervise.py` take the project, bucket, gcloud configuration and service account
   from `P1_PROJECT`, `P1_BUCKET`, `P1_GCLOUD_CONFIG`, `P1_SA` (defaults: the study's); the bucket reaches the machine as metadata
   `bucket`. Machine type, Spot, local SSD, swap, zones, containers (same digests), commands and step order are unchanged.
2. **Model files restored from their publishers, byte-identical.** `cloud/vm_scans.sh` reads each model file from the bucket or,
   when absent, from its publisher, and accepts it only if its SHA-256 equals the pinned one, written from the archive:
   WMH-SynthSeg_v10_231110.pth `0ece39dd651357aa95222fc4d45fa32d00f11e763d2583cae3f869989ce35988` (MGH server, as in the study);
   flames_weights.zip `943f49d4997fc752322f0892b4aa6dcfce64f99a8a8c445d38785f54af09c277` (Zenodo 17955359, Dataset004_WML.zip,
   whose published MD5 8b90b789d6ceca1886f42fa1724a08cc equals the MD5 of the study's copy recorded in the archive manifest).
   The FLAMeS environment `env/requirements.lock` is the study's file taken from the archive (MD5 329cfa88ab56ebcef556bbd1d97aa8cc,
   as in the manifest). The FreeSurfer licence is the author's own, as before.
3. The study's scripts stay as `cloud/vm_scans_study_92ef82d5.sh` and `cloud/launch_study_study_bfa28ef6.sh`; the version of
   Amendment 1 as `cloud/vm_scans_amend1_1720a1e0.sh`. Outcomes, sets, rule and what counts: unchanged.

## Amendment 3 (2026-12-06, process only; no outcome of these sets was read)
The first machine of run conf2-m (C-M, tools=flames, n2-standard-4 with 16 GB) failed on its first person: SynthSeg stopped for lack
of memory (TensorFlow ResourceExhausted), so the regions were missing and the decision step wrote an empty row file, which the
run would have taken as "done". The run was stopped, its machine deleted and its row and mask files removed; no row held an
outcome. Changes: (1) every run of this confirmation uses n2-highmem-4 (4 vCPU, 32 GB), the study's machine; (2)
`cloud/vm_scans.sh` writes failed rows (a failure of every tool, never a negative) when the decision step writes nothing. The
version of Amendment 2 is kept as `cloud/vm_scans_amend2_7fd5dfc4.sh`. Outcomes, sets, rule and what counts: unchanged.
