#!/usr/bin/env python3
"""Master pipeline orchestrator for Zur Vergangenheit Episode 1."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER_CANDIDATES = [
    ROOT.parent / "tools" / "blender-5.3.1-windows-x64" / "blender.exe",
    Path("C:/tools/blender-5.3.1-windows-x64/blender.exe"),
]
FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]


def find_tool(name: str, candidates: list[Path]) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def run_command(command: list) -> int:
    print("$", " ".join(map(str, command)), flush=True)
    return subprocess.run([str(x) for x in command], cwd=ROOT).returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument(
        "--stage",
        default="all",
        choices=["all", "sfx", "scenes", "render", "tts", "subs", "assemble", "burn_subs"],
    )
    parser.add_argument("--render-mode", default="cinematic", choices=["cinematic", "blender"])
    parser.add_argument("--scene")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    # Ensure SFX exist before validation if running full pipeline or sfx stage
    if args.stage in ("all", "sfx") and not args.dry_run:
        run_command([sys.executable, str(ROOT / "audio" / "sfx" / "generate_sfx.py"), "--out", "data/assets/audio_sfx"])

    validate = [
        sys.executable,
        str(ROOT / "orchestrator" / "validate.py"),
        "--episode",
        args.episode,
        "--out",
        "cache/logs/validation.json",
    ]
    if run_command(validate) != 0:
        print("Validation failed", file=sys.stderr)
        return 1
    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True}, ensure_ascii=False))
        return 0

    episode_path = ROOT / args.episode
    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    width, height = episode.get("resolution", [1920, 1080])
    render_fps = int(episode.get("fps", 30))

    summaries = {"validation": "ok", "render_mode": args.render_mode, "timings": {}, "stages": []}

    if args.stage == "all":
        # Run TTS first so dynamic speech-driven shot/scene timings drive rendering, subtitles, and audio mix
        stages = ["sfx", "tts", "subtitles", "build_scenes", "render_scenes", "assemble", "burn_subs"]
    else:
        stages = [args.stage]

    for stage in stages:
        start = time.time()
        status = "ok"
        failures = []

        if stage == "sfx":
            code = run_command(
                [sys.executable, str(ROOT / "audio" / "sfx" / "generate_sfx.py"), "--out", "data/assets/audio_sfx"]
            )
            if code != 0:
                failures.append("sfx")

        elif stage in ("build_scenes", "scenes"):
            blender = find_tool("blender", BLENDER_CANDIDATES)
            for scene in episode["scenes"]:
                if args.scene and scene["scene_id"] != args.scene:
                    continue
                output = ROOT / "cache" / "renders" / scene["scene_id"] / f"{scene['scene_id']}.blend"
                if not blender:
                    failures.append(f"{scene['scene_id']}: Blender executable not found")
                    continue
                code = run_command(
                    [
                        blender,
                        "--background",
                        "--python",
                        str(ROOT / "blender" / "scripts" / "build_scene.py"),
                        "--",
                        "--episode",
                        args.episode,
                        "--scene-id",
                        scene["scene_id"],
                        "--output",
                        str(output),
                    ]
                )
                if code != 0:
                    failures.append(scene["scene_id"])

        elif stage in ("render_scenes", "render"):
            if args.render_mode == "cinematic":
                for scene in episode["scenes"]:
                    if args.scene and scene["scene_id"] != args.scene:
                        continue
                    mp4 = ROOT / "cache" / "renders" / scene["scene_id"] / f"{scene['scene_id']}.mp4"
                    code = run_command(
                        [
                            sys.executable,
                            str(ROOT / "video" / "render_cinematic.py"),
                            "--episode",
                            args.episode,
                            "--scene-id",
                            scene["scene_id"],
                            "--shots-dir",
                            "data/assets/cinematic_shots",
                            "--resolution",
                            f"{width}x{height}",
                            "--fps",
                            str(render_fps),
                            "--out",
                            str(mp4),
                        ]
                    )
                    if code != 0:
                        failures.append(scene["scene_id"])
            else:
                blender = find_tool("blender", BLENDER_CANDIDATES)
                if not blender:
                    failures.append("Blender executable not found")
                else:
                    for scene in episode["scenes"]:
                        if args.scene and scene["scene_id"] != args.scene:
                            continue
                        blend = ROOT / "cache" / "renders" / scene["scene_id"] / f"{scene['scene_id']}.blend"
                        if blend.exists():
                            frame_dir = ROOT / "cache" / "renders" / scene["scene_id"] / "frames"
                            if frame_dir.exists():
                                shutil.rmtree(frame_dir)
                            frame_dir.mkdir(parents=True, exist_ok=True)
                            code = run_command(
                                [
                                    blender,
                                    "--background",
                                    str(blend),
                                    "--python",
                                    str(ROOT / "blender" / "scripts" / "render_scene.py"),
                                    "--",
                                    "--resolution",
                                    f"{width}x{height}",
                                    "--fps",
                                    str(render_fps),
                                    "--start",
                                    "1",
                                    "--end",
                                    str(int(round(scene["duration_s"] * render_fps))),
                                    "--output",
                                    str(frame_dir / "####.png"),
                                ]
                            )
                            if code != 0:
                                failures.append(scene["scene_id"])
                            else:
                                ffmpeg = find_tool("ffmpeg", FFMPEG_CANDIDATES)
                                mp4 = ROOT / "cache" / "renders" / scene["scene_id"] / f"{scene['scene_id']}.mp4"
                                if ffmpeg:
                                    encode_code = run_command(
                                        [
                                            ffmpeg,
                                            "-y",
                                            "-framerate",
                                            str(render_fps),
                                            "-i",
                                            str(frame_dir / "%04d.png"),
                                            "-c:v",
                                            "libx264",
                                            "-crf",
                                            "16",
                                            "-preset",
                                            "slow",
                                            "-pix_fmt",
                                            "yuv420p",
                                            str(mp4),
                                        ]
                                    )
                                    if encode_code != 0:
                                        failures.append(f"{scene['scene_id']}:encode")

        elif stage == "tts":
            code = run_command(
                [
                    sys.executable,
                    str(ROOT / "audio" / "tts" / "generate_vo.py"),
                    "--episode",
                    args.episode,
                    "--voices",
                    "config/voices.yaml",
                    "--out",
                    "cache/tts",
                    "--sync-episode",
                ]
            )
            if code != 0:
                failures.append("tts")
            else:
                # Reload dynamically resolved durations & timestamps for downstream stages
                episode = json.loads(episode_path.read_text(encoding="utf-8"))
                width, height = episode.get("resolution", [1920, 1080])
                render_fps = int(episode.get("fps", 30))

        elif stage in ("subtitles", "subs"):
            code = run_command(
                [
                    sys.executable,
                    str(ROOT / "audio" / "subtitles" / "align.py"),
                    "--tts-manifest",
                    "cache/tts/manifest.json",
                    "--episode",
                    args.episode,
                    "--out",
                    "cache/subtitles/ep01.srt",
                ]
            )
            if code != 0:
                failures.append("subtitles")

        elif stage == "assemble":
            clips = []
            for scene in episode["scenes"]:
                mp4 = ROOT / "cache" / "renders" / scene["scene_id"] / f"{scene['scene_id']}.mp4"
                if mp4.exists():
                    clips.append(str(mp4))
            code = run_command(
                [
                    sys.executable,
                    str(ROOT / "video" / "assemble.py"),
                    "--scene-clips",
                    *clips,
                    "--tts-manifest",
                    "cache/tts/manifest.json",
                    "--episode",
                    args.episode,
                    "--sfx-dir",
                    "data/assets/audio_sfx",
                    "--out",
                    "cache/video/ep01_rough.mp4",
                ]
            )
            if code != 0:
                failures.append("assemble")

        elif stage == "burn_subs":
            code = run_command(
                [
                    sys.executable,
                    str(ROOT / "video" / "burn_subs.py"),
                    "--in",
                    "cache/video/ep01_rough.mp4",
                    "--srt",
                    "cache/subtitles/ep01.srt",
                    "--out",
                    "output/ep01_merchant_privilege.mp4",
                ]
            )
            if code != 0:
                failures.append("burn_subs")

        if failures:
            status = "warn" if not args.strict else "error"
            if args.strict:
                summaries["stages"].append({"stage": stage, "status": status, "failures": failures})
                break
        summaries["stages"].append({"stage": stage, "status": status, "failures": failures})
        summaries["timings"][stage] = round(time.time() - start, 3)

    out = ROOT / "cache" / "logs" / "run_summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summaries, ensure_ascii=False, indent=2))
    return 1 if summaries["stages"] and any(s["status"] == "error" for s in summaries["stages"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
