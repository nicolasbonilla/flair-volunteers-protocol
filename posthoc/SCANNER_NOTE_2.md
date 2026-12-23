# Second note to the scanner plan: three descriptions (written 2026-12-23, before any result of that plan)

`SCANNER_PLAN.md` and `SCANNER_NOTE.md` are unchanged. This note adds three descriptions suggested by publications read after the plan had been
sealed. None is a test, and none enters the primary reading. `scanners_pairs.py` computes them once, when every scan of the plan is finished;
`contrast.py` measures each scan when it is processed and changes no map.

## 1. Pairs of sessions of one person
**Why.** An audit of three general detectors of brain abnormalities used the same 20 people. On FLAIR, two sessions of one person gave
different answers in 41%, 40%, and 22% of the pairs from two scanners and in 17%, 18%, and 0% of the pairs from one scanner (mean over the
people) [Bhattarai et al., 2026, Zenodo, 10.5281/zenodo.23933866; a data record without peer review]. The same figure for the lesion tools can
be read next to those.

**What.** For each of the five tools as produced: for every person, the share of the pairs of sessions whose decisions differ, separately for
pairs from two scanners and pairs from one scanner; then the mean over the people, with a 95% interval from people drawn with replacement
(10,000 draws, seed 20261223). Given for the eight scanners, and without the GE Discovery MR750, whose nine decisions were already known. A
failed scan leaves its pairs out and is counted.

## 2. LST-AI on the scanner model of its training images
**Why.** LST-AI was trained only with images from a Philips Achieva 3 T scanner [Wiltgen et al., Neuroimage Clin 2024;42:103611], and a
Philips Achieva is one of the four scanners of the primary set.

**What.** The proportion with the pattern with LST-AI on that scanner will be named next to those on the three others, whatever it is (first
sessions, exact 95% CIs). The plan already gives the test between the four scanners for LST-AI; no other test is added.

**What it cannot show.** The training images came from people with MS, from another Achieva, and from another FLAIR sequence (echo, inversion,
and repetition times 140, 2750, and 10,000 ms, against 285 to 291, 1650, and 5000 ms here).

## 3. FLAIR contrast
**Why.** The study could not explain why the proportion was 27% at one site and 89% at the other. In 656 people of a multicenter study, the
ratio of gray to white matter signal on FLAIR differed between vendors (GE 0.98, Philips 1.04, Siemens 1.13) [Ho et al., J Magn Reson Imaging
2026;63:1257-1269].

**What.** For each scan, the median FLAIR signal in the cerebral cortex and in the lateral ventricles, each divided by the median in the
cerebral white matter (regions of the study, on the FLAIR grid). The median of each ratio over the first sessions of each scanner will be
given next to the proportion with the pattern for each tool; and, for comparison, over the healthy groups of the study, whose decisions are
known. A relation over so few scanners describes; it does not show a cause. If there is none, that will be said.

## What had been seen
When this note was written, none of the 80 scans of the primary set, nor any other scan of the plan except the nine of the GE MR750 declared
there, had been downloaded. Two scans of the study itself (one from Leipzig, one from NIMH) were being processed to check the installation. The
ratio of ventricles to white matter was known for the scans of the study, because it is the registration check; the ratio of cortex to white
matter had not been measured in any scan.
