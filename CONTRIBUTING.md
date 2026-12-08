# Contributing

Bug reports, device reports and pull requests are welcome.

## Reporting a problem

Open an issue with your Windows version, WiZard version, bulb model and the steps that lead to the problem.
Remove IP addresses and other personal details from anything you paste.

## Running from source

WiZard runs on Windows. In PowerShell, from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python wizard.py
```

To work on the interface in a browser, run `python tools\dev_server.py` and open http://127.0.0.1:8765.
It uses the real app logic and your real settings, so it controls your real lights.

## Tests

The tests need no bulbs.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Code layout

See [Project layout](README.md#project-layout). To use the engine in your own code, see [docs/ENGINE.md](docs/ENGINE.md).

## Pull requests

- Keep each pull request to one change and say how you checked it.
- Add or update tests for changes to `wiz_core.py` or `wiz_controller.py`.
- If you change a sync hot path, include `python tools\benchmark.py` results from before and after.
- Do not add code, artwork or fonts from other companies' apps.

By contributing, you agree that your work is released under the [MIT License](LICENSE).
