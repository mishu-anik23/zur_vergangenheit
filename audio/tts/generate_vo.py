#!/usr/bin/env python3
"""Generate natural Bengali neural voiceover WAV assets and solve dynamic episode timing."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import sys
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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.timeline import resolve_dynamic_timeline

FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]

DEFAULT_VOICE_PROFILES = {
    "narrator_bn_male": {
        "edge_voice": "bn-BD-PradeepNeural",
        "rate": "-1%",
        "pitch": "-2Hz",
        "pan": 0.0,
        "eq_profile": "warm_narrator",
        "label": "",
    },
    "job_charnock_en_bn": {
        "edge_voice": "bn-IN-BashkarNeural",
        "rate": "+1%",
        "pitch": "+0Hz",
        "pan": -0.14,
        "eq_profile": "crisp_envoy",
        "label": "Charnock / Envoy",
    },
    "murshid_quli_khan_01": {
        "edge_voice": "bn-BD-PradeepNeural",
        "rate": "-4%",
        "pitch": "-5Hz",
        "pan": 0.12,
        "eq_profile": "regal_darbar",
        "label": "Nawab",
    },
    "mughal_officer_01": {
        "edge_voice": "bn-IN-BashkarNeural",
        "rate": "-3%",
        "pitch": "-5Hz",
        "pan": 0.14,
        "eq_profile": "officer_firm",
        "label": "Mughal Officer",
    },
    "bengali_merchant_01": {
        "edge_voice": "bn-BD-PradeepNeural",
        "rate": "+4%",
        "pitch": "+3Hz",
        "pan": 0.14,
        "eq_profile": "merchant_natural",
        "label": "Bengali Merchant",
    },
    "jomidar_agent_01": {
        "edge_voice": "bn-IN-BashkarNeural",
        "rate": "+5%",
        "pitch": "+3Hz",
        "pan": 0.12,
        "eq_profile": "broker_quick",
        "label": "Diwan / Agent",
    },
}

# Subtle acoustic EQ coloration per character for natural timbre separation without pitch artifacts
EQ_FILTERS = {
    "warm_narrator": "equalizer=f=180:t=q:w=1.2:g=2.2,equalizer=f=3200:t=q:w=1.4:g=1.4",
    "crisp_envoy": "equalizer=f=2400:t=q:w=1.3:g=2.0,equalizer=f=240:t=q:w=1.2:g=-1.2",
    "regal_darbar": "equalizer=f=145:t=q:w=1.2:g=2.8,aecho=0.85:0.75:26:0.12",
    "officer_firm": "equalizer=f=190:t=q:w=1.3:g=1.8,equalizer=f=2800:t=q:w=1.2:g=1.5",
    "merchant_natural": "equalizer=f=950:t=q:w=1.3:g=1.4,equalizer=f=3500:t=q:w=1.4:g=1.2",
    "broker_quick": "equalizer=f=1800:t=q:w=1.2:g=1.8,equalizer=f=200:t=q:w=1.2:g=-1.0",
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


def _convert_mp3_to_wav(
    ffmpeg: str,
    mp3_path: Path,
    wav_path: Path,
    eq_profile: str = "",
    sample_rate: int = 48000,
) -> None:
    """Convert MP3 to clean 48kHz WAV with trimmed leading/trailing silence, subtle EQ, and broadcast loudnorm."""
    filters = [
        "highpass=f=75",
        # Trim dead leading and trailing digital silence for snappy conversational handoffs
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB",
        "areverse",
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB",
        "areverse",
    ]
    if eq_profile in EQ_FILTERS:
        filters.append(EQ_FILTERS[eq_profile])
    filters.append("loudnorm=I=-16:TP=-1.5:LRA=8")
    filters.append("afade=t=in:st=0:d=0.018")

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
            ",".join(filters),
            str(wav_path),
        ],
        check=True,
    )


async def synthesize_line(
    text: str,
    voice_cfg: dict,
    wav_path: Path,
    ffmpeg: str | None,
    sample_rate: int = 48000,
    force: bool = False,
) -> tuple[float, str, float]:
    """Synthesize a Bengali dialogue line at natural speaking speed using edge-tts."""
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    voice = voice_cfg.get("edge_voice", "bn-BD-PradeepNeural")
    rate = str(voice_cfg.get("rate", "+0%"))
    pitch = str(voice_cfg.get("pitch", "+0Hz"))
    eq_profile = str(voice_cfg.get("eq_profile", ""))

    sig_payload = json.dumps(
        {"text": text, "voice": voice, "rate": rate, "pitch": pitch, "eq": eq_profile, "v": 2},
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
        _convert_mp3_to_wav(ffmpeg, mp3_path, wav_path, eq_profile=eq_profile, sample_rate=sample_rate)
        dur = wav_duration_s(wav_path)
        sig_file.write_text(sig, encoding="utf-8")
        return dur, f"edge_tts:{voice}", 1.0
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
) -> tuple[dict, dict]:
    ffmpeg = find_ffmpeg()
    manifest = {}
    warnings = []
    out.mkdir(parents=True, exist_ok=True)

    for scene in episode["scenes"]:
        for line in scene.get("dialogue", []):
            line_id = line["line_id"]
            voice_id = line["voice_id"]
            text_bn = line["text_bn"]
            path = out / f"{line_id}_{voice_id}.wav"

            profile = {**DEFAULT_VOICE_PROFILES.get(voice_id, {}), **voices_cfg.get(voice_id, {})}
            try:
                duration, backend_used, speed = await synthesize_line(
                    text_bn, profile, path, ffmpeg, sample_rate=sample_rate, force=force
                )
            except Exception as exc:
                if not allow_silent_fallback:
                    raise
                duration = max(1.8, len(text_bn) * 0.085)
                write_silent_wav(path, duration, sample_rate=sample_rate)
                backend_used = f"silent_fallback:{exc}"
                speed = 1.0
                warnings.append({"line_id": line_id, "warning": "TTS_FALLBACK_SILENT", "error": str(exc)})

            manifest[line_id] = {
                "path": str(path.resolve()),
                "duration_s": round(duration, 3),
                "speed": speed,
                "voice_id": voice_id,
                "character": line.get("character", ""),
                "pan": float(profile.get("pan", 0.0)),
                "label": str(profile.get("label", "")),
                "backend": backend_used,
            }

    raw_payload = {"lines": manifest, "warnings": warnings}
    resolved_episode, resolved_manifest = resolve_dynamic_timeline(episode, raw_payload)
    (out / "manifest.json").write_text(json.dumps(resolved_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    timeline_out = ROOT / "cache" / "timeline" / "resolved_episode.json"
    timeline_out.parent.mkdir(parents=True, exist_ok=True)
    timeline_out.write_text(json.dumps(resolved_episode, ensure_ascii=False, indent=2), encoding="utf-8")
    return resolved_manifest, resolved_episode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--voices", default="config/voices.yaml")
    parser.add_argument("--out", default="cache/tts")
    parser.add_argument("--sample-rate", type=int, default=48000)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--sync-episode", action="store_true", help="Sync dynamic durations back into --episode JSON.")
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

    payload, resolved_episode = asyncio.run(
        generate_all(
            episode,
            voices_cfg,
            out,
            sample_rate=args.sample_rate,
            force=args.force,
            allow_silent_fallback=args.allow_silent_fallback,
        )
    )
    if args.sync_episode:
        episode_path.write_text(json.dumps(resolved_episode, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "count": len(payload["lines"]),
                "warnings": len(payload["warnings"]),
                "total_duration_s": resolved_episode["duration_s"],
                "manifest": str((out / "manifest.json").resolve()),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
