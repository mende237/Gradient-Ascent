"""Generate a crisp, unmistakable distress alarm + water plunge WAV SFX for resident casualties."""

import math
import struct
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "audio" / "casualty.wav"


def main():
    sr = 44100
    dur = 0.72
    n = int(sr * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)

    # 1. Low descending water-submersion thud / plunge (160 Hz -> 58 Hz)
    f_low = 160.0 * np.exp(-3.4 * t) + 52.0
    phase_low = 2.0 * np.pi * np.cumsum(f_low) / sr
    plunge = np.sin(phase_low) * np.exp(-5.0 * t) * 0.55

    # 2. Filtered water splash noise burst (0.0 .. 0.28s)
    rng = np.random.default_rng(77)
    noise = rng.normal(0.0, 1.0, n)
    # Simple moving-average low-pass for watery whoosh
    kernel = np.ones(18) / 18.0
    water_noise = np.convolve(noise, kernel, mode="same") * np.exp(-8.5 * t) * 0.40

    # 3. Urgent civil-defense double distress chime (minor descending interval: 622 Hz -> 466 Hz)
    env1 = np.where((t >= 0.04) & (t < 0.24), np.exp(-10.0 * np.maximum(0.0, t - 0.04)), 0.0)
    env2 = np.where((t >= 0.24) & (t < 0.68), np.exp(-6.5 * np.maximum(0.0, t - 0.24)), 0.0)
    chime1 = (0.7 * np.sin(2 * np.pi * 622.25 * t) + 0.3 * np.sin(2 * np.pi * 1244.5 * t)) * env1 * 0.38
    chime2 = (0.7 * np.sin(2 * np.pi * 466.16 * t) + 0.3 * np.sin(2 * np.pi * 932.32 * t)) * env2 * 0.42

    sig = plunge + water_noise + chime1 + chime2
    sig = np.clip(sig / max(1.0, np.max(np.abs(sig)) * 1.05), -0.95, 0.95)
    pcm = (sig * 32767.0).astype(np.int16)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"Generated {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
