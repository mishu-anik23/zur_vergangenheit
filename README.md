# Zur Vergangenheit

Procedural Blender pipeline for *পলাশী: বিশ্বাসঘাতকতার বিজয়*, Episode 1 — **বণিকের বিশেষ অধিকার** (The Merchant's Privilege).

## Implemented MVP

- Declarative episode data with all 7 scenes, 840-second target duration, dialogue, camera shots, SFX, and lighting.
- Character and voice configuration data.
- Blender scene builders for Hooghly, Nawab's court, Calcutta, and treasury environments.
- Placeholder-safe character and camera helpers.
- TTS manifest fallback using silent WAV assets, subtitle SRT fallback, and FFmpeg assembly hooks.
- Data validation and idempotent pipeline orchestration.
- Low-resource preview rendering is configured for 480×270 at 6 fps; change the episode settings and render policy for production output.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

FFmpeg and Blender are optional for data and subtitle validation, but required for scene rendering:

- Blender 4.2 LTS on `PATH` as `blender`
- FFmpeg 6+ on `PATH`
- Noto Sans Bengali font for burned-in subtitles

## Use

```powershell
python orchestrator/run_pipeline.py --dry-run
python orchestrator/run_pipeline.py --stage all
python orchestrator/run_pipeline.py --stage tts
python orchestrator/run_pipeline.py --stage subs
```

Run one scene with Blender installed:

```powershell
python orchestrator/run_pipeline.py --stage scenes --scene s01_hooghly_first_factory
```

Build the scene directly inside Blender:

```powershell
blender --background --python blender/scripts/build_scene.py -- --episode data/episodes/ep01_merchant_privilege.json --scene-id s01_hooghly_first_factory --output cache/renders/s01/s01.blend
```

The seven generated `.blend` scenes are stored under `cache/renders/`. A still preview for each scene is stored under `cache/preview/<scene_id>/0001.png`, and `cache/preview/scene-preview.mp4` is a short, silent scene reel for review. These previews are not the full episode render.

## Validation

```powershell
python -m unittest discover -s tests -v
python orchestrator/validate.py --episode data/episodes/ep01_merchant_privilege.json --out cache/logs/validation.json
```

Generated files are written under `cache/` and `output/`. The current character models are procedural stand-ins, SFX assets are not included, and the TTS step creates silent WAV files unless a real TTS backend is added. The six-fps setting is for previews, not the 24-fps production target in the original specification.
