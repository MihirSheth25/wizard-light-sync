# Roadmap

WiZard is a young project. This is the plan for the next six months, in order. Everything below is
**planned, not built**, and dates may move.

| Month | Goal | Done when |
| --- | --- | --- |
| 1 | **Engine as a library.** Move bulb control, screen analysis and audio analysis into a package, with no app settings or interface code in it. | A first release is on PyPI and WiZard itself uses it. ([#1](https://github.com/MihirSheth25/wizard-light-sync/issues/1)) |
| 2 | **Device layer and simulator.** One interface for "find lights, read state, set color", with WiZ as the first driver and a simulated bulb for testing. | The sync engines no longer send WiZ messages directly. ([#2](https://github.com/MihirSheth25/wizard-light-sync/issues/2), [#3](https://github.com/MihirSheth25/wizard-light-sync/issues/3)) |
| 3 | **Govee driver** over Govee's local (LAN) control. | A WiZ bulb and a Govee lamp follow the same screen sync. ([#4](https://github.com/MihirSheth25/wizard-light-sync/issues/4)) |
| 4 | **Plugins** for device drivers and lighting effects. | A new effect can be added without editing WiZard's code. ([#5](https://github.com/MihirSheth25/wizard-light-sync/issues/5)) |
| 5 | **Smarter sync.** Recognize song sections and large on-screen changes. | Measured against the current styles with no noticeable rise in CPU use. ([#6](https://github.com/MihirSheth25/wizard-light-sync/issues/6)) |
| 6 | **Home Assistant integration** and API documentation. | Sync can be started and stopped from Home Assistant on the local network. ([#7](https://github.com/MihirSheth25/wizard-light-sync/issues/7)) |

## Principles

- Local first: no cloud service or account is needed to control a light.
- Light on the PC: sync should not get in the way of a game.
- MIT licensed.

Ideas and device reports are welcome in the [issues](https://github.com/MihirSheth25/wizard-light-sync/issues).
