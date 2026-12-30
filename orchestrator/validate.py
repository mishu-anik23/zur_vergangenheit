#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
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
    if len(scenes) != 7:
        warnings.append(f"Expected 7 scenes, found {len(scenes)}")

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

    duration = 0
    for scene in scenes:
        scene_duration = float(scene.get("duration_s", 0))
        duration += scene_duration
        if not (scene.get("scene_id") and scene.get("environment") and scene.get("dialogue") is not None):
            missing.append(f"Invalid scene data: {scene.get('scene_id', '<unknown>')}")
        env_module = ROOT / "blender" / "scripts" / "lib" / f"env_{scene.get('environment')}.py"
        if scene.get("environment") and not env_module.exists():
            missing.append(str(env_module))
        shot_duration = sum(float(s.get("duration_s", 0)) for s in scene.get("camera_shots", []))
        if abs(shot_duration - scene_duration) > 0.01:
            warnings.append(f"{scene['scene_id']}: camera shots total {shot_duration}s != scene duration {scene_duration}s")

        for character in scene.get("characters_present", []):
            if character == "narrator":
                continue
            character_file = characters_dir / f"{character}.json"
            if not character_file.exists():
                missing.append(str(character_file))
        for line in scene.get("dialogue", []):
            voice_id = line.get("voice_id")
            if voice_id not in voices:
                missing.append(f"voice:{voice_id}")
            if not line.get("text_bn") or not line.get("text_en"):
                missing.append(f"dialogue:{line.get('line_id')}")
        for sfx in scene.get("sfx", []):
            asset = sfx.get("asset")
            sfx_file = ROOT / "data" / "assets" / "audio_sfx" / f"{asset}.wav"
            if asset and not sfx_file.exists():
                warnings.append(f"missing placeholder SFX: {asset}")

    if abs(duration - 840) > 30:
        warnings.append(f"Episode duration {duration}s is outside target 840 ±30s")

    return {"ok": not missing, "missing": sorted(set(missing)), "warnings": sorted(set(warnings)), "duration_s": duration}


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
