"""run_rules_scanners.py on artificial heads: the frozen rule and the size cut give the answers known beforehand. No person is involved."""
import json, os, subprocess, sys, tarfile
from pathlib import Path

import nibabel as nib
import numpy as np

HERE = Path(__file__).resolve().parent
CODE = Path(os.environ.get("P1_CODE", HERE.parent / "code"))
ZONES = Path(os.environ.get("P1_ZONES", HERE / "zones.py"))
RUN = Path(os.environ.get("P1_RUN", HERE / "run_rules_scanners.py"))
sys.path.insert(0, str(CODE))
import phantom  # noqa: E402

EYE = np.eye(4)


def scan(folder, name, sites, radius=2.0):
    """One <scan>.tgz: every tool draws the same lesions, with its own number."""
    folder.mkdir(exist_ok=True)
    mask = np.zeros(phantom.SHAPE, bool)
    for site in sites:
        mask |= phantom.ball(phantom.LESION_SITES.get(site, site), radius)
    files = {"labels_on_flair.nii.gz": phantom.anatomy()}
    for file, label in (("flames", 1), ("lstai", 1), ("mindglide", 18), ("wmhsynthseg", 77), ("samseg_on_flair", 99)):
        files[f"{file}.nii.gz"] = (mask * label).astype(np.int16)
    with tarfile.open(folder / f"{name}.tgz", "w:gz") as t:
        for file, data in files.items():
            nib.save(nib.Nifti1Image(data, EYE), str(folder / file))
            t.add(folder / file, file)
            (folder / file).unlink()


def test_known_answers(tmp_path):
    masks, out = tmp_path / "masks", tmp_path / "out"
    out.mkdir()
    scan(masks, "beside_the_middle_of_the_ventricle", ("PV", "JC"))
    scan(masks, "at_the_front_tip", ((34, 64, 50), "JC"))                # just in front of the tip of the left ventricle: a cap component
    scan(masks, "nothing", ())
    (tmp_path / "list.tsv").write_text("".join(f"{n}\tx\n" for n in ("beside_the_middle_of_the_ventricle", "at_the_front_tip", "nothing", "not_processed_yet")))
    done = subprocess.run([sys.executable, str(RUN), str(masks), str(CODE), str(ZONES), str(tmp_path / "work"), str(tmp_path / "list.tsv"), str(out)],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    read = lambda name: {(r["scan"], r["tool"]): r for r in map(json.loads, open(out / name))}
    zones, sizes = read("zones_scanners.jsonl"), read("e1_scanners.jsonl")
    assert {s for s, _ in zones} == {s for s, _ in sizes} == {"beside_the_middle_of_the_ventricle", "at_the_front_tip", "nothing"}      # the missing one is no failure
    for tool in ("FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg", "SAMSEG"):
        a, b, c = (zones[(s, tool)] for s in ("beside_the_middle_of_the_ventricle", "at_the_front_tip", "nothing"))
        assert a["status"] == b["status"] == c["status"] == "ok"
        assert (a["pattern"], a["without_both"]) == (True, True)
        assert (b["pattern"], b["without_both"]) == (True, False)       # the zone rule takes the cap component away
        assert (c["pattern"], c["without_both"]) == (False, False)
        assert sizes[("beside_the_middle_of_the_ventricle", tool)]["by_lambda"]["3"] is True
        assert sizes[("beside_the_middle_of_the_ventricle", tool)]["by_lambda"]["15"] is False


def test_another_rule_is_refused(tmp_path):
    other = tmp_path / "zones.py"
    other.write_bytes(ZONES.read_bytes() + b"\n")
    done = subprocess.run([sys.executable, str(RUN), str(tmp_path), str(CODE), str(other), str(tmp_path / "work"), str(tmp_path / "list.tsv"), str(tmp_path)],
                          capture_output=True, text=True)
    assert done.returncode != 0 and "not the frozen rule" in done.stderr
