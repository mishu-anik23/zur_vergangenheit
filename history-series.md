To programmatically generate your 3D animated series—from scene creation to final video—you can build a modular, Python-driven pipeline. This approach involves distinct stages: 3D scene creation and rendering, voiceover (TTS) generation, video composition with subtitles, and a central orchestrator to manage it all.

Below is a guide to the tech stack and workflow for each stage.

🧊 3D Scene Creation & Animation
This is the core of your visual pipeline, where you define your 3D world and animate it through code.

The Engine: Blender + Python (bpy): Blender is a powerful, open-source 3D creation suite with a comprehensive Python API (bpy). You can run it entirely headless (without a GUI) for automated batch processing, making it perfect for a programmatic pipeline.

AI-Assisted Scene Building (blenderwright): To accelerate development, you can use an AI assistant like Claude with blenderwright, an MCP server that lets you control Blender through natural language. It can generate models, set up scenes, and animate based on text prompts, bridging the gap between your script and the 3D scene.

Procedural Animation (scenic-bpy): For more structured, code-first animation, a framework like scenic-bpy allows you to declare scenes and animations using typed, composable Python components. You can define animations (e.g., a bouncing ball) and render them directly to MP4.

AI Text-to-3D for Asset Prototyping: For rapid asset creation, emerging AI models can generate 3D scenes from text prompts. Tools like WorldGen and PAT3D can create navigable 3D worlds or physics-augmented scenes from a single description.

Rendering Infrastructure: For final-quality output, you'll need GPU rendering. You can set up a Headless GPU VPS (Virtual Private Server) with an NVIDIA GPU and run Blender from the command line using CUDA or OptiX. Alternatively, JANCTION Render is a cloud rendering service that accepts .blend files or Python scripts and returns rendered frames or an MP4, requiring no local GPU setup.

🎙️ Voiceover Generation (Bengali TTS)
To generate your Bengali voiceovers with the required emotional depth and character distinction, you need a high-quality TTS solution with voice cloning capabilities.

bangla-ai-sdk: This is a dedicated Python SDK for the Bangla AI Gateway, offering state-of-the-art Bengali speech synthesis. It supports zero-shot voice cloning, allowing you to upload a short audio clip (3-10 seconds) to create a reusable voice profile for each character, ensuring consistency across episodes.

Maya 2 Native: An open-weight, multilingual speech model (Apache-2.0 license) that supports Bengali. It includes 20 built-in voices and also supports zero-shot and cross-lingual voice cloning, giving you the flexibility to run it locally on your own NVIDIA GPU.

Commercial APIs: Services like Speechify Simba 3.5 support Bengali and allow for voice cloning, providing a simpler, API-based solution if you prefer not to manage local models.

🎬 Video Composition & Subtitling
This stage involves assembling the rendered 3D scenes, the generated audio, and the subtitles into a final video file.

Video Editing (MoviePy): This Python library is ideal for programmatic video compositing. You can use it to concatenate scene clips, add text overlays, and combine video with the audio file. MoviePy handles all the complex work of encoding the final MP4.

Subtitle Generation (WhisperX): To create synchronized English subtitles, you can use WhisperX. It performs speech recognition and, crucially, word-level timestamp alignment (forced alignment), ensuring your subtitles appear at the exact right moment. It can output standard formats like SRT and VTT.

The Underlying Engine (FFmpeg): MoviePy is built on top of FFmpeg, a powerful command-line tool for video and audio conversion and manipulation. Having FFmpeg installed is a core requirement for the entire video processing pipeline.

🔄 The End-to-End Automated Pipeline
You can orchestrate the entire workflow with a master Python script. Here is a conceptual outline of the steps it would automate:

Scene Definition: The script reads your scene plan (e.g., from a JSON or YAML file) containing descriptions of the environment, characters, and actions.

3D Generation: For each scene, the script uses bpy or blenderwright to procedurally generate the 3D set, place characters, and set up cameras and lighting.

Animation & Rendering: The script applies keyframe animations or runs physics simulations. It then triggers a headless render, either locally or via a cloud service like JANCTION, to produce the sequence of frames or a raw video clip for the scene.

Voiceover Synthesis: The script takes the Bengali dialogue from your plan, sends it to the TTS service (e.g., bangla-ai-sdk) with the assigned voice profile for each character, and downloads the generated audio files.

Subtitle Creation: The script runs WhisperX on the generated Bengali audio to create a word-level timestamped SRT file for the English subtitles.

Final Assembly: Using MoviePy, the script takes all the rendered scene clips, concatenates them, adds the corresponding audio tracks, and overlays the synchronized SRT subtitles to produce the final episode video.

💎 Summary: The Recommended Tech Stack
Pipeline Stage	Recommended Tool(s)	Key Function
3D Scene & Animation	Blender (bpy)	Core 3D engine for procedural modeling, animation, and rendering
blenderwright	AI-assisted control of Blender for scene creation via natural language
Voiceover (Bengali)	bangla-ai-sdk	Dedicated Bengali TTS with zero-shot voice cloning for character voices
Maya 2 Native	Open-weight, multilingual TTS model supporting Bengali and voice cloning
Subtitles	WhisperX	Word-level timestamp alignment for perfect subtitle synchronization
Video Composition	MoviePy	Python library for programmatic video editing, compositing, and text overlays
Rendering Infrastructure	Headless GPU VPS / JANCTION Render	For scalable, high-performance rendering of 3D scenes
This programmatic approach gives you full control and scalability for your series. Are there any specific stages in this pipeline you'd like to explore in more detail?

i like the approach. could you please generate a complete pipleine instructions for scenes that you generate previously in mvp file for coding agent
The user wants a complete pipeline instruction document (an MVP spec) that a coding agent could follow to generate the scenes I described earlier. They want it as a file/spec for a coding agent. Let me create a comprehensive MVP specification that includes:

Project structure

Scene definitions with historical data

Technical specs for each scene

Pipeline instructions

Asset requirements

Voice/audio specs

Rendering specs

Orchestration code structure

Let me organize this as a proper MVP spec document that a coding agent could implement. I should focus on Episode 1 (which was the detailed scene plan), and make it concrete and code-ready.

Let me structure this properly:

Project overview

Directory structure

Dependencies/setup

Data schema (scene definitions in JSON/YAML)

Asset manifest

TTS voice profiles

Blender scene generation scripts

Video assembly

Orchestrator

Testing/validation

I'll make the scene data structured and machine-readable, include actual dialogue, include camera instructions that can be translated to bpy code, etc.

Let me write this out as a comprehensive MVP document.

MVP Pipeline Specification: Plassey 3D Animated Series
Episode 1 — "বণিকের বিশেষ অধিকার" (The Merchant's Privilege)
Target: A coding agent will implement a reproducible pipeline that generates Episode 1 from structured data. This document is the single source of truth.

1. Project Overview
Field	Value
Series	পলাশী: বিশ্বাসঘাতকতার বিজয়
Episode	01 — বণিকের বিশেষ অধিকার
Duration target	14 minutes (840 s)
Resolution	1920×1080, 24 fps
Language	Bengali VO + English subtitles (burned-in SRT)
Scenes	7 primary + 1 title card + 1 end card
Output	output/ep01_merchant_privilege.mp4
2. Repository Structure
text
history-series/
├── README.md
├── requirements.txt
├── config/
│   ├── pipeline.yaml
│   ├── voices.yaml
│   └── render.yaml
├── data/
│   ├── episodes/
│   │   └── ep01_merchant_privilege.json
│   ├── characters/
│   │   ├── job_charnock.json
│   │   ├── murshid_quli_khan.json
│   │   ├── mughal_officer.json
│   │   ├── bengali_merchant.json
│   │   ├── jomidar_agent.json
│   │   └── company_agent.json
│   └── assets/
│       ├── models/
│       ├── textures/
│       ├── hdri/
│       └── audio_sfx/
├── blender/
│   ├── scripts/
│   │   ├── build_scene.py        # master scene builder
│   │   ├── lib/
│   │   │   ├── env_hooghly.py
│   │   │   ├── env_darbar.py
│   │   │   ├── env_calcutta.py
│   │   │   ├── env_treasury.py
│   │   │   ├── characters.py
│   │   │   ├── camera_rigs.py
│   │   │   ├── lighting.py
│   │   │   └── props.py
│   │   └── render_scene.py
│   └── blend_templates/
├── audio/
│   ├── tts/
│   │   └── generate_vo.py
│   └── subtitles/
│       └── align.py
├── video/
│   ├── assemble.py
│   └── burn_subs.py
├── orchestrator/
│   ├── run_pipeline.py
│   └── validate.py
├── cache/
│   ├── renders/
│   ├── tts/
│   └── frames/
└── output/
3. Dependencies (requirements.txt)
text
bpy==4.2.0                # via bpy wheel (Linux only) or Blender subprocess
moviepy==1.0.3
pydub==0.25.1
whisperx==3.1.1
pysrt==1.1.2
pyyaml==6.0.1
pydantic==2.7.0
pillow==10.3.0
numpy==1.26.4
requests==2.32.0
tqdm==4.66.0
ffmpeg-python==0.2.0
System: FFmpeg ≥ 6.0, Blender 4.2 LTS (headless), CUDA 12.1 + NVIDIA driver ≥ 535.

Bengali TTS: bangla-ai-sdk (install via pip install bangla-ai-sdk) or Maya2 Native local weights if offline. Pipeline must support a TTS_BACKEND env var (bangla_ai | maya2_local).

4. Master Config (config/pipeline.yaml)
yaml
project:
  name: plassey_ep01
  fps: 24
  resolution: [1920, 1080]
  sample_rate: 48000

paths:
  episode_json: data/episodes/ep01_merchant_privilege.json
  characters_dir: data/characters
  blend_scripts: blender/scripts
  cache: cache
  output: output

render:
  engine: BLENDER_EEVEE_NEXT     # or CYCLES for final
  samples: 64
  denoise: true
  gpu: true
  per_scene_timeout_s: 3600

tts:
  backend: bangla_ai              # or maya2_local
  default_voice: "male_formal_01"
  speed_range: [0.85, 1.15]

subtitles:
  model: small                    # whisperx model
  language: bn
  output_format: srt
  max_chars_per_line: 42
  max_lines: 2

video:
  codec: libx264
  crf: 18
  preset: slow
  audio_codec: aac
  audio_bitrate: 192k
5. Episode Data Schema (data/episodes/ep01_merchant_privilege.json)
Every scene is described declaratively. The coding agent must not hardcode scene content — everything comes from this JSON.

json
{
  "episode_id": "ep01",
  "title_bn": "বণিকের বিশেষ অধিকার",
  "title_en": "The Merchant's Privilege",
  "year_range": "1651–1717",
  "scenes": [
    {
      "scene_id": "s01_hooghly_first_factory",
      "title_bn": "হুগলির প্রথম কুঠি",
      "title_en": "The First Factory at Hooghly",
      "year": 1651,
      "duration_s": 110,
      "environment": "hooghly_riverbank_dawn",
      "time_of_day": "dawn",
      "weather": "misty",
      "camera_shots": [
        {"id": "shot_01", "type": "wide", "target": "env", "duration_s": 12},
        {"id": "shot_02", "type": "medium", "target": "job_charnock", "duration_s": 15},
        {"id": "shot_03", "type": "close", "target": "job_charnock", "duration_s": 10},
        {"id": "shot_04", "type": "medium", "target": "bengali_merchant", "duration_s": 14},
        {"id": "shot_05", "type": "over_shoulder", "target": "mughal_officer", "duration_s": 13},
        {"id": "shot_06", "type": "wide_slow_push", "target": "env", "duration_s": 18},
        {"id": "shot_07", "type": "title_card", "duration_s": 8}
      ],
      "characters_present": [
        "job_charnock",
        "company_agent_1",
        "bengali_merchant",
        "mughal_officer",
        "local_fisherman_1",
        "local_fisherman_2",
        "mughal_guard_1",
        "mughal_guard_2",
        "coolie_1",
        "coolie_2",
        "coolie_3",
        "coolie_4"
      ],
      "dialogue": [
        {
          "line_id": "s01_d01",
          "character": "job_charnock",
          "voice_id": "job_charnock_en_bn",
          "text_bn": "এই মাটিতে আমরা শুধু একটি কুঠি চাই। ব্যবসার জন্য।",
          "text_en": "On this soil we ask only for a factory. For trade.",
          "start_s": 12.0,
          "shot_ref": "shot_02"
        },
        {
          "line_id": "s01_d02",
          "character": "bengali_merchant",
          "voice_id": "bengali_merchant_01",
          "text_bn": "কুঠি? না, সাহেব, আপনি জমি চাইছেন। জমি মানে ক্ষমতা।",
          "text_en": "A factory? No, sahib, you are asking for land. Land means power.",
          "start_s": 22.0,
          "shot_ref": "shot_04"
        },
        {
          "line_id": "s01_d03",
          "character": "job_charnock",
          "voice_id": "job_charnock_en_bn",
          "text_bn": "আমরা শুধু মাল রাখব, বিক্রি করব।",
          "text_en": "We will only store goods, sell goods.",
          "start_s": 33.0,
          "shot_ref": "shot_03"
        },
        {
          "line_id": "s01_d04",
          "character": "mughal_officer",
          "voice_id": "mughal_officer_01",
          "text_bn": "এরা আসে বাণিজ্যের নামে। থেকে যায় দুর্গের নামে।",
          "text_en": "They come in the name of trade. They stay in the name of forts.",
          "start_s": 40.0,
          "shot_ref": "shot_05"
        },
        {
          "line_id": "s01_d05",
          "character": "narrator",
          "voice_id": "narrator_bn_male",
          "text_bn": "১৬৫১। হুগলির তীরে প্রথম ইংরেজ কুঠি। শুরুটা ছোট ছিল।",
          "text_en": "1651. The first English factory on the Hooghly bank. The beginning was small.",
          "start_s": 50.0,
          "shot_ref": "shot_06"
        }
      ],
      "sfx": [
        {"asset": "river_waves_loop", "volume_db": -18, "loop": true},
        {"asset": "temple_bell_distant", "at_s": 5.0, "volume_db": -22},
        {"asset": "birds_hooghly_morning", "volume_db": -20, "loop": true},
        {"asset": "wooden_boat_creak", "at_s": 15.0, "volume_db": -24}
      ],
      "lighting": {
        "preset": "dawn_misty",
        "sun_elevation_deg": 8,
        "sun_azimuth_deg": 95,
        "fog_density": 0.35,
        "color_temp_k": 4200
      }
    }
    // ... 6 more scenes following identical schema
  ]
}
All 7 scenes must be represented. The coding agent should generate the remaining 6 scene objects from the Bengali scene plan already provided (Scene 2: দরবারে প্রথম আবেদন, Scene 3: কলকাতার জন্ম, Scene 4: ঘুষ ও জমিদারি, Scene 5: দস্তক, Scene 6: দুই নৌকা, Scene 7: রাজস্বের শূন্যতা).

6. Character Definition Schema (data/characters/*.json)
json
{
  "id": "job_charnock",
  "display_name_bn": "জব চার্নক",
  "display_name_en": "Job Charnock",
  "role": "protagonist_company",
  "era_years": [1651, 1690],
  "age_by_scene": {
    "s01_hooghly_first_factory": 46,
    "s03_birth_of_calcutta": 60
  },
  "appearance": {
    "outfit_1651": {
      "model": "models/characters/european_merchant_17c.glb",
      "materials": {
        "coat": "wool_black",
        "hat": "wide_brim_felt_black",
        "shirt": "linen_white",
        "boots": "leather_brown_dull"
      }
    }
  },
  "voice": {
    "voice_id": "job_charnock_en_bn",
    "backend": "bangla_ai",
    "clone_reference_audio": "assets/voices/charnock_ref.wav",
    "language": "bn",
    "accent_note": "English accent in Bengali, slightly formal"
  },
  "blender_rig": "rigs/humanoid_standard.blend",
  "idle_animation": "anims/idle_standing_breathing.blend"
}
Required character files: job_charnock, murshid_quli_khan, mughal_officer, bengali_merchant, jomidar_agent, company_agent, plus crowd archetypes (fisherman, coolie, mughal_guard, darbar_attendant, dutch_merchant, portuguese_merchant, shulko_officer).

7. Blender Script Architecture
7.1 blender/scripts/build_scene.py — master entrypoint
Contract:

text
python blender/scripts/build_scene.py \
    --episode data/episodes/ep01_merchant_privilege.json \
    --scene-id s01_hooghly_first_factory \
    --output cache/renders/s01/s01.blend
Behaviour:

Parse scene JSON.

Dispatch to environment builder based on environment key → env_hooghly.build().

Load character models from data/characters/*.json for characters_present.

Place characters on the environment's anchor grid (each env module exposes named anchors like char_job_pos, char_merchant_pos, coolie_area).

Apply lighting preset.

Build camera rigs from camera_shots — each shot becomes a named camera with keyframed animation spanning its duration_s.

Insert audio markers at each dialogue[].start_s so render timestamp alignment is deterministic.

Save .blend.

7.2 Environment Modules — required interface
Each blender/scripts/lib/env_*.py must expose:

python
def build(scene_cfg: dict) -> dict:
    """
    Constructs the environment in the current Blender scene.
    Returns {
        "anchors": {"char_a": (x,y,z), "char_b": (x,y,z), "crowd_area": {...}},
        "cameras": {"wide": CameraObj, "medium": CameraObj, ...},
        "lights": [...],
        "ground_y": float
    }
    """
Required environment modules:

env_hooghly.py — riverbank, wooden factory, boats, temple silhouette

env_darbar.py — Nawab's court, pillars, carpet, calligraphy walls

env_calcutta.py — mud, bamboo stakes, riverboats, huts

env_treasury.py — dark treasury, iron chests, candles, ledgers

Each module uses period-accurate primitives (see §7.4 asset list).

7.3 Camera Rig Rules (camera_rigs.py)
type	Behaviour
wide	35mm equiv, 1.6 m height, static with 0.5 m slow drift
wide_slow_push	35mm, dolly forward 3 m over shot duration
medium	50mm, target chest height, shallow DOF f/2.8
close	85mm, target face, f/2.0
over_shoulder	50mm, 0.6 m behind shoulder, 45° offset
title_card	Static orthographic overlay
7.4 Asset Manifest (minimum viable set)
Models (data/assets/models/):

european_merchant_17c.glb — coat, wide-brim hat

mughal_noble.glb — jama, turban, jeweled belt

mughal_officer.glb — simpler jama, spear rig

bengali_merchant.glb — dhoti, chadar, oiled hair

bengali_fisherman.glb — dhoti + gamcha, bare torso

coolie.glb — bare torso, cloth waist, carrying-pose rig

mughal_guard.glb — jama, turban, spear

dutch_merchant.glb — dark doublet (for crowd differentiation)

wooden_boat_small.glb

cargo_boat.glb

sailing_ship_17c.glb

factory_hut_bamboo.glb

factory_warehouse_brick.glb

temple_silhouette.glb

bamboo_stake.glb

sack_cargo.glb

iron_chest.glb

ledger_book.glb

candle_stand.glb

dastak_document.glb

Textures:

mud_ground_4k.jpg

river_water_normal_2k.png

bamboo_weave_2k.jpg

brick_old_2k.jpg

carpet_mughal_2k.jpg

wall_calligraphy_farsi_2k.png

dhoti_weave_1k.jpg

wool_black_1k.jpg

linen_white_1k.jpg

HDRI: dawn_misty_2k.hdr, day_clear_2k.hdr, dusk_warm_2k.hdr, night_candle_2k.hdr

SFX (data/assets/audio_sfx/):

river_waves_loop.wav

temple_bell_distant.wav

birds_hooghly_morning.wav

wooden_boat_creak.wav

darbar_ambience_loop.wav

mosquito_buzz_loop.wav

tabla_distant.wav

candle_flicker.wav

paper_rustle.wav

coin_bag_clink.wav

rain_light_loop.wav

Generation fallback: If a model doesn't exist, the builder must log MISSING_ASSET:<name> and render a placeholder grey primitive so the pipeline never blocks. A separate assets_audit.py reports missing assets after a dry run.

7.5 blender/scripts/render_scene.py
text
blender --background s01.blend \
  --python blender/scripts/render_scene.py -- \
  --engine BLENDER_EEVEE_NEXT \
  --resolution 1920x1080 --fps 24 \
  --start 0 --end 2640 \
  --output cache/renders/s01/frames/####.png
Encode frames → per-scene MP4:

text
ffmpeg -framerate 24 -i cache/renders/s01/frames/%04d.png \
       -c:v libx264 -crf 16 -preset slow \
       cache/renders/s01/s01.mp4
8. Voiceover Generation
8.1 audio/tts/generate_vo.py contract
text
python audio/tts/generate_vo.py \
    --episode data/episodes/ep01_merchant_privilege.json \
    --voices config/voices.yaml \
    --out cache/tts/
Behaviour:

For each dialogue[] across all scenes, call the configured TTS backend with text_bn, voice_id, and optional clone_reference_audio.

Save as cache/tts/{line_id}_{voice_id}.wav (48 kHz, mono, 16-bit).

Duration check: If generated audio duration exceeds (next_line.start_s - line.start_s) - 0.3, re-run with speed = current_duration / target_duration (clamped to speed_range). Log TIMING_WARN if still over.

Write manifest cache/tts/manifest.json with {line_id: {path, duration_s, speed}}.

8.2 config/voices.yaml
yaml
voices:
  job_charnock_en_bn:
    backend: bangla_ai
    clone_reference_audio: assets/voices/charnock_ref.wav
    gender: male
    style: formal
  mughal_officer_01:
    backend: bangla_ai
    gender: male
    style: sombre
  bengali_merchant_01:
    backend: bangla_ai
    gender: male
    style: colloquial
  narrator_bn_male:
    backend: bangla_ai
    gender: male
    style: narrator
    speed: 0.95
  murshid_quli_khan_01:
    backend: bangla_ai
    gender: male
    style: authoritative
  jomidar_agent_01:
    backend: bangla_ai
    gender: male
    style: cunning
9. Subtitle Alignment
9.1 audio/subtitles/align.py
text
python audio/subtitles/align.py \
    --tts-manifest cache/tts/manifest.json \
    --episode data/episodes/ep01_merchant_privilege.json \
    --out cache/subtitles/ep01.srt
Behaviour:

Concatenate all TTS wavs in start_s order into cache/tts/ep01_vo_full.wav using pydub.

Run whisperx --model small --language bn --align --output_format srt on the concatenated file.

Override the SRT text with text_en from the episode JSON (WhisperX is used only for timing, not translation). Align line-by-line by index.

Enforce max_chars_per_line=42, max_lines=2 — split long lines.

Validate all cue times lie within [scene_start, scene_end].

Fallback: If WhisperX alignment fails, fall back to the start_s values in the JSON and compute end from tts.manifest[line].duration_s + 0.5s.

10. Video Assembly
10.1 video/assemble.py
text
python video/assemble.py \
    --scene-clips cache/renders/*/s*.mp4 \
    --tts-manifest cache/tts/manifest.json \
    --episode data/episodes/ep01_merchant_privilege.json \
    --sfx-dir data/assets/audio_sfx/ \
    --out cache/video/ep01_rough.mp4
Behaviour (MoviePy):

Load scene clips in scene_id order.

Concatenate with concatenate_videoclips.

Build audio bed:

VO track: overlay each cache/tts/{line_id}.wav at line.start_s on silence of total duration.

SFX track: overlay each sfx[] entry at at_s (or loop for full scene).

Mix with pydub (VO −3 dB, SFX −12 dB default).

Attach mixed audio to final video.

Export libx264 / crf 18 / aac 192k.

10.2 video/burn_subs.py
text
python video/burn_subs.py \
    --in cache/video/ep01_rough.mp4 \
    --srt cache/subtitles/ep01.srt \
    --out output/ep01_merchant_privilege.mp4
Uses ffmpeg -vf "subtitles=ep01.srt:force_style='FontName=Noto Sans Bengali,FontSize=22,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=3,Outline=1,Shadow=1,MarginV=40'. Requires the Noto Sans Bengali + Noto Sans font family installed on the render host.

11. Orchestrator
11.1 orchestrator/run_pipeline.py
text
python orchestrator/run_pipeline.py \
    --episode data/episodes/ep01_merchant_privilege.json \
    --stage all              # all | scenes | render | tts | subs | assemble
    --scene s01_hooghly_first_factory   # optional filter
    --dry-run                # validates data + assets only
Stage order:

text
validate → build_scenes → render_scenes → tts → subtitles → assemble → burn_subs
Rules:

Each stage is idempotent — skip if output exists and is newer than inputs (hash manifest in cache/*/manifest.json).

--scene filter applies only to build_scenes and render_scenes.

On failure, write cache/logs/{stage}_{scene}.error.json and continue other scenes (unless --strict).

Emit cache/logs/run_summary.json with per-stage status and timing.

11.2 orchestrator/validate.py
Run before any render:

Every characters_present[] in episode JSON resolves to data/characters/{name}.json.

Every environment resolves to blender/scripts/lib/env_{env}.py.

Every dialogue.voice_id present in config/voices.yaml.

Every sfx.asset exists under data/assets/audio_sfx/.

Every model/texture referenced by character/env modules exists or is on the allowed-placeholder list.

Output: cache/logs/validation.json with {ok: bool, missing: [...], warnings: [...]}.

12. Per-Scene Render Budget & Scheduling
Scene	Env module	Camera shots	Est. frames	Est. EEVEE render
s01	hooghly	7	2640	~18 min
s02	darbar	5	2160	~15 min
s03	calcutta	6	2400	~17 min
s04	treasury	5	1920	~13 min
s05	hooghly	6	2400	~17 min
s06	hooghly	5	1920	~13 min
s07	treasury	6	2160	~15 min
Total		40	15 600	~1.8 h GPU
Parallelise across scenes with max_workers=2 (GPU memory bound). Each scene render runs in its own blender --background subprocess.

13. Coding Agent Task Breakdown
The coding agent should implement in this order:

validate.py + data/characters/*.json — generate stubs for all 6 hero characters + 7 crowd archetypes.

ep01_merchant_privilege.json — fully populate all 7 scenes from the Bengali scene plan (dialogue, cameras, sfx, lighting).

env_hooghly.py — first environment module; must run standalone with --dry-run returning anchors and cameras.

characters.py — model loader that reads character JSON and places on anchors; placeholder fallback.

camera_rigs.py — all 6 shot types implemented and unit-tested via a 24-frame test render.

build_scene.py — integrates 3–5 for s01 end-to-end.

render_scene.py — subprocess wrapper + ffmpeg encode; produce s01.mp4.

generate_vo.py — with timing auto-adjust logic; produce manifest.json.

align.py — WhisperX wrapper + fallback; produce ep01.srt.

assemble.py + burn_subs.py — combine into output/ep01_merchant_privilege.mp4.

run_pipeline.py — idempotency + stage filters + summary.

Repeat 3–7 for env_darbar, env_calcutta, env_treasury to cover the remaining scenes.

14. Acceptance Criteria (MVP Definition of Done)
□ python orchestrator/run_pipeline.py --dry-run exits 0 with validation.ok == true.
□ All 7 scenes render to MP4 without missing-asset crashes (placeholders permitted, logged).
□ Every dialogue line has a matching cache/tts/{line_id}.wav whose duration fits its start_s → next.start_s slot (or TIMING_WARN logged).
□ ep01.srt contains exactly one cue per dialogue line, English text, ≤2 lines each, all timings within scene bounds.
□ Final output/ep01_merchant_privilege.mp4 is 840 s ± 30 s, 1920×1080, 24 fps, audio-video sync verified by ffprobe showing no -start offsets.
□ run_pipeline.py --stage all from clean cache/ completes in < 4 hours on a single RTX 3090.
□ A second run of --stage all skips all cached artefacts (idempotency check via log).
15. Environment Bootstrap (for the coding agent)
bash
# 1. System
sudo apt install ffmpeg fonts-noto fonts-noto-bengali python3.11-venv

# 2. Python
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Blender (headless, standalone)
wget https://download.blender.org/release/Blender4.2/blender-4.2.0-linux-x64.tar.xz
tar -xf blender-4.2.0-linux-x64.tar.xz && export BLENDER_BIN=$PWD/blender-4.2.0-linux-x64/blender

# 4. CUDA check
nvidia-smi  # must show ≥ 12 GB VRAM for concurrent scene renders

# 5. TTS auth (if bangla_ai)
export BANGLA_AI_API_KEY=...