#!/usr/bin/env python3
"""Dynamic speech-driven timeline solver for Zur Vergangenheit episodes."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _quantize_even_frames(seconds: float, fps: int, min_seconds: float = 1.6) -> float:
    """Quantize duration to an even integer number of frames so centered xfade halves land on exact frames."""
    clamped = max(min_seconds, float(seconds))
    frames = max(2, int(round(clamped * fps)))
    if frames % 2 != 0:
        frames += 1
    return round(frames / float(fps), 4)


def _estimate_speech_duration(text_bn: str) -> float:
    words = max(1, len(text_bn.split()))
    return max(1.8, round(words * 0.42 + 0.4, 3))


def _conversational_gap(prev_char: str | None, next_char: str, is_first_in_scene: bool) -> float:
    """Return natural conversational pause between dialogue speakers (seconds)."""
    if is_first_in_scene or prev_char is None:
        return 0.24
    if prev_char == next_char:
        return 0.30
    if prev_char == "narrator" or next_char == "narrator":
        return 0.65
    return 0.44


def resolve_dynamic_timeline(
    episode: dict,
    tts_manifest: dict | None = None,
) -> tuple[dict, dict]:
    """Compute speech-driven scene/shot durations and exact speaker-synced line timestamps."""
    resolved = copy.deepcopy(episode)
    fps = int(resolved.get("fps", 30))
    lines_manifest = copy.deepcopy((tts_manifest or {}).get("lines", {}))

    scene_offset_s = 0.0
    for scene in resolved.get("scenes", []):
        dialogue_by_id = {line["line_id"]: line for line in scene.get("dialogue", [])}
        assigned_line_ids: set[str] = set()

        # Backward compatibility: if shots don't declare dialogue_ids, map from line.shot_ref
        has_explicit_dialogue_ids = any("dialogue_ids" in s for s in scene.get("camera_shots", []))
        if not has_explicit_dialogue_ids:
            by_shot: dict[str, list[str]] = {}
            for line in scene.get("dialogue", []):
                ref = line.get("shot_ref")
                if ref:
                    by_shot.setdefault(ref, []).append(line["line_id"])
            for shot in scene.get("camera_shots", []):
                shot["dialogue_ids"] = by_shot.get(shot["id"], [])

        cursor_s = 0.0
        prev_char: str | None = None
        first_spoken_in_scene = True
        line_starts: dict[str, float] = {}
        shots = scene.get("camera_shots", [])

        for idx, shot in enumerate(shots):
            dids = [lid for lid in shot.get("dialogue_ids", []) if lid in dialogue_by_id]
            shot_start_s = cursor_s
            is_last_shot = idx == len(shots) - 1

            if not dids:
                default_visual = 3.2 if shot.get("type") == "title_card" else 2.6
                raw_dur = float(shot.get("visual_duration_s", shot.get("duration_s", default_visual)))
                shot_dur = _quantize_even_frames(raw_dur, fps, min_seconds=1.8)
            else:
                local_cursor = shot_start_s
                for line_idx, lid in enumerate(dids):
                    line = dialogue_by_id[lid]
                    assigned_line_ids.add(lid)
                    char = line.get("character", "narrator")
                    gap = _conversational_gap(prev_char, char, first_spoken_in_scene)
                    if line_idx == 0:
                        # Subtle visual lead-in when cutting to a new speaker shot
                        gap = min(gap, 0.36) if not first_spoken_in_scene else 0.22
                    local_cursor += gap

                    entry = lines_manifest.get(lid)
                    speech_dur = float(entry["duration_s"]) if entry else _estimate_speech_duration(line.get("text_bn", ""))

                    line["start_s"] = round(local_cursor, 3)
                    line["duration_s"] = round(speech_dur, 3)
                    line["shot_ref"] = shot["id"]
                    line_starts[lid] = line["start_s"]

                    if entry is not None:
                        entry["scene_id"] = scene["scene_id"]
                        entry["scene_start_s"] = line["start_s"]
                        entry["absolute_start_s"] = round(scene_offset_s + line["start_s"], 3)

                    local_cursor += speech_dur
                    prev_char = char
                    first_spoken_in_scene = False

                tail_pad = float(shot.get("post_pad_s", 0.55 if is_last_shot else 0.34))
                min_dur = float(shot.get("min_duration_s", 2.2))
                raw_dur = (local_cursor - shot_start_s) + tail_pad
                shot_dur = _quantize_even_frames(raw_dur, fps, min_seconds=min_dur)

            shot["start_s"] = round(shot_start_s, 4)
            shot["duration_s"] = shot_dur
            cursor_s = round(shot_start_s + shot_dur, 4)

        # Ensure any unassigned dialogue lines still receive valid sequential timestamps
        for line in scene.get("dialogue", []):
            lid = line["line_id"]
            if lid in assigned_line_ids:
                continue
            entry = lines_manifest.get(lid)
            speech_dur = float(entry["duration_s"]) if entry else _estimate_speech_duration(line.get("text_bn", ""))
            line["start_s"] = round(cursor_s + 0.35, 3)
            line["duration_s"] = round(speech_dur, 3)
            line_starts[lid] = line["start_s"]
            if entry is not None:
                entry["scene_id"] = scene["scene_id"]
                entry["scene_start_s"] = line["start_s"]
                entry["absolute_start_s"] = round(scene_offset_s + line["start_s"], 3)
            cursor_s = round(line["start_s"] + speech_dur + 0.4, 4)

        scene["duration_s"] = round(sum(float(s["duration_s"]) for s in shots), 4)
        scene["start_s"] = round(scene_offset_s, 4)

        # Dynamically anchor spot SFX to dialogue lines when at_line_id is provided
        for sfx in scene.get("sfx", []):
            if sfx.get("loop"):
                continue
            ref_lid = sfx.get("at_line_id")
            if ref_lid and ref_lid in line_starts:
                sfx["at_s"] = round(max(0.0, line_starts[ref_lid] + float(sfx.get("offset_s", 0.0))), 3)

        scene_offset_s = round(scene_offset_s + scene["duration_s"], 4)

    resolved["timing_mode"] = "dynamic"
    resolved["duration_s"] = round(scene_offset_s, 3)

    updated_manifest = copy.deepcopy(tts_manifest or {"lines": {}, "warnings": []})
    updated_manifest["lines"] = lines_manifest
    updated_manifest["total_duration_s"] = resolved["duration_s"]
    return resolved, updated_manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--tts-manifest", default="cache/tts/manifest.json")
    parser.add_argument("--out-episode", default="cache/timeline/resolved_episode.json")
    parser.add_argument("--sync-source", action="store_true", help="Write resolved dynamic durations back to --episode.")
    args = parser.parse_args()

    ep_path = Path(args.episode)
    if not ep_path.is_absolute():
        ep_path = ROOT / ep_path
    manifest_path = Path(args.tts_manifest)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    out_ep = Path(args.out_episode)
    if not out_ep.is_absolute():
        out_ep = ROOT / out_ep

    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    tts_manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
    resolved, updated_manifest = resolve_dynamic_timeline(episode, tts_manifest)

    out_ep.parent.mkdir(parents=True, exist_ok=True)
    out_ep.write_text(json.dumps(resolved, ensure_ascii=False, indent=2), encoding="utf-8")
    if manifest_path.exists():
        manifest_path.write_text(json.dumps(updated_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.sync_source:
        ep_path.write_text(json.dumps(resolved, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "timing_mode": resolved["timing_mode"],
        "fps": resolved["fps"],
        "total_duration_s": resolved["duration_s"],
        "scenes": [{"scene_id": s["scene_id"], "duration_s": s["duration_s"], "shots": len(s["camera_shots"]), "lines": len(s["dialogue"])} for s in resolved["scenes"]],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
