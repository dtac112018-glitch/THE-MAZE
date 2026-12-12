#!/usr/bin/env python3
"""Procedurally generate the horror sound effects (no external audio needed).
Run once: python3 sound_synth.py  -> writes assets/*.wav"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
os.makedirs(ASSETS, exist_ok=True)
SR = 44100


def save_wav(name, mono, sr=SR):
    mono = np.asarray(mono, dtype=np.float64)
    stereo = np.stack([mono, mono], axis=1)
    stereo = np.clip(stereo, -1.0, 1.0)
    pcm = (stereo * 32767).astype("<i2")
    import wave, contextlib
    with contextlib.closing(wave.open(os.path.join(ASSETS, name), "wb")) as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print("wrote", name, f"({len(mono)/sr:.2f}s)")


def env_ad(n, attack=0.02, release=None):
    t = np.arange(n) / SR
    a = np.minimum(t / attack, 1.0)
    if release:
        r = np.minimum((t[-1] - t) / release, 1.0)
        r = np.clip(r, 0, 1)
        return a * r
    return a * np.exp(-1.4 * t)


# 1) Scream / jumpscare: 2.0s harsh distorted noise+sweep
def make_scream():
    dur = 2.0
    n = int(SR * dur)
    t = np.arange(n) / SR
    # pitch sweep 520Hz -> 90Hz
    f = 520 * np.exp(-3.1 * t) + 90
    phase = 2 * np.pi * np.cumsum(f) / SR
    square = np.sign(np.sin(phase))
    noise = np.random.uniform(-1, 1, n)
    # ring-mod style grit
    grit = square * (0.5 + 0.5 * noise)
    body = 0.55 * grit + 0.55 * noise
    e = np.minimum(t / 0.015, 1.0) * np.exp(-1.05 * t)
    save_wav("scream.wav", body * e * 0.95)


# 2) Low horror drone loop (4s)
def make_drone():
    dur = 4.0
    n = int(SR * dur)
    t = np.arange(n) / SR
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t)
    sig = (0.5 * np.sin(2 * np.pi * 55 * t)
           + 0.35 * np.sin(2 * np.pi * 55.7 * t)
           + 0.25 * np.sin(2 * np.pi * 110.4 * t)) * lfo
    save_wav("drone.wav", sig * 0.28)


# 3) Scraping metal (1.4s)
def make_scrape():
    dur = 1.4
    n = int(SR * dur)
    t = np.arange(n) / SR
    noise = np.random.uniform(-1, 1, n)
    # crude high-pass: subtract low-passed version
    k = 220
    low = np.convolve(noise, np.ones(k) / k, mode="same")
    hp = noise - low
    pulses = (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) ** 3
    e = np.minimum(t / 0.05, 1.0) * np.exp(-1.6 * t)
    save_wav("scrape.wav", hp * pulses * e * 0.6)


# 4) Whisper / breathing (2.6s)
def make_whisper():
    dur = 2.6
    n = int(SR * dur)
    t = np.arange(n) / SR
    noise = np.random.uniform(-1, 1, n)
    k = 90
    band = noise - np.convolve(noise, np.ones(k) / k, mode="same")
    breath = (0.5 + 0.5 * np.sin(2 * np.pi * 0.55 * t + 1.2)) ** 2
    e = np.minimum(t / 0.35, 1.0) * np.minimum((dur - t) / 0.4, 1.0)
    save_wav("whisper.wav", band * breath * e * 0.35)


# 5) Heavy thud (0.55s)
def make_thud():
    dur = 0.55
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 85 * np.exp(-9 * t) + 38
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(phase) + 0.4 * np.sin(2 * phase)
    e = np.exp(-7.5 * t)
    save_wav("thud.wav", sig * e * 0.8)


if __name__ == "__main__":
    make_scream()
    make_drone()
    make_scrape()
    make_whisper()
    make_thud()
    print("All horror sounds generated in", ASSETS)
