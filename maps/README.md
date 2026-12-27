# The maps of the study in healthy people

What each program drew, scan by scan, in the healthy people of the study: 944 scans, with the anatomical regions that turn a map into a
decision. The archives are attached to the release [`maps-1.0`](../../../releases/tag/maps-1.0) of this repository.

**These are unreviewed outputs of research programs.** No reader confirmed any mark: a mark must not be read as a lesion. The maps are not for clinical use.

## Archives

| Archive | Scans | Size | Data set (OpenNeuro) | Stored decisions |
|---|---|---|---|---|
| `maps_Leipzig.tar` | 111 | 274 MB | Leipzig Mind-Brain-Body, ds000221 | `results/decisions.csv` |
| `maps_NIMH.tar` | 86 | 87 MB | NIMH healthy volunteers, ds005752 | `results/decisions.csv` |
| `maps_GRAND.tar` | 103 | 100 MB | GRAND, ds007831 | `results/decisions.csv` |
| `maps_PAN_part1.tar` | 165 | 151 MB | Precision Aging Network, ds007522 (with maps_PAN_part2, 300 people and a second visit of 29) | `results/decisions.csv` |
| `maps_PAN_part2.tar` | 164 | 150 MB | Precision Aging Network, ds007522 | `results/decisions.csv` |
| `maps_Bonn_controls_run1.tar` | 85 | 83 MB | Bonn, control people, ds004199 | `posthoc/conf2_run1/rows_run1.jsonl`; a first run of these images, cut short and never counted (`posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md`) |
| `maps_four_other_sets_run1.tar` | 30 | 31 MB | Copenhagen, ds004332; ON-Harmony, scanner GE MR750, ds004712; FreeSurfer Maintenance Dataset, ds004958; Cornell, control people, ds007908 | `posthoc/conf2_run1/rows_run1.jsonl`; a first run of these images, cut short and never counted (`posthoc/CONFIRMATION_v2_NOTE_2026-12-24.md`) |
| `maps_ON-Harmony.tar` | 155 | 94 MB | ON-Harmony, 20 people on six scanners, ds004712 (the nine scans of the GE MR750 processed earlier are in maps_four_other_sets_run1); FLAMeS on all, the other tools on the four scanners of the primary analysis | `posthoc/scanners/rows_scanners.jsonl` |
| `maps_Stockholm.tar` | 45 | 40 MB | Stockholm, ds000201; FLAMeS only | `posthoc/groups/rows_groups.jsonl` |

The maps of the people with multiple sclerosis or epilepsy are not here. Every image comes from a public data set, and the people in it are known only by the code that the data set gave them.

## Files of each scan

Every file is on the grid of the FLAIR image that the provider shares, so it can be laid on it without any change, except the map of WMH-SynthSeg: this program draws on
a grid of its own with 1-mm voxels, in the same space, and the study brought its lesions to the grid of the image with nearest neighbour (`code/decide_person.py`).

| File | What it holds | The lesion label |
|---|---|---|
| `FLAMeS.nii.gz` | lesion map | 1 |
| `LST-AI.nii.gz` | lesion map | 1 |
| `MindGlide.nii.gz` | all the labels of the program | 18 |
| `WMH-SynthSeg.nii.gz` | all the labels of the program (FreeSurfer numbers), on its own 1-mm grid | 77 |
| `SAMSEG.nii.gz` | all the labels of the program inside the brain (FreeSurfer numbers), brought to the FLAIR image with nearest neighbour | 99 |
| `regions.nii.gz` | SynthSeg labels of the T1-weighted image, brought to the FLAIR image with nearest neighbour; lateral ventricles 4, 5, 43, and 44, cortex 3 and 42, brainstem and cerebellum 7, 8, 16, 46, and 47 | |
| `flair_to_t1.lta` | the alignment of the two images (FreeSurfer, `mri_coreg`) | |

Two scans that the registration check set aside, Leipzig sub-010271 and sub-010292, have no map of WMH-SynthSeg: the program had not finished there and, as these scans have no decision,
it was not run again. The images are not here: `scans.csv` gives the SHA-256 of the FLAIR and the T1-weighted image of each scan, and the lists in `worklists/` say where OpenNeuro keeps them.

## What was changed, and what was checked

`posthoc/pack_maps.py` stored every map as 8-bit integers, kept only the geometry in the headers, and set to 0 the labels of SAMSEG outside the brain
(165, 258, and 259), so that no file holds the outline of a head. Then it took every decision again from the packed files, with the frozen programs of the study, and compared
it with the stored row: pattern, regions, number of components, and volume. `decisions_again.csv` gives the comparison of every map. All 4,047 decisions came out the same; the other 191 maps belong to scans that the registration check set aside and have no decision. In 43 scans, the geometry stored in `regions.nii.gz` gave WMH-SynthSeg the same pattern and the same regions but another number of components or another volume (by at most 3 components and 0.26 ml), and the geometry of the FLAIR image itself, read from its header, gave the stored row exactly (`posthoc/pack_maps_geometry.py`): where the centre of a voxel of the image falls exactly between two voxels of the 1-mm grid of this program, the last decimals of the geometry decide which one is taken.

The scans that the registration check set aside are included. Their maps enter no count of the study.

## Licences

The images come from CC0 data sets. The maps of FLAMeS are shared under CC BY-NC 4.0, the licence of its weights; everything else, under CC BY 4.0.
Please cite the program that drew the map that you use and the data set of the image, besides this study; the protocol and the article name them.

The Precision Aging Network asks that every manuscript that uses its data (ds007522; `maps_PAN_part1.tar` and `maps_PAN_part2.tar`) name its members and its funding, with the text of its
[data set page](https://openneuro.org/datasets/ds007522).
