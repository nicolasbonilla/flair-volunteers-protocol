# Region check by the author (written 2026-12-24, before any mark was shown)

This check changes nothing in the study, its protocol, or its other plans. It was added after the results were known.

## Why
In the study, software decided in which region each mark lies: the labels of SynthSeg, computed on the T1-weighted image and moved to the FLAIR image. No person
compared those regions with the images, and the article says so among its limitations. The main result could then come from the regions and not from the marks. This
check has a person assign them again, without seeing what the software said. It covers one tool, FLAMeS, at the two sites of the primary analysis, and nothing else.

## What is asked
Where is the mark? One answer of five:

1. It touches a lateral ventricle, or lies in it. All parts of the lateral ventricles count, with their occipital and temporal horns; the third and the fourth
   ventricle do not. The septum pellucidum, the choroid plexus, and a closed horn, as far as its line can be followed from the open ventricle, count as ventricle.
2. It touches the cerebral cortex, or lies in it. The insula, the cortex of the midline, and the parahippocampal gyrus count; the hippocampus, the amygdala, and the
   deep gray nuclei do not.
3. Both of these, even if in different slices.
4. At least half of it lies in the brainstem, the cerebellum, or the cerebellar peduncles, whatever else it touches.
5. None of these: it is in contact with neither, whatever lies in between.

**Touching** means that in at least one slice, in any of the three planes, the outline is in contact with the ventricle or the cortex, with nothing between them: no white
matter, no gray nucleus, no fluid. Both contacts are always looked for. A contact that cannot be seen is no contact, and the answer is then flagged as doubtful. These are the
regions of the study put into words. Whether the mark is a lesion is not asked.

**The FLAIR image decides.** The T1-weighted image only helps to recognize the anatomy: it was aligned with the calculation that also moved the regions of the software, so a reader who
relied on it would repeat an error of that calculation. Where the two do not agree, the FLAIR image counts. Each answer records which image was on the screen and
whether the T1-weighted image was seen.

## Who answers, and what is shown
**The reader is the author of the study:** a physicist, not a physician, who knows its results and develops MSTool-AI. This is a check of anatomy, not the reading of an expert.
The program that shows the marks is published with this plan, and the images are open, so that a physician can repeat it.

**The window** (`region_check_window.py`) shows one mark at a time, in the order drawn: the FLAIR image on its own grid, in three planes, with the outline of that mark along the edges of its
voxels, and, on request, the T1-weighted image. It does not show the regions given by the software, the person, the site, the other marks, or any count. The site cannot be hidden:
the voxels and the look of the images of the two sites are different. Every answer is stored with its time; nothing is removed, and the last answer to a mark is the one that counts. The
author can go back only within the block being read.

**What depends on the word of the author.** The regions given by the software are public (`results/brightness_healthy.json`), and with the program of the draw the order can be rebuilt. The
author will not look up any mark, nor discuss one with anybody or with the AI system, before finishing.

## Which marks
Every FLAMeS mark of at least 3 mm in the first scan of the 147 healthy adults younger than 50 of the primary analysis: 789 marks in 131 people (58 of 74 at Leipzig and 73 of 73
at NIMH). The other 16 people have none and cannot meet the pattern.

- **Block 1:** 20 people per site drawn at random (`region_check_draw.py`, seed 20261224), with 239 marks in random order. Thirty of these marks, also drawn at random, are shown a second
  time, 106 to 154 places later.
- **Blocks 2 to 8:** the other 91 people in the same random order, 12 to 14 per block, with 550 marks.

The author may stop at any time after block 1 and sees no count before stopping. Only complete blocks are counted; the answers of an unfinished block are published, not counted.
Without block 1, nothing is counted. With block 8, the answers cover the 147 people and nothing has to be estimated. Six marks of people aged 50 years or older come before block 1 as practice,
chosen so that they differ in the region given by the software; they are shown without correction and are not counted.

## What is counted
Once, after the author has declared in the window that the reading is finished and the file of answers has been timestamped (`region_check.py`). The AI system that runs the count does
not open the answers before.

1. **Main count.** The brain DIS pattern of each person read, with the regions of the author and with those of the software: how many people meet it with each, how many lose
   it, and how many gain it. From this, the proportion of the 147 with the pattern when the author assigns the regions, with its 95% confidence interval: exact if everybody
   was read; if not, the proportion of the study (85 of 147) plus the mean change in the people drawn, weighted by site, with the exact interval for the number of people that would give the
   same variance as the 147 people and the draw together.
2. The same with every mark counted for one region only, periventricular if it touches both (the strict count of the article).
3. Both counts at each site, and the main count in block 1 alone.
4. For each region: the marks that the software placed there, those that the author placed there, those that both did, and Cohen's kappa with a 95% interval from people drawn with
   replacement (10,000 draws). Also, of the marks that the software placed in no region, how many the author placed in one.
5. Doubtful answers: both counts again with the regions of the software for these marks, and with these marks in no region.
6. The 30 marks shown twice: how many received the same answer.

## What the article will say
- **In every case:** the abstract and the Results give the proportion of the 147 with the regions of the author; the Results also give the people who lost and gained the pattern, the
  proportion with the strict count, and the profession of the reader; the supplement gives the rest. The sentence on this limitation is rewritten with them, and the answers are published mark by mark.
- **"Above the margin"** is written of the main count only if the lower limit lies above 12% both with the answers as given and with the doubtful marks in no region. If not, the abstract and the
  conclusion say that, with the regions assigned by the author, the proportion was not shown to exceed the margin. The same rule holds, separately, for the strict count in the Results.
- **If the decision changed in one tenth of the people read or more:** the conclusion also says that the regions given by the software are a source of error of their own.
- **If fewer than 24 of the 30 marks shown twice received the same answer:** the article gives the counts and says that the reading was not consistent enough to support anything.
- **Staying above the margin does not show that the regions are right:** it would also happen with half of the contacts rejected (next section). The supplement says so.

If block 1 is not finished when the article is sent, the article will say that the check was planned and not finished.

## What block 1 can show
Simulation with the marks of the study and a made-up reader (`power_region_check.py`, 2,000 draws per row):

| Contacts of the software that the reader rejects | Contacts that the reader adds | True proportion with the pattern | People read whose decision changes | Interval contains the true proportion | Lower limit above the margin |
|---|---|---|---|---|---|
| none | none | 57.8% | 0% | 99.9% | 100% |
| 10% | 5% | 58.1% | 6.1% | 99.0% | 100% |
| 25% | none | 50.2% | 8.7% | 98.9% | 100% |
| 25% | 5% | 54.0% | 10.7% | 98.6% | 100% |
| 50% | none | 38.7% | 21.4% | 97.2% | 99.2% |
| 65% | none | 28.8% | 32.2% | 98.0% | 76.5% |
| 75% | none | 19.9% | 40.6% | 96.9% | 29.2% |
| 83% | none | 12.6% | 48.6% | 97.1% | 4.0% |
| 90% | none | 5.8% | 55.9% | 96.5% | 0% |

The comparison with the margin therefore only notices regions that are wrong very often. The number of decisions that change is the more telling count, and for that reason it is always given.

## What had been seen
When this plan was written, no mark had been shown for this check. The author had read the article with all its results, with the number of marks per region and per site, and had been
given images with marks or outlines of some people of the study (Fig. 3, Supplementary Figs. 1 to 3, the four images behind the zone rule, and the scans set aside); some of
these people may be among those drawn. The regions given by the software to every mark have been public since December 23. The window was tested with made-up images, with a scan of another data set, and with the
practice marks. The plan was corrected once, before any mark was shown, after a critical reading by a separate session of the AI system.

## Sealed with this plan
`REGION_CHECK_2026-12-24.sha256` holds the SHA-256 of this file; of the programs that draw the marks, prepare the images, show them, and count the answers, with their tests and the simulation; of the
sentences prepared for each result (`article/region_text.py`); of the regions given by the software (`results/brightness_healthy.json`); and of the order of the marks (`region_check_order.csv`). It carries the timestamp. The
order says to which person each mark belongs; it will be published with the answers.

If the window fails, it is repaired without touching the order or the answers, and both versions are published.
