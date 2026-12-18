"""Preflight reports on the same synthetic phone clips used by the reconstruction tests."""
import numpy as np

from preflight import check
from test_stereo import PROFILE, camera, make_clip


def test_good_clip_passes(tmp_path):
    path = tmp_path/"a.mp4"
    make_clip(path, camera(-10), 0, np.random.default_rng(1).integers(0, 256, (252, 448, 3), dtype=np.uint8))
    report = check(path, PROFILE, [.034, .06])
    text = " ".join(i["text"] for i in report["items"])
    assert report["ok"], text
    assert "Three flashes at 0.17, 1.17, 2.33 s" in text
    assert "mm above the mat" in text


def test_problems_are_reported(tmp_path):
    path = tmp_path/"a.mp4"
    make_clip(path, camera(-10), 0)
    wrong = dict(PROFILE, size=[1920, 1080])
    report = check(path, wrong, [.5, .5])
    failed = [i["text"] for i in report["items"] if i["level"] == "fail"]
    assert not report["ok"]
    assert any("calibration resolution" in t for t in failed)
    assert any("contrast" in t for t in failed)
