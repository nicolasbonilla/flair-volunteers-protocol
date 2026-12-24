# The regions of every mark with the labels of two other programs (written 2026-12-24, before any of these regions was looked at)

This adds one analysis. It changes nothing in the study, its protocol, or its other plans. It was added after the results were known.

## Why
In the study, the region of a mark depends on one program and on one alignment: SynthSeg labeled the anatomy on the T1-weighted image, and those labels were then moved to the FLAIR image. An error
of either would change which marks touch a ventricle or the cortex. Neither error was measured. The region check by the author (`REGION_CHECK_PLAN.md`) puts a person in the place of
the software for part of the marks. This analysis covers every mark, needs no reader, and measures the alignment.

## What is used
For every scan, the study kept the complete anatomical labels of two other programs. It had run them as lesion tools and had used nothing but their lesions.

| Labels | Computed on | What they share with the labels of the study | What is different |
|---|---|---|---|
| WMH-SynthSeg | the FLAIR image itself | the kind of network, trained with synthetic images | the image; nothing is aligned |
| SAMSEG | the T1-weighted and the aligned FLAIR image, moved to the FLAIR image | the alignment | the method: an atlas fitted to the intensities of the images, not a network |

The marks are those of the study; none is added or removed. The rules are those of `code/regions.py`, with three points that the other labels need:

- WMH-SynthSeg has no separate label for the inferior horns of the lateral ventricles (5 and 44). Its labels are used as they are.
- SAMSEG labels the choroid plexus apart (31 and 63). It counts here as lateral ventricle, as in the labels of the study, which do not separate it.
- Voxels that these programs label as lesion (77 and 99) are neither ventricle nor cortex. For the infratentorial rule only (at least half of the mark in the brainstem or cerebellum), they
  take the label of the nearest voxel that is not lesion.

If a set of labels has fewer than 100 voxels of lateral ventricles or 1,000 of cerebral cortex in a scan, it has failed in that scan. Failures are reported and never counted as negative.

## What is counted
Once (`region_labels.py`), in the 147 people of the primary analysis and the 76 Bonn controls that entered their estimate. Before anything is counted, the program assigns the regions with the
labels of the study and stops unless every scan gives the stored decision and the stored number of marks.

1. **Main count:** FLAMeS in the 147 people. How many meet the pattern with each set of labels, with the exact 95% confidence interval; how many lose it and how many gain it against the labels of the
   study; and the same at each site.
2. The same with every mark counted for one region only, periventricular if it touches both (the strict count of the article).
3. In how many people the three sets of labels give the same decision, and how many meet the pattern with all three.
4. For each region: the marks placed there with the labels of the study, with the other labels, and with both, and Cohen's kappa with a 95% interval from people drawn with replacement (10,000 draws).
5. **The alignment:** how far the lateral ventricles of the study's labels would have to be moved to overlap best with those that WMH-SynthSeg drew on the FLAIR image (in whole voxels, up to 6 mm along each
   axis), and their Dice coefficient as they are; the same for the cerebral cortex; by site. A distance can come from the alignment or from either program.
6. Descriptive: the other four tools in the 147 people, and FLAMeS in the Bonn controls. When WMH-SynthSeg or SAMSEG is the tool, the marks and one of the sets of labels come from the same program.

## What the article will say
- **In every case:** the Results give the proportion of the 147 with each set of labels and the number of decisions that changed; a supplementary table gives the rest; and the limitations mention it.
- **"Above the margin"** is written only if the lower limit is above 12% with both sets, that is, with 27 or more of 147 people. If not, the abstract and the conclusion say with which labels the
  proportion was not shown to exceed the margin. The same rule holds, separately, for the strict count in the Results.
- **If the decision changed in one tenth of the people or more with either set:** the conclusion also says that the decision for one person depends on the program that draws the regions.
- **Agreement does not show that the regions are right:** the three programs could share an error. The supplement says so.
- This analysis is reported whatever the region check by the author gives, and the reverse.

## When
The regions are assigned on a free machine once this plan is public (`cloud/region_labels_kernel.py`). The count is run after the author has finished the region check or, if that check is not finished, when
the rest of the article is ready to be sent, so that no result of this analysis can reach the author during the reading. Until then nobody, and not the AI system either, looks at more than the number of scans and of errors.

## What had been seen
The regions given by the labels of the study are known and public. Of the other labels, only this had been seen when the plan was written: which numbers the files of one scan contain (Leipzig, sub-010263). The program was
tried with artificial heads and with eight people from Copenhagen who are not counted here. In those trials only four things were looked at: the time, the errors, the repetition of the stored decisions
(20 of 20 in the four people checked), and the comparison with a second program, written separately, which gave the same regions for their 231 marks with each of the three sets of labels.

The idea came on the same day, while the region check was being prepared: its T1-weighted image repeats the alignment of the study, and only a set of labels drawn on the FLAIR image can test it in every mark.

## Sealed with this plan
`REGION_LABELS_2026-12-24.sha256` holds the SHA-256 of this file, of the program and its test, of the program for the free machine, of the sentences prepared for each result
(`article/region_labels_text.py`) and their test, and of the files with the stored decisions. It carries the timestamp.
