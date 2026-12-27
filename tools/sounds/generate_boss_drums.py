"""Generate the pulse that runs under every UMR boss fight (sounds/music/boss_drums.ogg, a seamless loop).

Same brief as the mob sounds: no instrument, no metal. It is a giant heartbeat (low thuds), stamping on earth and
hollow wood, and a dark rush of air that swells twice per loop. BossCues plays it on the music volume and raises
its pitch with every phase. The loop is built on a ring: whatever rings past the end comes in at the start.

Usage: python tools/sounds/generate_boss_drums.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from umr_sfx import RATE, highpass, loudness, norm, shaped, thud, ticks, white, write_ogg  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
OUT = ASSETS / "sounds/music/boss_drums.ogg"
BPM = 104.0
BEATS = 16
LENGTH = int(round(BEATS * 60.0 / BPM * RATE))
TARGET_LUFS = -20.0

# (beat, strength): two bars of a heartbeat that stumbles into the next bar, then the same with a run at the end
HEART = [(0, 1.0), (0.5, 0.55), (2, 0.8), (3.5, 0.5), (4, 1.0), (4.5, 0.55), (6, 0.8), (7, 0.6), (7.5, 0.6),
         (8, 1.0), (8.5, 0.55), (10, 0.8), (11.5, 0.5), (12, 1.0), (12.5, 0.55), (14, 0.7), (14.5, 0.6), (15, 0.75), (15.5, 0.85)]
WOOD = [(1, 0.8), (1.75, 0.35), (3, 0.7), (5, 0.8), (5.75, 0.35), (6.5, 0.4), (9, 0.8), (9.75, 0.35), (11, 0.7),
        (13, 0.8), (13.5, 0.4), (13.75, 0.5), (15.25, 0.45), (15.75, 0.5)]


def add(ring: np.ndarray, part: np.ndarray, beat: float, gain: float) -> None:
    """Adds a part at a beat; what reaches past the end of the loop wraps round to its start."""
    at = int(round(beat * 60.0 / BPM * RATE))
    np.add.at(ring, (at + np.arange(len(part))) % len(ring), part * gain)


def air() -> np.ndarray:
    """Dark air: noise filtered on the ring (circular convolution in the spectrum, so it has no seam)."""
    spectrum = np.fft.rfft(white(LENGTH / RATE + 0.01, 4101)[:LENGTH])
    freqs = np.fft.rfftfreq(LENGTH, 1.0 / RATE)
    band = np.exp(-((np.log(np.maximum(freqs, 1.0)) - np.log(170.0)) ** 2) / (2 * 0.55 ** 2))
    noise = norm(np.fft.irfft(spectrum * band, LENGTH))
    swell = 0.25 + 0.75 * np.sin(np.pi * 2 * np.arange(LENGTH) / LENGTH) ** 2
    return noise * swell


def loop() -> np.ndarray:
    ring = np.zeros(LENGTH)
    for i, (beat, strength) in enumerate(HEART):
        add(ring, norm(thud(0.7, 4200 + i, 95, 9, 0.12)), beat, strength)
        add(ring, norm(thud(0.3, 4300 + i, 240, 26, 0.3)), beat, 0.35 * strength)
    for i, (beat, strength) in enumerate(WOOD):
        knock = norm(ticks(0.25, [0.0, 0.006], 420, 260, 4400 + i, 60)) + 0.4 * norm(thud(0.25, 4500 + i, 380, 24, 0.4))
        add(ring, highpass(knock, 120, 2), beat, 0.34 * strength)
    for i in range(BEATS * 2):  # dry earth trickling on every half beat
        dust = shaped(0.09, [(2600, 1500, 1.0)], 4600 + i)
        add(ring, norm(dust * np.exp(-np.arange(len(dust)) / (0.018 * RATE))), i / 2, 0.045 if i % 2 else 0.08)
    ring += 0.3 * air()
    x = np.tanh(1.3 * ring / np.max(np.abs(ring))) * 0.8
    return x * min(1.0, 10 ** ((TARGET_LUFS - loudness(x)) / 20))


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out = write_ogg(OUT, loop())
    path = ASSETS / "sounds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["boss_drums"] = {"category": "music", "sounds": [{"name": "usless_mobs:music/boss_drums", "stream": False}]}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"UMR_SOUND boss_drums seconds={len(out) / RATE:.2f} lufs={loudness(out):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
