# Note to the scanner plan and to the groups plan (written 2026-12-24, before any result of either was seen)

`SCANNER_PLAN.md`, its three notes, and `GROUPS_PLAN.md` are unchanged: their counts, tests, and readings will be given as they were fixed. Two critical
readings of the draft, made that night in separate sessions of the AI system, one with the questions of a neuroradiologist and one with those of a
statistician, asked for the counts below. Each is given next to the planned one, whatever it says, and replaces none. `beside.py` and `marks.py` compute
them; both were tested with artificial data before any result was seen.

## 1. Each mark counted once
**Why.** A mark that touches both a ventricle and the cortex counts for two regions. In the study, 65 of the 85 healthy adults younger than 50 whose map met
the pattern had such a mark. With every mark counted for one region only (periventricular if it touches both), 57 of 147 met it (38.8%) instead of 85
(57.8%). What the two plans call "each component counted in one region only" is the milder rule of the protocol, which asks for two different marks (80 of
147, 54.4%); it will be named that way.

**What.** FLAMeS with every mark counted once: on each scanner, with the number of people whose decision changed and the test of the scanner plan; and in the
groups A and B.

**What the article may say.** If the planned test between scanners is below .05 and the same test with every mark counted once is too, the article says that the
proportion differed between scanners. If only the planned one is, the abstract and the conclusion also say that the difference was not shown with each mark
counted once. The two are given together wherever the planned one is given.

## 2. Scans set aside by the registration check
**Why.** The check compares the signal of the ventricles with that of white matter, and small ventricles can fail it. At the ages of 19 to 30 years it set
aside 17 of 138 scans at the three Siemens sites; in the study, the regions lay correctly on the image in 16 of the 18 scans that it had set aside, among them the
7 of healthy adults younger than 50. Twelve of the 20 participants of the scanner plan are of those ages, and the plan does not read its test with
fewer than 15 people without a failed scan.

**What.** Every scan that fails the check in either plan is viewed by the AI system, as in the study: outlines of the ventricles and of the cortex on the FLAIR
image, without the marks and before its decision is known. The images are published. The planned count and its test are repeated with the scans whose outlines lie on
the ventricles. If fewer than 15 people are complete in the planned count and 15 or more in the repeated one, the test is read in the repeated one, and this
is said.

## 3. Another scanner against a repeat on the same scanner
**Why.** The figures planned so far compare 20 people with nine, or give no interval.

**What.** In the nine people with six sessions on one scanner: the share of pairs of sessions with different decisions, for pairs of a session on that scanner and one on
another, minus the same share for pairs of sessions on that scanner (the GE MR750, already counted, is left out). Mean over the nine, 95% interval from people drawn with
replacement (10,000 draws), and a one-sided P obtained by drawing at random which six of the sessions of a person are called "that scanner" (100,000
draws, seed 20261223). Next to it, the same with the number of marks, as log(1 + number).

- P < .05: "A change of scanner changed the decision more than a repeat on the same scanner."
- Otherwise: "It was not shown that a change of scanner changes the decision more than a repeat on the same scanner."

In our simulations, nine people show a difference as large as that between the two study sites in 66% to 85% of studies, and one between 30% and 60% in only 11% or 12%.

## 4. The same place
**Why.** Is what the tool marks in a healthy brain noise, or something in that brain that one scan shows more than another?

**What.** Two scans of one person are aligned through the centers of their brain structures, as a rigid body. A mark of at least 3 mm is "marked again" when a voxel
marked in the other scan, in a component of any size, lies within 3 mm of it. The share of marks marked again is given for pairs of the four scanners (first
sessions), for pairs of sessions on one scanner, and, as a yardstick, for pairs of two people on two scanners (aligned with 12 parameters): mean over the people
with a 95% interval; by zone and by size; and with 5 mm instead of 3. An alignment that leaves a median distance above 2 mm between the same structures is left out
and counted.

- Half or more of the marks, mean over the people, marked again on another scanner: "Most marks lay in the same place on another scanner."
- Fewer: "Most marks were not marked again on another scanner."

The program was tried on maps whose decisions were known: in the 29 people of the study with two visits, all 50 years or older, 93.5% of the marks of one visit were marked
again at the other, and 28% in the map of another person.

## 5. The zone rule against removal at random
**Why.** The rule lowers the proportion partly because it removes marks, wherever they lie. In the study it left 15.6% with the pattern, and removing as many marks at
random in each person left 26.8%; in the Bonn controls (counted on December 24, after their results were known) 9.2% and 19.9%.

**What.** For FLAMeS on each scanner (first sessions) and in the groups A and B: the proportion as produced, with the rule, and with as many marks removed at random in
each person (400 repeats, seed 7).

## 6. Contact in millimeters
**Why.** "Touches" means one voxel of the FLAIR image, which measures 0.49 mm in plane at Leipzig and 1 mm at NIMH, so the same rule was stricter at Leipzig. With contact
within 1 mm along each axis, 25 of 74 healthy adults younger than 50 met the pattern at Leipzig instead of 20, against 65 of 73 at NIMH, where nothing
changes (`contact.py`, `contact.jsonl`; counted on December 24). The images of part A measure 0.6 × 0.47 × 0.47 mm.

**What.** The reading of part A is repeated with contact within 1 mm in Stockholm, against 37 of 121 at the three Siemens sites and 28 of 32 at NIMH, counted in
the same way. If the reading is another one, the two are given together.

## 7. The newer tool in people with MS
**Why.** A tool that marks little stays below the margin without being better.

**What.** TimeLesSeg is run on 53 people with MS to check its installation. Of the 51 whose expert map meets the pattern, how many meet it on its map (exact 95% CI),
next to FLAMeS (49 of 51). Below 75%, the limit of the study for people with MS, any statement that TimeLesSeg stayed below the margin will carry this
number in the same sentence.

## 8. A correction
GROUPS_PLAN.md gives NIMH at 19 to 30 years as 24 of 28. That count left out the four people aged 30 by mistake; with them it is 28 of 32 (87.5%; 95% CI 71.0 to 96.5). The
ages of the other sites include 30. The readings of part A use 28 of 32, and the planned comparison is given next to them. The plan names no reading for a proportion higher
than that of NIMH; if that is found, it will be said.

## When
Items 1 and 2 of the scanner plan are counted with its primary analysis. Items 3, 4, and 5 use FLAMeS alone and are counted once, when FLAMeS has finished on the 164 scans.
The rest is counted with the groups plan.

## What had been seen
When this note was written, no decision of any scan of either plan had been looked at, except the nine of the GE MR750 declared in the scanner plan. At the last count, 14 of the 80 scans of its
primary set had been processed on the free machines; their results had not been downloaded. The drawings of part C had been counted on December 23, as that part allows.

## Sealed with this note
`PLANS_NOTE_2026-12-24.sha256` holds the SHA-256 of this file, of `beside.py` and `marks.py`, of their tests `test_beside.py` and `test_marks.py`, and of `contact.py` with its rows
`contact.jsonl`, and carries the timestamp. The sentences of the article for every possible reading of the two plans were written again with these counts and sealed the same night, before
any result was seen; they will be published with the results, under the same seal.
