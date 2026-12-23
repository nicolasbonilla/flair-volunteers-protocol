# Third note to the scanner plan: the installation check (written 2026-12-23, before any result of that plan)

`SCANNER_PLAN.md`, `SCANNER_NOTE.md`, and `SCANNER_NOTE_2.md` are unchanged. The plan asked that the free processor-only installation repeat the
stored decision of every tool in two scans of the study, one from each site, before any image of the plan was downloaded. This is what it gave.

## Result
Decision, and voxels marked, as stored by the study → on the free machines.

| Tool | Leipzig sub-010263 | Voxels that differ | NIMH sub-ON00400 | Voxels that differ |
|---|---|---|---|---|
| FLAMeS | not met → not met; 249 → 249 | 0 | met → met; 2,177 → 2,177 | 0 |
| MindGlide | not met → not met; 1,129 → 1,129 | 0 | met → met; 2,825 → 2,825 | 1 |
| WMH-SynthSeg | met → met; 4,166 → 4,166 | 0 | met → met; 2,759 → 2,759 | 0 |
| LST-AI | not met → not met; 5 → 3 | 4 | met → met; 451 → 446 | 121 |
| SAMSEG | not met → not met; 8 → 8 | 8 | **met → not met**; 475 → 463 | 14 |

The labels of the brain regions, computed again, differ from the stored ones in 4 and 2 voxels.

**FLAMeS repeats its two decisions, so the condition for downloading the images of the plan is met.** The 80 scans of the primary set were sent to
the machines after this check. FLAMeS had also been run again on such machines in 11 scans whose result was known (one from each site and the nine
of the GE MR750): the same volume and the same number of components in the 11.

**SAMSEG does not repeat one of its two decisions.** In the stored map a small component at the cortex reaches the 3-mm minimum size; in the new map
it measures 2 mm. Run three times on the free machines, it gave the same map each time, voxel by voxel: the change came with the machine, not from one
run to the next. Its decisions on the free machines are therefore not interchangeable, one by one, with those of the study.

## Decisions taken with this result, before any other
- FLAMeS, MindGlide, WMH-SynthSeg, and LST-AI go on as planned.
- SAMSEG goes on as well, after the others, because the plan compares scanners with every map made on the same kind of machine. Its result will carry
  this sentence: SAMSEG did not repeat one of two stored decisions on the machines used.
- The study gave its machines extra memory from a file on disk, which the free machines do not allow. For WMH-SynthSeg, the only tool that needs it, a
  small library loaded before the program keeps its large blocks in files. It decides where numbers are stored and changes no calculation.
- Order. FLAMeS runs on the 80 scans of the primary set; then on the other 75; then the other tools. As the plan says, the primary analysis is computed
  once, when its 80 scans are finished, and the secondary analyses once, when every scan is. The primary analysis needs only FLAMeS; the other tools
  will appear in it as not yet run.
- The processor model of every machine is kept with its results. The programs that run on the free machines will be published with the results.

## What had been seen
When this note was written, no result of any scan of the plan had been looked at, except the nine of the GE MR750 declared there.
