# Zur Vergangenheit

Cinematic & procedural 3D pipeline for *পলাশী: বিশ্বাসঘাতকতার বিজয়*, Episode 1 — **বণিকের বিশেষ অধিকার** (*The Merchant's Privilege*, 1651–1717, 14 minutes / 840 seconds, 1920×1080 @ 24 fps).

## Capabilities

- **Photorealistic Cinematic Shot Pipeline (`video/render_cinematic.py`)**: Renders all 7 scenes (39 shots, 840 s exact) at `1920×1080` @ `24 fps` using photorealistic historical 16:9 shot plates (`data/assets/cinematic_shots/`), smooth subpixel Ken Burns camera pushes/pans, scene-matched film grading, candle flicker, 35mm cinema grain, and custom bilingual period title cards.
- **Upgraded Blender 3D Scene Pipeline (`blender/scripts/`)**:
  - Multi-part historical 3D environments: Hooghly riverbank with sculpted terrain, rippling water, Bengali *chala* factory warehouse, wooden *ghat*, curved *pansi* cargo boats, arched palm frond groves, and wax-sealed *dastak* scroll; enclosed Mughal Darbar hall with scalloped multifoil arches, fluted pillars, *masnad* dais, and candelabras; monsoon Sutanuti/Kalikata mudflats with puddles, village huts, and bamboo groves; vaulted stone treasury with oak table, open ledger book, burlap coin pouch with mohur coins, flickering candles, and iron-banded chests.
  - Sculpted anatomical period humanoids with Subsurface Scattering skin, PBR cloth/metal/wood shaders, dialogue-synchronized head/breathing animation, and automatic external `.glb`/`.fbx`/`.obj` character model import (`data/assets/models/characters/`).
  - Animated camera rigs targeting characters and props with subtle Depth of Field.
- **Real Bengali Neural Voiceover (`audio/tts/generate_vo.py`)**: Synthesizes all 37 Bengali dialogue & narration lines using `edge-tts` (`bn-BD-PradeepNeural` and `bn-IN-BashkarNeural` with character-specific pitch/rate tuning in `config/voices.yaml`), normalized to 48 kHz WAV.
- **Historical Ambient & Foley SFX (`audio/sfx/generate_sfx.py`)**: Generates all 11 scene SFX assets (`data/assets/audio_sfx/`) plus a continuous period tanpura ambient drone.
- **Full Audio Mixing & Subtitles (`video/assemble.py`, `audio/subtitles/align.py`, `video/burn_subs.py`)**: Mixes timed Bengali voiceover, looped/spot SFX, and ducked underscore into a stereo 48 kHz soundtrack, aligns English `.srt` subtitles, and outputs `output/ep01_merchant_privilege.mp4` with both burned-in subtitles and an embedded `mov_text` soft subtitle track.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Required tools on `PATH`:
- Blender 4.2+ / 5.3+ (`blender`)
- FFmpeg 6+ (`ffmpeg`, `ffprobe`)

## Run Full Episode Pipeline

```powershell
# Validate data & assets
python orchestrator/run_pipeline.py --dry-run

# Full 14-minute 1920x1080 @ 24fps episode with real Bengali VO, SFX, and subtitles
python orchestrator/run_pipeline.py --stage all --render-mode cinematic --strict

# Or render frames directly from the upgraded Blender 3D scenes (recommended on GPU)
python orchestrator/run_pipeline.py --stage all --render-mode blender
```

Run individual stages:

```powershell
python orchestrator/run_pipeline.py --stage sfx
python orchestrator/run_pipeline.py --stage scenes
python orchestrator/run_pipeline.py --stage tts
python orchestrator/run_pipeline.py --stage subs
python orchestrator/run_pipeline.py --stage assemble
python orchestrator/run_pipeline.py --stage burn_subs
```

## Validation

```powershell
python -m unittest discover -s tests -v
python orchestrator/validate.py --episode data/episodes/ep01_merchant_privilege.json --out cache/logs/validation.json
```

Final rendered episode: `output/ep01_merchant_privilege.mp4` (generated locally under gitignored `output/`).
