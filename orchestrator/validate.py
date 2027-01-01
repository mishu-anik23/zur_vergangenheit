#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(episode_path: Path, characters_dir: Path) -> dict:
    missing = []
    warnings = []

    try:
        episode = json.loads(episode_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"ok": False, "missing": [str(exc)], "warnings": warnings}

    scenes = episode.get("scenes", [])
    if len(scenes) < 1:
        missing.append("No scenes defined in episode")

    voices = set()
    voice_file = ROOT / "config" / "voices.yaml"
    if voice_file.exists():
        try:
            import yaml
            voices = set((yaml.safe_load(voice_file.read_text(encoding="utf-8")) or {}).get("voices", {}).keys())
        except Exception:
            for line in voice_file.read_text(encoding="utf-8").splitlines():
                if line.startswith("  ") and line.endswith(":"):
                    voices.add(line.strip().rstrip(":"))

    shots_root = ROOT / "data" / "assets" / "cinematic_shots"
    duration = 0.0
    for scene in scenes:
        scene_id = scene.get("scene_id", "<unknown>")
        scene_duration = float(scene.get("duration_s", 0))
        duration += scene_duration
        if not (scene.get("scene_id") and scene.get("environment") and scene.get("dialogue") is not None):
            missing.append(f"Invalid scene data: {scene_id}")
        if scene_duration <= 0:
            missing.append(f"Non-positive scene duration: {scene_id}")

        env_module = ROOT / "blender" / "scripts" / "lib" / f"env_{scene.get('environment')}.py"
        if scene.get("environment") and not env_module.exists():
            missing.append(str(env_module))

        shots = scene.get("camera_shots", [])
        if shots and all("duration_s" in s for s in shots):
            shot_duration = sum(float(s.get("duration_s", 0)) for s in shots)
            if abs(shot_duration - scene_duration) > 0.10:
                warnings.append(f"{scene_id}: camera shots total {shot_duration:.2f}s != scene duration {scene_duration:.2f}s")

        for shot in shots:
            plate = shot.get("plate")
            if plate and plate != "title_card":
                plate_path = shots_root / plate
                if not plate_path.exists():
                    missing.append(f"shot_plate:{plate}")

        for character in scene.get("characters_present", []):
            if character == "narrator":
                continue
            character_file = characters_dir / f"{character}.json"
            if not character_file.exists():
                missing.append(str(character_file))

        prev_start = -1.0
        for line in scene.get("dialogue", []):
            voice_id = line.get("voice_id")
            if voice_id not in voices:
                missing.append(f"voice:{voice_id}")
            if not line.get("text_bn") or not line.get("text_en"):
                missing.append(f"dialogue:{line.get('line_id')}")
            start_s = float(line.get("start_s", 0.0))
            if start_s < prev_start:
                warnings.append(f"{scene_id}:{line.get('line_id')} start_s {start_s} precedes previous line {prev_start}")
            prev_start = start_s

        for sfx in scene.get("sfx", []):
            asset = sfx.get("asset")
            sfx_file = ROOT / "data" / "assets" / "audio_sfx" / f"{asset}.wav"
            if asset and not sfx_file.exists():
                warnings.append(f"missing SFX asset: {asset}")

    if duration < 30.0:
        warnings.append(f"Episode duration {duration:.1f}s is unexpectedly short")

    return {
        "ok": not missing,
        "missing": sorted(set(missing)),
        "warnings": sorted(set(warnings)),
        "timing_mode": episode.get("timing_mode", "dynamic"),
        "duration_s": round(duration, 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--characters-dir", default="data/characters")
    parser.add_argument("--out")
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    characters_dir = Path(args.characters_dir)
    if not characters_dir.is_absolute():
        characters_dir = ROOT / characters_dir

    result = validate(episode_path, characters_dir)
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
