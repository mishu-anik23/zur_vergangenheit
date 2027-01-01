#!/usr/bin/env python3
"""Procedurally synthesize authentic historical ambient and Foley SFX WAV assets."""
from __future__ import annotations

import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SR = 48000


def _write_wav(path: Path, samples: np.ndarray, sample_rate: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def _bandpass_fft(signal: np.ndarray, lo_hz: float, hi_hz: float, sr: int = SR) -> np.ndarray:
    n = len(signal)
    spec = np.fft.rfft(signal)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    mask = np.ones_like(freqs)
    if lo_hz > 0:
        mask *= 1.0 / (1.0 + (lo_hz / np.maximum(freqs, 1e-3)) ** 4)
    if hi_hz < sr * 0.5:
        mask *= 1.0 / (1.0 + (freqs / hi_hz) ** 4)
    return np.fft.irfft(spec * mask, n=n)


def _pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 1.0) ** 0.5
    scale[0] = 0.0
    pink = np.fft.irfft(spec * scale, n=n)
    return pink / (np.max(np.abs(pink)) + 1e-9)


def _crossfade_loop(signal: np.ndarray, fade_s: float = 1.0) -> np.ndarray:
    fade = min(int(fade_s * SR), len(signal) // 4)
    if fade < 2:
        return signal
    body = signal[:-fade].copy()
    tail = signal[-fade:]
    alpha = np.linspace(0.0, 1.0, fade)
    body[:fade] = body[:fade] * alpha + tail * (1.0 - alpha)
    return body


def synth_river_waves_loop() -> np.ndarray:
    rng = np.random.default_rng(101)
    dur = 16.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    base = _bandpass_fft(_pink_noise(n, rng), 80, 950)
    surf = _bandpass_fft(_pink_noise(n, rng), 350, 2600)
    lfo1 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.22 * t)
    lfo2 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.37 * t + 1.3)
    mix = 0.55 * base * lfo1 + 0.22 * surf * (lfo2 ** 1.6)
    mix = _crossfade_loop(mix, 1.5)
    return 0.65 * mix / (np.max(np.abs(mix)) + 1e-9)


def synth_temple_bell_distant() -> np.ndarray:
    dur = 6.5
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Classic inharmonic bronze temple bell partials
    partials = [(292.0, 1.0, 0.55), (585.0, 0.55, 0.85), (710.0, 0.42, 1.15), (1046.0, 0.28, 1.6), (1490.0, 0.16, 2.2)]
    sig = np.zeros(n)
    attack = 1.0 - np.exp(-t / 0.015)
    for freq, amp, decay in partials:
        beat = 1.0 + 0.12 * np.sin(2 * np.pi * 1.8 * t)
        sig += amp * beat * np.sin(2 * np.pi * freq * t) * np.exp(-decay * t)
    sig *= attack
    sig = _bandpass_fft(sig, 180, 2400)
    return 0.72 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_birds_hooghly_morning() -> np.ndarray:
    rng = np.random.default_rng(103)
    dur = 14.0
    n = int(dur * SR)
    sig = 0.08 * _bandpass_fft(_pink_noise(n, rng), 200, 1400)
    # Scatter naturalistic morning koel/sparrow chirps
    for onset in [0.9, 2.3, 4.1, 5.4, 7.2, 8.9, 10.6, 12.1]:
        start = int(onset * SR)
        chirp_len = int(rng.uniform(0.14, 0.34) * SR)
        if start + chirp_len >= n:
            continue
        ct = np.arange(chirp_len) / SR
        f0 = rng.uniform(1900, 3100)
        f1 = f0 * rng.uniform(1.15, 1.45)
        phase = 2 * np.pi * (f0 * ct + 0.5 * (f1 - f0) * (ct ** 2) / (chirp_len / SR))
        env = np.sin(np.pi * ct / (chirp_len / SR)) ** 1.4
        vibrato = 1.0 + 0.015 * np.sin(2 * np.pi * 24 * ct)
        sig[start : start + chirp_len] += 0.32 * env * np.sin(phase * vibrato)
    sig = _crossfade_loop(sig, 1.0)
    return 0.65 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_darbar_ambience_loop() -> np.ndarray:
    rng = np.random.default_rng(104)
    dur = 14.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    room = _bandpass_fft(_pink_noise(n, rng), 90, 620)
    murmur = _bandpass_fft(_pink_noise(n, rng), 240, 1100) * (0.45 + 0.55 * np.sin(2 * np.pi * 0.31 * t) ** 2)
    sig = 0.65 * room + 0.25 * murmur
    sig = _crossfade_loop(sig, 1.2)
    return 0.45 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_mosquito_buzz_loop() -> np.ndarray:
    rng = np.random.default_rng(105)
    dur = 10.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Subtle night crickets + soft warm evening room air (pleasant, never harsh)
    air = _bandpass_fft(_pink_noise(n, rng), 120, 900)
    cricket_carrier = np.sin(2 * np.pi * 3850 * t) * 0.08
    pulse = np.maximum(0.0, np.sin(2 * np.pi * 3.5 * t)) ** 4 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * t))
    sig = 0.55 * air + cricket_carrier * pulse
    sig = _crossfade_loop(sig, 1.0)
    return 0.35 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_tabla_distant() -> np.ndarray:
    dur = 8.0
    n = int(dur * SR)
    sig = np.zeros(n)
    # Slow dignified tintal-inspired distant rhythmic pulse
    beats = [(0.3, 128.0, 0.9), (1.1, 295.0, 0.5), (1.9, 120.0, 0.7), (2.7, 310.0, 0.5), (3.5, 132.0, 0.85), (4.3, 285.0, 0.45), (5.1, 125.0, 0.65), (5.9, 300.0, 0.4)]
    for onset, freq, amp in beats:
        s = int(onset * SR)
        blen = int(0.42 * SR)
        if s + blen >= n:
            continue
        bt = np.arange(blen) / SR
        pitch_drop = freq * (1.0 + 0.14 * np.exp(-bt / 0.04))
        phase = 2 * np.pi * np.cumsum(pitch_drop) / SR
        env = (1.0 - np.exp(-bt / 0.004)) * np.exp(-bt / 0.14)
        tone = np.sin(phase) + 0.35 * np.sin(2.0 * phase)
        sig[s : s + blen] += amp * env * tone
    sig = _bandpass_fft(sig, 75, 1200)
    return 0.65 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_rain_light_loop() -> np.ndarray:
    rng = np.random.default_rng(107)
    dur = 14.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    steady = _bandpass_fft(_pink_noise(n, rng), 550, 5800)
    swell = 0.75 + 0.25 * np.sin(2 * np.pi * 0.15 * t)
    sig = steady * swell
    # Add soft scattered raindrops hitting thatch & water
    for _ in range(180):
        pos = int(rng.integers(0, n - 800))
        dt = np.arange(600) / SR
        f = rng.uniform(1100, 3400)
        sig[pos : pos + 600] += 0.14 * np.sin(2 * np.pi * f * dt) * np.exp(-dt / 0.006)
    sig = _crossfade_loop(sig, 1.5)
    return 0.65 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_candle_flicker() -> np.ndarray:
    rng = np.random.default_rng(108)
    dur = 12.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    room = _bandpass_fft(_pink_noise(n, rng), 60, 420)
    flutter = _bandpass_fft(_pink_noise(n, rng), 220, 1200) * (0.2 + 0.8 * np.abs(np.sin(2 * np.pi * 2.3 * t)))
    sig = 0.72 * room + 0.28 * flutter
    sig = _crossfade_loop(sig, 1.0)
    return 0.35 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_coin_bag_clink() -> np.ndarray:
    rng = np.random.default_rng(109)
    dur = 2.6
    n = int(dur * SR)
    sig = np.zeros(n)
    # Soft thud of heavy burlap pouch hitting oak table + cascade of metallic coin rings
    thud_len = int(0.18 * SR)
    tt = np.arange(thud_len) / SR
    sig[:thud_len] += 0.55 * np.sin(2 * np.pi * 92 * tt) * np.exp(-tt / 0.045)
    for _ in range(28):
        pos = int(rng.uniform(0.08, 1.85) * SR)
        clen = int(0.32 * SR)
        if pos + clen >= n:
            continue
        ct = np.arange(clen) / SR
        f1 = rng.uniform(3400, 6200)
        f2 = f1 * rng.uniform(1.38, 1.72)
        env = (1.0 - np.exp(-ct / 0.0015)) * np.exp(-ct / rng.uniform(0.04, 0.11))
        sig[pos : pos + clen] += rng.uniform(0.15, 0.35) * env * (np.sin(2 * np.pi * f1 * ct) + 0.5 * np.sin(2 * np.pi * f2 * ct))
    return 0.78 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_paper_rustle() -> np.ndarray:
    rng = np.random.default_rng(110)
    dur = 2.2
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _bandpass_fft(rng.standard_normal(n), 1400, 6800)
    env = (
        np.exp(-((t - 0.35) / 0.18) ** 2)
        + 0.85 * np.exp(-((t - 0.95) / 0.24) ** 2)
        + 0.65 * np.exp(-((t - 1.55) / 0.20) ** 2)
    )
    sig = noise * env
    return 0.70 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_wooden_boat_creak() -> np.ndarray:
    rng = np.random.default_rng(111)
    dur = 3.2
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Slow timber hull creak modulated by harmonic saw-like groan
    f = 135.0 + 38.0 * np.sin(2 * np.pi * 0.45 * t)
    phase = 2 * np.pi * np.cumsum(f) / SR
    groan = np.sin(phase) + 0.5 * np.sin(2 * phase) + 0.25 * np.sin(3 * phase)
    env = np.exp(-((t - 1.2) / 0.55) ** 2) + 0.6 * np.exp(-((t - 2.3) / 0.42) ** 2)
    grit = 0.15 * _bandpass_fft(rng.standard_normal(n), 280, 900)
    sig = _bandpass_fft((groan + grit) * env, 90, 950)
    return 0.68 * sig / (np.max(np.abs(sig)) + 1e-9)


def synth_ambient_tanpura_drone() -> np.ndarray:
    """Warm, solemn Indian classical Sa-Pa-Sa tanpura-inspired underscore drone."""
    dur = 20.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    # D2 (73.42 Hz) & A2 (110.0 Hz) & D3 (146.83 Hz) warm bowed/plucked harmonic drone
    sig = np.zeros(n)
    freqs = [(73.42, 0.45), (110.00, 0.30), (146.83, 0.35), (220.00, 0.15), (293.66, 0.08)]
    for idx, (f, amp) in enumerate(freqs):
        sway = 0.65 + 0.35 * np.sin(2 * np.pi * (0.08 + idx * 0.03) * t + idx)
        # Subtle detuned chorus for rich string resonance
        sig += amp * sway * (0.6 * np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * (f * 1.0025) * t + 0.7))
    sig = _bandpass_fft(sig, 60, 750)
    sig = _crossfade_loop(sig, 2.5)
    return 0.45 * sig / (np.max(np.abs(sig)) + 1e-9)


SYNTH_MAP = {
    "river_waves_loop": synth_river_waves_loop,
    "temple_bell_distant": synth_temple_bell_distant,
    "birds_hooghly_morning": synth_birds_hooghly_morning,
    "darbar_ambience_loop": synth_darbar_ambience_loop,
    "mosquito_buzz_loop": synth_mosquito_buzz_loop,
    "tabla_distant": synth_tabla_distant,
    "rain_light_loop": synth_rain_light_loop,
    "candle_flicker": synth_candle_flicker,
    "coin_bag_clink": synth_coin_bag_clink,
    "paper_rustle": synth_paper_rustle,
    "wooden_boat_creak": synth_wooden_boat_creak,
    "ambient_tanpura_drone": synth_ambient_tanpura_drone,
}


def generate_all_sfx(out_dir: Path, force: bool = False) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = []
    for name, fn in SYNTH_MAP.items():
        path = out_dir / f"{name}.wav"
        if force or not path.exists() or path.stat().st_size < 1024:
            _write_wav(path, fn())
            generated.append(str(path.resolve()))
    return generated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/assets/audio_sfx")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    generated = generate_all_sfx(out_dir, force=args.force)
    print(json.dumps({"total_assets": len(SYNTH_MAP), "generated": len(generated), "out": str(out_dir.resolve())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
