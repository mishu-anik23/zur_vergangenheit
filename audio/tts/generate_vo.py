#!/usr/bin/env python3
"""Generate Bengali neural voiceover WAV assets for each dialogue line."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import wave
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

try:
    import edge_tts
except ImportError:
    edge_tts = None

ROOT = Path(__file__).resolve().parents[2]
FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]

DEFAULT_VOICE_PROFILES = {
    "job_charnock_en_bn": {"edge_voice": "bn-IN-BashkarNeural", "rate": "-4%", "pitch": "-6Hz"},
    "mughal_officer_01": {"edge_voice": "bn-IN-BashkarNeural", "rate": "-8%", "pitch": "-12Hz"},
    "bengali_merchant_01": {"edge_voice": "bn-BD-PradeepNeural", "rate": "+2%", "pitch": "+6Hz"},
    "narrator_bn_male": {"edge_voice": "bn-BD-PradeepNeural", "rate": "-6%", "pitch": "-4Hz"},
    "murshid_quli_khan_01": {"edge_voice": "bn-BD-PradeepNeural", "rate": "-10%", "pitch": "-11Hz"},
    "jomidar_agent_01": {"edge_voice": "bn-IN-BashkarNeural", "rate": "+5%", "pitch": "+7Hz"},
}


def find_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in FFMPEG_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def load_voices_config(path: Path) -> dict:
    if path.exists() and yaml is not None:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data.get("voices", {})
    return {}


def wav_duration_s(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        frames = wav.getnframes()
        rate = wav.getframerate() or 48000
        return frames / float(rate)


def write_silent_wav(path: Path, duration_s: float, sample_rate: int = 48000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame_count = max(1, int(round(duration_s * sample_rate)))
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"\x00\x00" * frame_count)


async def _edge_tts_to_mp3(text: str, voice: str, rate: str, pitch: str, mp3_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(mp3_path))


def _convert_mp3_to_wav(ffmpeg: str, mp3_path: Path, wav_path: Path, sample_rate: int = 48000) -> None:
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(mp3_path),
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            "-af",
            "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9",
            str(wav_path),
        ],
        check=True,
    )


def _scale_rate(rate_str: str, extra_pct: int) -> str:
    try:
        base = int(str(rate_str).replace("%", "").strip())
    except ValueError:
        base = 0
    clamped = max(-25, min(25, base + extra_pct))
    return f"{clamped:+d}%"


async def synthesize_line(
    text: str,
    voice_cfg: dict,
    wav_path: Path,
    target_s: float,
    ffmpeg: str | None,
    sample_rate: int = 48000,
    force: bool = False,
) -> tuple[float, str, float]:
    """Synthesize a Bengali dialogue line using edge-tts; returns (duration_s, backend_used, speed)."""
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    voice = voice_cfg.get("edge_voice", "bn-BD-PradeepNeural")
    rate = str(voice_cfg.get("rate", "+0%"))
    pitch = str(voice_cfg.get("pitch", "+0Hz"))

    sig_payload = json.dumps(
        {"text": text, "voice": voice, "rate": rate, "pitch": pitch, "target": round(target_s, 2)},
        ensure_ascii=False,
        sort_keys=True,
    )
    sig = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()[:16]
    sig_file = wav_path.with_suffix(".sig")

    if not force and wav_path.exists() and sig_file.exists() and sig_file.read_text(encoding="utf-8").strip() == sig:
        dur = wav_duration_s(wav_path)
        if dur > 0.2:
            return dur, "edge_tts_cached", 1.0

    if edge_tts is None or not ffmpeg:
        raise RuntimeError("edge-tts and ffmpeg are required for neural Bengali speech synthesis.")

    mp3_path = wav_path.with_suffix(".tmp.mp3")
    try:
        await _edge_tts_to_mp3(text, voice, rate, pitch, mp3_path)
        _convert_mp3_to_wav(ffmpeg, mp3_path, wav_path, sample_rate)
        dur = wav_duration_s(wav_path)
        speed_factor = 1.0

        # If speech exceeds the gap before the next dialogue cue, re-synthesize slightly faster.
        if dur > target_s and target_s >= 2.0:
            ratio = min(1.20, dur / target_s)
            extra_pct = min(20, max(6, int(round((ratio - 1.0) * 100))))
            faster_rate = _scale_rate(rate, extra_pct)
            await _edge_tts_to_mp3(text, voice, faster_rate, pitch, mp3_path)
            _convert_mp3_to_wav(ffmpeg, mp3_path, wav_path, sample_rate)
            dur = wav_duration_s(wav_path)
            speed_factor = round(ratio, 3)

        sig_file.write_text(sig, encoding="utf-8")
        return dur, f"edge_tts:{voice}", speed_factor
    finally:
        if mp3_path.exists():
            mp3_path.unlink(missing_ok=True)


async def generate_all(
    episode: dict,
    voices_cfg: dict,
    out: Path,
    sample_rate: int = 48000,
    force: bool = False,
    allow_silent_fallback: bool = False,
) -> dict:
    ffmpeg = find_ffmpeg()
    manifest = {}
    warnings = []
    scene_offset = 0.0
    out.mkdir(parents=True, exist_ok=True)

    for scene in episode["scenes"]:
        lines = scene.get("dialogue", [])
        for index, line in enumerate(lines):
            next_start = float(lines[index + 1]["start_s"]) if index + 1 < len(lines) else float(scene["duration_s"])
            target = max(1.5, next_start - float(line["start_s"]) - 0.35)
            line_id = line["line_id"]
            voice_id = line["voice_id"]
            text_bn = line["text_bn"]
            path = out / f"{line_id}_{voice_id}.wav"

            profile = {**DEFAULT_VOICE_PROFILES.get(voice_id, {}), **voices_cfg.get(voice_id, {})}
            try:
                duration, backend_used, speed = await synthesize_line(
                    text_bn, profile, path, target, ffmpeg, sample_rate=sample_rate, force=force
                )
            except Exception as exc:
                if not allow_silent_fallback:
                    raise
                duration = min(target, max(1.5, len(text_bn) * 0.09))
                write_silent_wav(path, duration, sample_rate=sample_rate)
                backend_used = f"silent_fallback:{exc}"
                speed = 1.0
                warnings.append({"line_id": line_id, "warning": "TTS_FALLBACK_SILENT", "error": str(exc)})

            manifest[line_id] = {
                "path": str(path.resolve()),
                "duration_s": round(duration, 3),
                "speed": speed,
                "absolute_start_s": round(scene_offset + float(line["start_s"]), 3),
                "voice_id": voice_id,
                "character": line.get("character", ""),
                "backend": backend_used,
            }
            if duration > target:
                warnings.append(
                    {
                        "line_id": line_id,
                        "warning": "TIMING_WARN",
                        "duration_s": round(duration, 3),
                        "target_s": round(target, 3),
                    }
                )
        scene_offset += float(scene["duration_s"])

    payload = {"lines": manifest, "warnings": warnings}
    (out / "manifest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--voices", default="config/voices.yaml")
    parser.add_argument("--out", default="cache/tts")
    parser.add_argument("--sample-rate", type=int, default=48000)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--allow-silent-fallback", action="store_true")
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    voices_path = Path(args.voices)
    if not voices_path.is_absolute():
        voices_path = ROOT / voices_path
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    voices_cfg = load_voices_config(voices_path)

    payload = asyncio.run(
        generate_all(
            episode,
            voices_cfg,
            out,
            sample_rate=args.sample_rate,
            force=args.force,
            allow_silent_fallback=args.allow_silent_fallback,
        )
    )
    print(
        json.dumps(
            {
                "count": len(payload["lines"]),
                "warnings": len(payload["warnings"]),
                "manifest": str((out / "manifest.json").resolve()),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
