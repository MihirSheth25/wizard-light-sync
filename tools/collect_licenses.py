"""
Gathers what must ship next to WiZard.exe into the release folder: WiZard's own LICENSE and
THIRD_PARTY_NOTICES.md, and the license files of every package the .exe bundles.

Run from the project folder after building the .exe:  python tools/collect_licenses.py
The installer (installer/wizard.nsi) and the release zip are made from this folder.
"""

import importlib.metadata as m
import os
import pathlib
import shutil
import sys

PACKAGES = ["mss", "numpy", "pillow", "pystray", "pywebview", "soundcard", "pythonnet", "clr_loader",
            "bottle", "proxy_tools", "typing_extensions", "cffi", "pycparser", "six"]


def main():
    project = pathlib.Path(__file__).resolve().parent.parent
    os.chdir(project)
    root = pathlib.Path("release")
    out = root / "licenses"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        if pathlib.Path(name).exists():
            shutil.copy(name, root / name)
        elif not (root / name).exists():
            print(f"Missing {name}: copy it from the repository into the project folder first.")
    for d in PACKAGES:
        try:
            files = m.files(d) or []
        except m.PackageNotFoundError:
            continue
        for f in files:
            if "LICENSE" in f.name.upper() or "COPYING" in f.name.upper():
                shutil.copy(f.locate(), out / "_".join(f.parts))   # full path in the name keeps them apart
    shutil.copy(pathlib.Path(sys.base_prefix) / "LICENSE.txt", out / "python_LICENSE.txt")
    if pathlib.Path("dist/WiZard.exe").exists():
        shutil.copy("dist/WiZard.exe", root / "WiZard.exe")
    print(f"{len(list(out.iterdir()))} license files collected in {out}")


if __name__ == "__main__":
    main()
