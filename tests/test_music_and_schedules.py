import numpy as np
import pytest

import wiz_core as W


def test_silence_has_no_beat():
    result = W.MusicAnalyzer().analyze(np.zeros(1024), now=1.0)
    assert result["level"] == 0.0
    assert not result["kick"] and not result["onset"]


def test_bass_tone_reads_as_bass():
    t = np.arange(2048) / 44100
    tone = lambda hz: 0.3 * np.sin(2 * np.pi * hz * t)
    analyzer = W.MusicAnalyzer()
    # each band is scaled against its own recent peak, so hear all three first
    analyzer.analyze(tone(100) + tone(1000) + tone(4000), now=1.0)
    bass, mid, treble = analyzer.analyze(tone(100), now=1.1)["bands"]
    assert bass > 0.9
    assert mid < 0.1 and treble < 0.1


def test_tempo_follows_steady_kicks():
    rhythm = W.RhythmTracker()
    for i in range(16):
        rhythm.update(10.0 + i * 0.5, kick=True, loud=True)   # 120 beats per minute
    assert rhythm.bpm == pytest.approx(120, abs=3)


def test_schedule_words():
    assert W.days_text([0, 1, 2, 3, 4]) == "Weekdays"
    assert W.days_text([6, 5]) == "Weekends"
    assert W.days_text([0, 2]) == "Mon, Wed"
    assert W.time_text("00:05") == "12:05 AM"
    assert W.time_text("13:30") == "1:30 PM"
    assert W.action_text({"action": "Wake-up fade", "value": {"minutes": 20}}) == "Wake-up fade over 20 min"
