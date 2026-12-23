"""FLAIR signal of one scan by brain region, for item 3 of posthoc/SCANNER_NOTE_2.md. Descriptive: it changes no map and no decision.

Usage: python contrast.py <folder with flair.nii.gz and labels_on_flair.nii.gz> <scan>      prints one line of JSON
For every region of the study's label map (SynthSeg, already on the FLAIR grid) with at least 100 voxels: voxels, median, and quartiles of the FLAIR signal.
Ratios are computed later from these medians: cortex (labels 3 and 42) to cerebral white matter (2 and 41), and lateral ventricles (4 and 43) to it.
"""
import json, sys
from pathlib import Path

import nibabel as nib
import numpy as np

CORTEX, WHITE, VENTRICLES = (3, 42), (2, 41), (4, 43)


def by_region(flair, labels, smallest=100):
    out = {}
    for lab in np.unique(labels[labels > 0]):
        v = flair[labels == lab]
        if v.size >= smallest: q = np.percentile(v, [50, 25, 75]); out[str(int(lab))] = [int(v.size)] + [round(float(x), 4) for x in q]
    return out


def ratio(flair, labels, above, below=WHITE):
    return round(float(np.median(flair[np.isin(labels, above)]) / np.median(flair[np.isin(labels, below)])), 4)


def measure(flair, labels):
    assert flair.shape == labels.shape, (flair.shape, labels.shape)
    return {"cortex_to_white_matter": ratio(flair, labels, CORTEX), "ventricles_to_white_matter": ratio(flair, labels, VENTRICLES), "regions": by_region(flair, labels)}


if __name__ == "__main__":
    s = Path(sys.argv[1]); image = lambda n: np.squeeze(np.asanyarray(nib.load(str(s / n)).dataobj))
    print(json.dumps({"scan": sys.argv[2], **measure(image("flair.nii.gz").astype(np.float64), np.rint(image("labels_on_flair.nii.gz")).astype(np.int32))}))
