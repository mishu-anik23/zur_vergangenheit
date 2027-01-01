# Zur Vergangenheit

Dynamic full-HD cinematic & procedural 3D pipeline for *পলাশী: বিশ্বাসঘাতকতার বিজয়*, Episode 1 — **বণিকের বিশেষ অধিকার** (*The Merchant's Privilege*, 1651–1717, speech-driven dynamic duration, 1920×1080 @ 30 fps).

## Capabilities

- **Dynamic Speech-Driven Timeline (`orchestrator/timeline.py`)**: Automatically computes every shot duration, scene duration, speaker-synced dialogue offset, and spot Foley cue directly from the synthesized Bengali neural voiceover durations — removing artificial padding and dead air while ensuring natural conversational handoffs between characters.
- **Photorealistic + Documentary Historical Shot Pipeline (`video/render_cinematic.py`, `video/generate_fact_plates.py`)**:
  - Combines 14 photorealistic 16:9 historical period plates with 7 museum-grade 1920×1080 Bengali/English historical cartography and fact-illustration plates (`data/assets/cinematic_shots/`): 1651 Hooghly trade map, Shah Shuja's *Nishan* (₹3,000/yr), 1690 Sutanuti–Kalikata–Gobindapur map, 1698 Zamindari deal (₹16,000 + ₹1,300), 1717 Emperor Farrukhsiyar *Farman* & *Dastak* abuse, Two Boats customs inequality (2.5–5% vs 0%), and the 1651→1757 Road to Plassey summary.
  - Renders all 7 scenes (`52` speaker-synced shots) at `1920×1080` @ `30 fps` with sinusoidal ease-in/out Ken Burns motion, scene-matched film grading, optical `xfade` dissolves between shots (no mid-scene dips to black), and HarfBuzz (`libass`) Bengali period title cards.
- **Smooth Multi-Character Bengali Neural Voiceover (`audio/tts/generate_vo.py`)**: Synthesizes all 44 historically enriched Bengali dialogue & narration lines via `edge-tts` (`config/voices.yaml`), trims leading/trailing digital silence, applies subtle character-specific EQ coloration and broadcast loudness normalization (`48 kHz` WAV).
- **Historical Ambient & Foley SFX (`audio/sfx/generate_sfx.py`)**: Generates 12 non-silent 48 kHz historical ambient/Foley WAV assets (`data/assets/audio_sfx/`) plus a continuous period tanpura drone.
- **Spatially Staged Stereo Mix & Speaker-Labeled Subtitles (`video/assemble.py`, `audio/subtitles/align.py`, `video/burn_subs.py`)**: Mixes subtly panned Bengali dialogue, crossfaded scene ambience, dynamically anchored Foley SFX, and Hann-smoothed sidechain ducking into a 48 kHz stereo master track, aligns speaker-labeled English subtitles, and outputs `output/ep01_merchant_privilege.mp4` with both burned-in subtitles and an embedded `mov_text` soft subtitle track.
- **Upgraded Blender 3D Scene Pipeline (`blender/scripts/`)**: Multi-part historical 3D environments (Hooghly, Darbar, Calcutta, Treasury), sculpted period humanoids, PBR shaders, and 30 fps dynamic camera rigs.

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
# Regenerate documentary map & fact plates (optional — committed under data/assets/cinematic_shots/)
python video/generate_fact_plates.py

# Validate data & assets
python orchestrator/run_pipeline.py --dry-run

# Full dynamic 1920x1080 @ 30fps episode (TTS -> dynamic timeline -> subtitles -> scenes -> render -> mix -> burn_subs)
python orchestrator/run_pipeline.py --stage all --render-mode cinematic --strict

# Or render frames directly from the upgraded Blender 3D scenes (recommended on GPU)
python orchestrator/run_pipeline.py --stage all --render-mode blender
```

Run individual stages:

```powershell
python orchestrator/run_pipeline.py --stage sfx
python orchestrator/run_pipeline.py --stage tts
python orchestrator/run_pipeline.py --stage subs
python orchestrator/run_pipeline.py --stage scenes
python orchestrator/run_pipeline.py --stage render
python orchestrator/run_pipeline.py --stage assemble
python orchestrator/run_pipeline.py --stage burn_subs
```

## Validation

```powershell
python -m unittest discover -s tests -v
python orchestrator/validate.py --episode data/episodes/ep01_merchant_privilege.json --out cache/logs/validation.json
```

Final rendered episode: `output/ep01_merchant_privilege.mp4` (generated locally under gitignored `output/`).
