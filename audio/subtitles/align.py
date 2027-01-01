#!/usr/bin/env python3
"""Align dynamic TTS voiceover audio onto the episode timeline and generate speaker-labeled SRT subtitles."""
from __future__ import annotations

import argparse
import json
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]

SPEAKER_NAMES = {
    "job_charnock": "Job Charnock",
    "company_agent": "Company Envoy",
    "murshid_quli_khan": "Nawab",
    "mughal_officer": "Mughal Officer",
    "bengali_merchant": "Bengali Merchant",
    "jomidar_agent": "Diwan / Agent",
    "narrator": "",
}


def format_timestamp(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    millis = int(round(seconds * 1000))
    h, millis = divmod(millis, 3600000)
    m, millis = divmod(millis, 60000)
    s, millis = divmod(millis, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{millis:03d}"


def split_into_timed_cues(text: str, start: float, end: float, max_chars_per_line: int = 54) -> list[tuple[float, float, str]]:
    """Split long narration into sequential <=2-line subtitle chunks so text never crowds the frame."""
    max_cue_chars = max_chars_per_line * 2
    if len(text) <= max_cue_chars or (end - start) < 2.2:
        return [(start, end, split_text(text, max_chars=max_chars_per_line, max_lines=2))]

    words = text.split()
    mid = len(words) // 2
    # Prefer splitting at a sentence/clause boundary near the midpoint
    best_split = mid
    for offset in range(0, max(1, len(words) // 4)):
        for cand in (mid + offset, mid - offset):
            if 2 <= cand < len(words) - 2 and words[cand - 1].endswith((".", "—", ",", ";", "!", "?")):
                best_split = cand
                break
        else:
            continue
        break

    part1 = " ".join(words[:best_split]).strip()
    part2 = " ".join(words[best_split:]).strip()
    frac = len(part1) / max(1, len(part1) + len(part2))
    split_t = start + (end - start) * frac
    return [
        (start, split_t - 0.04, split_text(part1, max_chars=max_chars_per_line, max_lines=2)),
        (split_t + 0.04, end, split_text(part2, max_chars=max_chars_per_line, max_lines=2)),
    ]


def split_text(text: str, max_chars: int = 54, max_lines: int = 2) -> str:
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        midpoint = len(words) // 2
        lines = [" ".join(words[:midpoint]), " ".join(words[midpoint:])]
    return "\n".join(lines[:max_lines])


def build_timed_vo_track(entries: list[tuple[float, Path]], total_duration_s: float, output: Path, sample_rate: int = 48000) -> None:
    """Place each voiceover WAV at its exact absolute_start_s on the episode timeline."""
    total_samples = max(1, int(round(total_duration_s * sample_rate)))
    timeline = np.zeros(total_samples, dtype=np.float32)

    for start_s, wav_path in entries:
        if not wav_path.exists():
            continue
        with wave.open(str(wav_path), "rb") as wav:
            n_channels = wav.getnchannels()
            frames = wav.readframes(wav.getnframes())
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        if n_channels > 1:
            data = data.reshape(-1, n_channels).mean(axis=1)
        idx = int(round(start_s * sample_rate))
        if idx >= total_samples:
            continue
        end_idx = min(total_samples, idx + len(data))
        timeline[idx:end_idx] += data[: end_idx - idx]

    timeline = np.clip(timeline, -0.98, 0.98)
    pcm = (timeline * 32767.0).astype(np.int16)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tts-manifest", default="cache/tts/manifest.json")
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--out", default="cache/subtitles/ep01.srt")
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    manifest_path = Path(args.tts_manifest)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest = manifest_data["lines"]

    all_lines = []
    scene_offset = 0.0
    for scene in episode["scenes"]:
        for line in scene["dialogue"]:
            entry = manifest[line["line_id"]]
            abs_start = float(entry.get("absolute_start_s", scene_offset + float(line["start_s"])))
            all_lines.append((abs_start, scene, line))
        scene_offset += float(scene["duration_s"])
    total_duration_s = round(scene_offset, 3)

    sorted_lines = sorted(all_lines, key=lambda item: item[0])
    timed_wavs: list[tuple[float, Path]] = []
    cues: list[tuple[float, float, str]] = []

    for idx, (start, scene, line) in enumerate(sorted_lines):
        entry = manifest[line["line_id"]]
        natural_end = start + float(entry["duration_s"]) + 0.30
        if idx + 1 < len(sorted_lines):
            next_start = sorted_lines[idx + 1][0]
            end = min(natural_end, max(start + 0.8, next_start - 0.10))
        else:
            end = min(natural_end, total_duration_s - 0.20)

        char_key = line.get("character", "narrator")
        speaker = SPEAKER_NAMES.get(char_key, "")
        text_en = line["text_en"].strip()
        formatted = f"[{speaker}] {text_en}" if speaker else text_en

        timed_wavs.append((start, Path(entry["path"])))
        cues.extend(split_into_timed_cues(formatted, start, end))

    if timed_wavs:
        build_timed_vo_track(timed_wavs, total_duration_s, ROOT / "cache" / "tts" / "ep01_vo_full.wav")

    out.parent.mkdir(parents=True, exist_ok=True)
    srt_parts = []
    for index, (start, end, text) in enumerate(cues, 1):
        srt_parts.append(f"{index}\n{format_timestamp(start)} --> {format_timestamp(end)}\n{text}\n")
    out.write_text("\n".join(srt_parts), encoding="utf-8")
    print(json.dumps({"cues": len(cues), "total_duration_s": total_duration_s, "out": str(out.resolve())}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
