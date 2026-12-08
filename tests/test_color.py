import numpy as np
import pytest

import wiz_core as W


def solid(rgb, h=40, w=60):
    return np.full((h, w, 3), rgb, dtype=np.uint8)


@pytest.mark.parametrize("mode", W.COLOR_MODES)
def test_solid_red_stays_red(mode):
    r, g, b, brightness = W.pick_color(solid((200, 0, 0)), mode)
    assert (r, g, b) == (255, 0, 0)
    assert brightness == pytest.approx(200 / 255, abs=0.01)


def test_black_is_black():
    assert W.pick_color(solid((0, 0, 0))) == (0, 0, 0, 0.0)


def test_halves():
    frame = solid((255, 0, 0))
    frame[:, 30:] = (0, 0, 255)
    assert W.pick_color(W.crop_zone(frame, "Left half"))[:3] == (255, 0, 0)
    assert W.pick_color(W.crop_zone(frame, "Right half"))[:3] == (0, 0, 255)


def test_custom_area():
    frame = solid((0, 0, 0), h=100, w=200)
    assert W.crop_zone(frame, "Custom area", [0.5, 0.0, 1.0, 0.5]).shape == (50, 100, 3)
    assert W.crop_zone(frame, "Custom area", [0.5, 0.5, 0.5, 0.5]) is frame   # too small: whole screen
    assert W.valid_area("nonsense") is None


def test_black_bars_removed():
    frame = solid((0, 0, 0), h=100, w=100)
    frame[20:80] = (120, 120, 120)
    assert W.strip_black_bars(frame).shape == (60, 100, 3)


def test_behavior_values_are_clamped():
    clean = W.valid_behavior("stop", {"kind": "white", "dim": 500, "kelvin": 100})
    assert clean == {"kind": "white", "dim": 100, "kelvin": W.MIN_KELVIN}
    assert W.valid_behavior("on", {"kind": "off"}) is None
