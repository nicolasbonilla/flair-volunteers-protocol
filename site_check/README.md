# Check a lesion program at your own site

The study found that the unreviewed maps of five public programs often place healthy adults in the brain part of dissemination in space (DIS) of the 2024 McDonald criteria,
and that the proportion found at one site does not tell what will happen at another. `site_check.py` repeats that check with your scanner, your protocol, and your program.

**What you need.** FLAIR and T1-weighted images of healthy volunteers younger than 50 years, as in the study, taken with the protocol used for patients, and of some people with known MS. The lesion
map of your program for each. No image leaves your computer.

**1. Prepare each scan.** The anatomy comes from SynthSeg on the T1-weighted image, moved to the FLAIR image. In the study, with FreeSurfer 8:

```
mri_synthseg --i t1.nii.gz --o t1_synthseg.nii.gz
mri_coreg --mov flair.nii.gz --ref t1.nii.gz --reg flair_to_t1.lta
mri_vol2vol --mov flair.nii.gz --targ t1_synthseg.nii.gz --lta flair_to_t1.lta --inv --nearest --o labels_on_flair.nii.gz
```

The lesion map must be on the grid of the FLAIR image, with 0 for background and one other number for lesion.

**2. List them** in a table `people.csv`:

```
person,group,flair,anatomy,lesions
01,healthy,01/flair.nii.gz,01/labels_on_flair.nii.gz,01/lesions.nii.gz
02,ms,02/flair.nii.gz,02/labels_on_flair.nii.gz,02/lesions.nii.gz
```

**3. Run** `python site_check.py people.csv rows.csv` (Python 3.11 with the packages of `requirements.txt`).

**How to read it.** The margin of 12% is the upper limit for healthy people read by blinded human readers (4 of 82; Gabelic et al. 2014). Four of 10 volunteers in the pattern are enough to show a
proportion above it. None of 29 makes a proportion above it unlikely. A scan whose ventricles are not dark on the FLAIR image after the alignment is a failure, never a negative.

**What it does not show.** It is a proposal, not a validated test and not a medical device. A proportion below the margin does not show that the program is safe in people referred for
suspected MS. Healthy people alone are not enough either, because a program that marks nothing would pass: look at how many maps of people with known MS meet the pattern and how many are empty.
Whatever the result, a mark is not a lesion until a reader has confirmed it.

Tests on artificial heads: `python -m pytest site_check`. On eight stored scans of the study (six decisions and two that failed the registration check), it gave the stored result in all eight.
