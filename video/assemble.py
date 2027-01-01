#!/usr/bin/env python3
"""Assemble all rendered scene clips with multi-track Bengali VO, historical SFX, and underscore audio."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]


def find_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in FFMPEG_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def _read_wav_mono(path: Path, expected_sr: int = 48000) -> np.ndarray:
    with wave.open(str(path), "rb") as wav:
        n_channels = wav.getnchannels()
        sr = wav.getframerate()
        raw = wav.readframes(wav.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        samples = samples.reshape(-1, n_channels).mean(axis=1)
    if sr != expected_sr and len(samples) > 1:
        new_len = int(round(len(samples) * expected_sr / sr))
        samples = np.interp(np.linspace(0, len(samples) - 1, new_len), np.arange(len(samples)), samples).astype(np.float32)
    return samples


def _db_to_gain(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _apply_fades(arr: np.ndarray, fade_s: float, sr: int = 48000) -> np.ndarray:
    fade_n = min(int(fade_s * sr), len(arr) // 3)
    if fade_n < 2:
        return arr
    out = arr.copy()
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    out[:fade_n] *= ramp
    out[-fade_n:] *= ramp[::-1]
    return out


def mix_episode_audio(episode: dict, tts_manifest_path: Path, sfx_dir: Path, out_wav: Path, sr: int = 48000) -> dict:
    """Mix Bengali VO, scene-level ambient loops, spot Foley SFX, and subtle period tanpura drone into stereo 48kHz WAV."""
    total_duration_s = sum(float(s["duration_s"]) for s in episode["scenes"])
    total_samples = int(round(total_duration_s * sr))

    vo_bus = np.zeros(total_samples, dtype=np.float32)
    sfx_bus_l = np.zeros(total_samples, dtype=np.float32)
    sfx_bus_r = np.zeros(total_samples, dtype=np.float32)

    # 1. Subtle continuous historical tanpura underscore drone (-25 dB)
    drone_path = sfx_dir / "ambient_tanpura_drone.wav"
    if drone_path.exists():
        drone = _read_wav_mono(drone_path, sr)
        if len(drone) > 0:
            reps = math.ceil(total_samples / len(drone))
            tiled = np.tile(drone, reps)[:total_samples]
            tiled = _apply_fades(tiled, 3.0, sr)
            gain = _db_to_gain(-24.0)
            sfx_bus_l += tiled * gain
            sfx_bus_r += np.roll(tiled, int(0.014 * sr)) * gain

    # 2. Scene SFX loops and timed spot Foley effects
    scene_offset_s = 0.0
    sfx_count = 0
    for scene in episode["scenes"]:
        scene_dur = float(scene["duration_s"])
        scene_start = int(round(scene_offset_s * sr))
        scene_len = int(round(scene_dur * sr))
        scene_end = min(total_samples, scene_start + scene_len)

        for idx, sfx in enumerate(scene.get("sfx", [])):
            asset_path = sfx_dir / f"{sfx['asset']}.wav"
            if not asset_path.exists():
                continue
            clip = _read_wav_mono(asset_path, sr)
            if len(clip) == 0:
                continue
            gain = _db_to_gain(float(sfx.get("volume_db", -18.0)))
            pan_l = 0.92 if idx % 2 == 0 else 1.05
            pan_r = 1.05 if idx % 2 == 0 else 0.92

            if sfx.get("loop"):
                reps = math.ceil((scene_end - scene_start) / len(clip))
                seg = np.tile(clip, reps)[: scene_end - scene_start]
                seg = _apply_fades(seg, 1.5, sr)
                sfx_bus_l[scene_start:scene_end] += seg * gain * pan_l
                sfx_bus_r[scene_start:scene_end] += np.roll(seg, int(0.008 * sr)) * gain * pan_r
                sfx_count += 1
            else:
                at_s = float(sfx.get("at_s", 0.0))
                pos = scene_start + int(round(at_s * sr))
                if pos < total_samples:
                    end_pos = min(total_samples, pos + len(clip))
                    seg = clip[: end_pos - pos]
                    sfx_bus_l[pos:end_pos] += seg * gain * pan_l
                    sfx_bus_r[pos:end_pos] += seg * gain * pan_r
                    sfx_count += 1

        scene_offset_s += scene_dur

    # 3. Bengali dialogue / narration voiceover lines at exact absolute_start_s
    vo_count = 0
    duck_mask = np.ones(total_samples, dtype=np.float32)
    if tts_manifest_path.exists():
        manifest = json.loads(tts_manifest_path.read_text(encoding="utf-8")).get("lines", {})
        for line_id, entry in manifest.items():
            wav_path = Path(entry["path"])
            if not wav_path.exists():
                continue
            clip = _read_wav_mono(wav_path, sr)
            if len(clip) == 0:
                continue
            pos = int(round(float(entry["absolute_start_s"]) * sr))
            if pos >= total_samples:
                continue
            end_pos = min(total_samples, pos + len(clip))
            vo_bus[pos:end_pos] += clip[: end_pos - pos] * 1.15
            # Smoothly duck ambient SFX/music by ~5 dB during dialogue
            pad = int(0.25 * sr)
            d0 = max(0, pos - pad)
            d1 = min(total_samples, end_pos + pad)
            duck_mask[d0:d1] = np.minimum(duck_mask[d0:d1], 0.56)
            vo_count += 1

    # Smooth the ducking envelope to avoid clicks
    kernel = np.ones(int(0.12 * sr), dtype=np.float32)
    kernel /= kernel.sum()
    duck_smooth = np.convolve(duck_mask, kernel, mode="same")

    mix_l = vo_bus + sfx_bus_l * duck_smooth
    mix_r = vo_bus + sfx_bus_r * duck_smooth

    # Soft limiter & gentle headroom normalization
    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.92:
        scale = 0.92 / peak
        mix_l *= scale
        mix_r *= scale

    mix_l = np.tanh(mix_l * 1.05) / np.tanh(1.05)
    mix_r = np.tanh(mix_r * 1.05) / np.tanh(1.05)

    stereo = np.empty(total_samples * 2, dtype=np.int16)
    stereo[0::2] = (np.clip(mix_l, -0.99, 0.99) * 32767.0).astype(np.int16)
    stereo[1::2] = (np.clip(mix_r, -0.99, 0.99) * 32767.0).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(stereo.tobytes())

    rms_db = round(20.0 * math.log10(max(float(np.sqrt(np.mean(mix_l ** 2))), 1e-6)), 2)
    return {"vo_lines_mixed": vo_count, "sfx_events_mixed": sfx_count, "duration_s": total_duration_s, "rms_db": rms_db}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene-clips", nargs="*", default=[])
    parser.add_argument("--tts-manifest", default="cache/tts/manifest.json")
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--sfx-dir", default="data/assets/audio_sfx")
    parser.add_argument("--out", default="cache/video/ep01_rough.mp4")
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    tts_manifest_path = Path(args.tts_manifest)
    if not tts_manifest_path.is_absolute():
        tts_manifest_path = ROOT / tts_manifest_path
    sfx_dir = Path(args.sfx_dir)
    if not sfx_dir.is_absolute():
        sfx_dir = ROOT / sfx_dir
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    master_audio = ROOT / "cache" / "audio" / "ep01_master_mix.wav"
    audio_stats = mix_episode_audio(episode, tts_manifest_path, sfx_dir, master_audio)

    ffmpeg = find_ffmpeg()
    clips = [Path(p) for p in args.scene_clips if Path(p).exists()]
    if clips and ffmpeg:
        list_file = out.parent / "scene_clips.txt"
        list_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in clips), encoding="utf-8")
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-i",
                str(master_audio),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-shortest",
                str(out),
            ],
            check=True,
        )
    elif ffmpeg:
        duration = sum(float(s["duration_s"]) for s in episode["scenes"])
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"color=c=0x1b1b1b:s=1920x1080:r=24:d={duration:.3f}",
                "-i",
                str(master_audio),
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(out),
            ],
            check=True,
        )

    summary = {
        "output": str(out.resolve()),
        "ffmpeg_available": bool(ffmpeg),
        "clip_count": len(clips),
        "master_audio": str(master_audio.resolve()),
        "audio_stats": audio_stats,
    }
    out.with_suffix(".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
