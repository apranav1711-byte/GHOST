"""Regression checks for textured stereo, including real video encoding and decoding."""
from base64 import b64decode
import cv2
import numpy as np
import pytest

from surface import Depth, Scan, export_html, horizontal_shift, make_replay, schedule
from test_stereo import PROFILE, camera, make_clip


def texture():
    return np.random.default_rng(38).integers(0, 256, (252, 448, 3), dtype=np.uint8)


@pytest.mark.parametrize("offset", [12, -9])
def test_depth_sign_and_missing_pixels(offset):
    solver = Depth((448, 252), 25)
    a = texture()
    b = np.roll(a, -offset, axis=1)
    mask = np.ones(a.shape[:2], np.uint8)
    mask[:, 200:260] = 0
    left, right = solver.compute((a, b), (None, mask))
    for image in (left, right):
        codes = image[20:-20, 60:160].astype(float)
        assert np.mean(codes > 0) > .96
        assert np.median((codes - 1) / 4 + solver.low) == pytest.approx(offset, abs=.25)
    assert not right[:, 200:260].any()
    assert not left[:, 200+offset:260+offset].any()
    blank = np.zeros_like(a)
    assert not np.any(solver.compute((blank, blank), (None, None)))


def test_rig_orientation():
    a = texture()
    b = np.roll(a, -32, axis=1)
    assert horizontal_shift(a, b) == 32
    with pytest.raises(ValueError, match="order"):
        horizontal_shift(b, a)
    with pytest.raises(ValueError, match="rectified"):
        horizontal_shift(a, np.roll(b, 8, axis=0))


def test_timeline_mixed_rates_and_dropouts():
    def scan(times):
        return Scan(times, (1280, 720), None, None, set())

    a = scan(np.arange(120)/60)
    b = scan(np.arange(60)/30)
    pairs, _ = schedule([a, b], True, 0, 1)
    assert len(pairs) == len({j for _, j, _ in pairs}) == 12
    assert all(j is not None and dt < .017 for _, j, dt in pairs)
    b.times = b.times[(b.times < .4) | (b.times > .6)]
    pairs, _ = schedule([a, b], True, 0, 1)
    assert pairs[6][1:] == (None, None)
    with pytest.raises(ValueError, match="overlap"):
        schedule([a, b], True, 5, 1)


def test_calibrated_clip_and_embedded_colour(tmp_path):
    paths = [tmp_path/"a.mp4", tmp_path/"b.mp4"]
    for path, angle, offset in zip(paths, (-10, 12), (0, 6)):
        make_clip(path, camera(angle), offset, texture())
    views = [dict(profile=PROFILE, patch=[.034, .06])]*2
    data = make_replay(paths, views, duration=.6, credit="</script>test")
    assert data["supported"] >= 6
    f = data["frames"][0]
    assert f["pts"][1]-f["pts"][0] == pytest.approx(.2)
    assert data["metric"]["baseline"] == pytest.approx(2*520*np.sin(np.deg2rad(11)), abs=3)

    def unpack(blob):
        return cv2.imdecode(np.frombuffer(b64decode(blob), np.uint8), cv2.IMREAD_COLOR)

    assert unpack(f["src"][0]).shape == (720, 1280, 3)
    assert unpack(f["rgb"][1]).shape == (540, 960, 3)
    w, h = data["depthSize"]
    mask, hi, lo = cv2.split(unpack(f["depth"]))
    assert mask.shape == (h, 2*w)
    assert np.mean(mask > 0) == pytest.approx(f["coverage"], abs=.001)
    # At the first flash the moving textured plane is about 35 mm above the mat.
    code = hi.astype(float)*256 + lo
    disp = (code-1)/4 + data["minimum"]
    m = data["metric"]
    z = m["focal"]*w/data["size"][0]*m["baseline"]/(disp + data["pivot"])
    roi = np.s_[h//2-12:h//2+12, w//2-12:w//2+12]
    assert np.median(z[roi][mask[roi]>0]) == pytest.approx(m["convergence"]-35, abs=5)
    html = export_html(data)
    assert "__CLIP__" not in html and "</script>test" not in html
    assert f["depth"] in html and f["src"][0] in html
