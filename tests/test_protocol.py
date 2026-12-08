import socket
import time

import wiz_core as W


def client():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.5)
    return sock


def test_read_set_and_restore(bulb):
    with client() as sock:
        before = W.bulb_get_state(sock, "127.0.0.1")
        assert before["temp"] == 2700
        params, _ = W.color_cmd((10, 20, 30), 60)
        W.bulb_send(sock, "127.0.0.1", params)
        after = W.bulb_get_state(sock, "127.0.0.1")
    assert (after["r"], after["g"], after["b"], after["dimming"]) == (10, 20, 30, 60)
    assert W.restore_params(before) == {"state": True, "dimming": 50, "temp": 2700}


def test_restore_off_and_scene():
    assert W.restore_params(None) is None
    assert W.restore_params({"state": False, "dimming": 80}) == {"state": False}
    scene = {"state": True, "sceneId": 5, "speed": 100, "dimming": 40, "temp": 0}
    assert W.restore_params(scene) == {"state": True, "dimming": 40, "sceneId": 5, "speed": 100}


def test_speed_only_sent_for_moving_scenes():
    assert "speed" in W.scene_cmd(5, 80, 120)[0]       # Fireplace moves
    assert "speed" not in W.scene_cmd(11, 80, 120)[0]   # Warm white is static
