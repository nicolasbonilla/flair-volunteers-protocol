# Confirmation v2, healthy run: a local access-token expiry, corrected the same morning (2026-12-08)

First count (06:3x, stamped in `CONFIRMATION_RESULTS_v2_2026-12-08.sha256` + `.ots`): C-H listed 85, failed 16.
Seven of the 16 (CH_Bonn_sub-00163 ... 00169, plus 00170, which also failed registration) were not failures of the scans:
the cloud machines had processed them (all five tools have rows), but the LOCAL step that applies the frozen rule
(`posthoc/run_zones_v2.py`, which reads each scan's masks from the bucket) fetches one access token at start; tokens last
one hour, the pass over 119 scans took longer, and the last 8 scans in sorted order got `HTTP Error 401: Unauthorized`.
The rule was never applied to them, so `confirm_v2.py` counted them as failed (never as negatives, as the protocol says).

Correction: the frozen rule (`run_zones_v2.py`, `zones.py`, both unchanged and hashed in both stamps) was re-applied to exactly
these 8 scans with a fresh token (`work/conf2v2/redo401.txt`); their rows replaced the 8 error rows in
`posthoc/conf2/zones_conf2-h.jsonl`; `confirm_v2.py` was re-run unchanged. No other file was touched. The 15 mm cut and the
app-equivalence files had no error. The first count's results and zone file are kept in `work/first_count_2026-12-08/`
(hashes identical to those in the first stamp).

| C-H (Bonn, healthy) | first count (token error) | corrected count |
|---|---|---|
| scans failed | 16 | 9 (all: registration check, every tool) |
| FLAMeS as produced | 35/69 = 50.7% | 37/76 = 48.7% (37.0-60.4) |
| FLAMeS with the rule | 7/69 = 10.1% | 7/76 = 9.2% (3.8-18.1) |
| McNemar one-sided | 28 lost, 0 gained, P = 3.7e-9 | 30 lost, 0 gained, P = 9.3e-10 |
| primary confirmed (P < .05) | yes | yes |
| secondary (upper limit < 12%) | no | no |

The conclusion is the same in both counts. The corrected count is the one reported; the paper's supplement states this note.
