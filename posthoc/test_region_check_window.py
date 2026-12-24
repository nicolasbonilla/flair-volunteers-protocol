"""Tests of what the window draws and stores, with made-up images. Run: pytest posthoc/test_region_check_window.py"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
rw = pytest.importorskip("region_check_window", exc_type=ImportError)                    # it needs a screen toolkit (tkinter), which not every machine has

SHAPE, SIDES = (40, 50, 30), (0.5, 0.5, 1.0)


@pytest.fixture()
def scan(tmp_path):
    """Gray everywhere; one bright block to the right of the person, in front, and at the top; the marks are that block and one voxel elsewhere."""
    x = np.full(SHAPE, 100, np.uint8)
    x[30:34, 40:46, 24:26] = 190
    block, single = np.argwhere(x == 190), np.array([[5, 5, 5]])
    marks = np.concatenate([np.c_[np.zeros(len(block), int), block], np.c_[[1], single]]).astype(np.int16)
    f = tmp_path / "abc.npz"
    np.savez_compressed(f, flair=x, t1=255 - x, marks=marks, sides=np.array(SIDES, np.float32), flair_levels=np.array([30, 110, 100], np.int16), t1_levels=np.array([20, 100, 155], np.int16))
    return rw.Scan(f)


def picture_only(yes):
    """Without the ticks and the bar of slices on the edges."""
    yes = yes.copy()
    yes[:12], yes[-12:], yes[:, :12], yes[:, 370:] = False, False, False, False
    return yes


def drawn(scan, plane, line, size=(400, 400), mm=0.1, **k):
    voxels = scan.mark(0)
    return np.asarray(rw.draw_plane(scan, voxels, plane, [31, 42, 24], [n / 2 for n in SHAPE], mm, size, line=line, smooth=False, **k)).astype(int)


@pytest.mark.parametrize("plane,across,up", [("axial", (30, 34), (40, 46)), ("coronal", (30, 34), (24, 26)), ("sagital", (40, 46), (24, 26))])
def test_radiological_view_and_outline(scan, plane, across, up):
    u, v, _ = rw.PLANES[plane]
    bright = picture_only(drawn(scan, plane, line=False)[:, :, 0] > 200)
    ys, xs = np.nonzero(bright)
    mm = 0.1
    # the right of the person, or the front, is on the left of the picture; the front, or the top, is up
    left = 200 + (SHAPE[u] / 2 - across[1]) * SIDES[u] / mm
    top = 200 + (SHAPE[v] / 2 - up[1]) * SIDES[v] / mm
    assert xs.max() < 200 and ys.max() < 200
    assert abs(xs.min() - left) <= 1 and abs(ys.min() - top) <= 1
    assert abs(xs.max() + 1 - left - (across[1] - across[0]) * SIDES[u] / mm) <= 1 and abs(ys.max() + 1 - top - (up[1] - up[0]) * SIDES[v] / mm) <= 1
    blue = picture_only((drawn(scan, plane, line=True) == (39, 196, 255)).all(2))
    by, bx = np.nonzero(blue)
    assert abs(bx.min() - xs.min()) <= 2 and abs(bx.max() - xs.max()) <= 2 and abs(by.min() - ys.min()) <= 2 and abs(by.max() - ys.max()) <= 2
    inside = blue[ys.min() + 4:ys.max() - 3, xs.min() + 4:xs.max() - 3]
    assert not inside.any()                                                        # the line runs along the border and nowhere else


def test_no_outline_outside_the_mark(scan):
    a = np.asarray(rw.draw_plane(scan, scan.mark(0), "axial", [31, 42, 10], [20, 25, 15], 0.1, (400, 400))).astype(int)
    assert not picture_only((a == (39, 196, 255)).all(2)).any()


def test_marks_and_first_slice(scan):
    assert len(scan.mark(0)) == 48 and scan.mark(1).tolist() == [[5, 5, 5]]
    assert rw.start_at(scan.mark(1)) == [5, 5, 5] and rw.start_at(scan.mark(0))[2] in (24, 25)


def test_the_t1_image_is_another_image(scan):
    assert drawn(scan, "axial", False, kind="T1")[180, 250, 0] != drawn(scan, "axial", False)[180, 250, 0]


def test_answers_are_only_added(tmp_path):
    f = tmp_path / "answers.jsonl"
    r = rw.Record(f)
    r.add("answer", block=1, position=3, answer=2, doubt=False, seconds=4.0)
    r.add("answer", block=1, position=3, answer=5, doubt=True, seconds=2.0)
    again = rw.Record(f)
    assert again.last[1, 3]["answer"] == 5 and again.last[1, 3]["doubt"] and not again.finished
    again.add("finished")
    lines = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    assert [e["event"] for e in lines] == ["answer", "answer", "finished"] and lines[0]["answer"] == 2 and rw.Record(f).finished


def test_a_power_failure_loses_nothing_else(tmp_path):
    f = tmp_path / "answers.jsonl"
    r = rw.Record(f)
    r.add("answer", block=1, position=3, answer=2)
    with open(f, "ab") as h:
        h.write(b'{"event": "answer", "block": 1, "posi')                                  # the line that was being written
    again = rw.Record(f)
    again.add("answer", block=1, position=4, answer=1)
    assert set(rw.Record(f).last) == {(1, 3), (1, 4)} and len(f.read_text(encoding="utf-8").splitlines()) == 3


def test_every_text_is_there():
    assert set(rw.ANSWERS) == {1, 2, 3, 4, 5} and all(len(a) == 2 for a in rw.ANSWERS.values())
