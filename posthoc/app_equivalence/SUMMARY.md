# Application vs study: periventricular zone geometry, component by component

Program: `../app_equivalence.py` (application function `backend/app/services/periventricular_zones.py`, branch
`feat/p1-zone-review-aid`, commit a6c26f4, against the study geometry of `../positions.py` / `../zones.py`).
Run 2026-12-04 on the owner's computer; data read from gs://mstool-research-data (no cloud compute, cost 0).

| Set | Cases | Errors | Lesion components | Zone differs | Value outside rounding | Last displayed digit differs |
|---|---:|---:|---:|---:|---:|---:|
| Healthy adults < 50, main study (FLAMeS) | 147 | 0 | 789 | 0 | 0 | 0 |
| MSLesSeg, 53 people with MS (FLAMeS + expert) | 53 | 0 | 2,832 | 0 | 0 | 1 |
| Confirmation H1 (healthy, FLAMeS) | 100 | 0 | 205 | 0 | 0 | 1 |
| Confirmation M1 (MS, FLAMeS + expert) | 30 | 0 | 3,856 | 0 | 0 | 0 |
| Confirmation M2 (MS, FLAMeS + expert) | 22 | 0 | 1,521 | 0 | 0 | 1 |
| **Total** | **352** | **0** | **9,203** | **0** | **0** | **3** |

Criterion: the zone must be identical; the application's position (4 decimals) and distance (2 decimals) must lie within
half a last digit of the study's unrounded values. Under the first, stricter comparison (application value equal to
`round(study value)`), 3 components differed. Re-run of those 3 cases (`recheck.jsonl`): zone identical, values within
rounding; the difference is an exact half (e.g. study position 0.95625 shown as 0.9563 by the application, while numpy
rounds the half to even, 0.9562). Files: `study.jsonl`, `ms.jsonl`, `H1.jsonl`, `M1.jsonl`, `M2.jsonl` (first
comparison), `recheck.jsonl` (the 3 cases, final criterion).
