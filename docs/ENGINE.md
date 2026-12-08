# Using the engine in your own code

`wiz_core.py` has no interface code, so you can import it from a copy of this repository.
It is **not a published package yet** (see the [roadmap](../ROADMAP.md)), and its functions may change.

It needs `numpy`. Importing it creates a `WiZard` settings folder under `%APPDATA%` if there is none.

## Find lights and set a color

```python
import socket
import wiz_core as W

lights = W.discover_bulbs()                 # {ip: state}
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(0.5)

for ip in lights:
    before = W.bulb_get_state(sock, ip)     # None if the light does not answer
    params, _ = W.color_cmd((255, 80, 0), 60)   # color, brightness in percent
    W.bulb_send(sock, ip, params)
    # later: put the light back
    # W.bulb_send(sock, ip, W.restore_params(before))
```

## Pick a color from a picture

`frame` is a `height x width x 3` array of RGB values from 0 to 255.

```python
left = W.crop_zone(frame, "Left half")
r, g, b, brightness = W.pick_color(left, mode="Vivid", saturation_boost=2.0)   # brightness is 0 to 1
```

## Analyze audio

Feed blocks of mono samples (floats) in order.

```python
analyzer = W.MusicAnalyzer(samplerate=44100)
rhythm = W.RhythmTracker()

result = analyzer.analyze(block, sensitivity=1.0, now=t)
beat = rhythm.update(t, result["kick"], loud=result["level"] > 0.08)
print(beat, rhythm.bpm)
```

## Network details

Lights are controlled with JSON messages over UDP port 38899 on the local network: `getPilot` reads a
light's state and `setPilot` changes it. WiZard is unofficial and this behavior could change with bulb firmware.
