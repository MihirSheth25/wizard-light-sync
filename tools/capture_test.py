"""
Compares the two capture methods on this PC: the normal one (mss / GDI) and Compatibility mode (DXGI).

Run from the WiZard folder:  python tools/capture_test.py
Switch to the game within 8 seconds. For 5 seconds it counts how often each method sees a new picture,
then saves one frame from each method as capture_<method>_<display>.png in the WiZard folder.
"""
import os
import sys
import time

import mss
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from wiz_capture import DxgiCapture  # noqa: E402

STEP = 8


def main():
    print("Switch to the game now. Testing starts in 8 seconds...")
    time.sleep(8)
    grabber = getattr(mss, "MSS", None) or mss.mss
    with grabber() as sct:
        dx = DxgiCapture()
        mons = sct.monitors[1:]
        stats = {(i, m): {"new": 0, "frames": 0, "ms": 0.0, "last": None, "none": 0}
                 for i in range(1, len(mons) + 1) for m in ("normal", "compat")}
        end = time.perf_counter() + 5
        while time.perf_counter() < end:
            for i, mon in enumerate(mons, 1):
                for method in ("normal", "compat"):
                    st = stats[(i, method)]
                    t0 = time.perf_counter()
                    if method == "normal":
                        frame = np.asarray(sct.grab(mon))[::STEP, ::STEP]
                    else:
                        frame = dx.grab(mon, STEP)
                    st["ms"] += (time.perf_counter() - t0) * 1000
                    st["frames"] += 1
                    if frame is None:
                        st["none"] += 1
                        continue
                    if st["last"] is None or not np.array_equal(frame, st["last"]):
                        st["new"] += 1
                    st["last"] = frame.copy()
            time.sleep(0.1)
        for (i, method), st in sorted(stats.items()):
            line = (f"Display {i}, {method:6}: new picture {st['new']:2} of {st['frames']} times, "
                    f"{st['ms'] / max(1, st['frames']):.1f} ms each")
            if st["none"]:
                line += f", no picture {st['none']} times"
            if st["last"] is not None:
                Image.fromarray(st["last"][..., 2::-1]).save(os.path.join(ROOT, f"capture_{method}_{i}.png"))
                line += f", brightness {st['last'][..., :3].mean():.1f}"
            print(line)
        for p in dx.problems():
            print("Problem:", p)
        dx.close()
    print("Saved capture_normal_*.png and capture_compat_*.png in", ROOT)


if __name__ == "__main__":
    main()
