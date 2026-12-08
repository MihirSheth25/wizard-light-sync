import json
import os
import socket
import sys
import tempfile
import threading

import pytest

# wiz_core creates its settings folder on import, so point it somewhere throwaway first
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="wizard-tests-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import wiz_core as W  # noqa: E402


class FakeBulb(threading.Thread):
    """Answers getPilot and applies setPilot on 127.0.0.1, like a light would."""

    def __init__(self):
        super().__init__(daemon=True)
        self.state = {"state": True, "dimming": 50, "temp": 2700}
        self.received = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.1)
        self.port = self.sock.getsockname()[1]
        self.running = True

    def run(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(4096)
            except OSError:
                continue
            msg = json.loads(data.decode())
            self.received.append(msg)
            if msg["method"] == "getPilot":
                reply = {"method": "getPilot", "result": self.state}
                self.sock.sendto(json.dumps(reply).encode(), addr)
            elif msg["method"] == "setPilot":
                self.state.update(msg["params"])


@pytest.fixture
def bulb(monkeypatch):
    fake = FakeBulb()
    monkeypatch.setattr(W, "WIZ_PORT", fake.port)
    fake.start()
    yield fake
    fake.running = False
    fake.join(1)
    fake.sock.close()
