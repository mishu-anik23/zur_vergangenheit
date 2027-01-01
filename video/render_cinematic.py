#!/usr/bin/env python3
"""Render photorealistic 1920x1080 @ 24fps cinematic scenes from high-res shot plates + period title cards."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]

# Per-scene, per-shot directorial framing plan:
# (plate_rel_path, fx, fy, z_start, z_end, pan_dx, pan_dy, grade_preset)
SHOT_PLAN = {
    "s01_hooghly_first_factory": {
        "shot_01": ("s01_hooghly_first_factory/shot_01.jpg", 0.50, 0.52, 1.00, 1.12, 0.04, -0.01, "dawn_misty"),
        "shot_02": ("s03_birth_of_calcutta/shot_04.jpg", 0.50, 0.44, 1.04, 1.16, 0.01, 0.00, "dawn_warm_adapt"),
        "shot_03": ("s03_birth_of_calcutta/shot_04.jpg", 0.50, 0.38, 1.24, 1.38, -0.01, 0.00, "dawn_warm_adapt"),
        "shot_04": ("s06_two_boats/shot_02.jpg", 0.50, 0.42, 1.04, 1.16, -0.02, 0.00, "dawn_misty"),
        "shot_05": ("s05_dastak/shot_03.jpg", 0.68, 0.42, 1.18, 1.32, -0.02, 0.00, "dawn_misty"),
        "shot_06": ("s01_hooghly_first_factory/shot_01.jpg", 0.44, 0.50, 1.02, 1.24, -0.04, -0.01, "dawn_misty"),
    },
    "s02_nawab_petition": {
        "shot_01": ("s02_nawab_petition/shot_01.jpg", 0.50, 0.52, 1.00, 1.12, 0.03, 0.00, "darbar_afternoon"),
        "shot_02": ("s02_nawab_petition/shot_02.jpg", 0.53, 0.48, 1.02, 1.18, 0.00, -0.02, "darbar_afternoon"),
        "shot_03": ("s02_nawab_petition/shot_01.jpg", 0.38, 0.56, 1.55, 1.72, 0.01, -0.01, "darbar_afternoon"),
        "shot_04": ("s02_nawab_petition/shot_02.jpg", 0.54, 0.40, 1.48, 1.68, 0.00, -0.01, "darbar_afternoon"),
    },
    "s03_birth_of_calcutta": {
        "shot_01": ("s03_birth_of_calcutta/shot_01.jpg", 0.50, 0.54, 1.00, 1.14, 0.04, 0.00, "overcast_monsoon"),
        "shot_02": ("s03_birth_of_calcutta/shot_04.jpg", 0.50, 0.46, 1.02, 1.14, -0.02, 0.00, "overcast_monsoon"),
        "shot_03": ("s03_birth_of_calcutta/shot_03.jpg", 0.50, 0.44, 1.02, 1.16, 0.02, 0.00, "overcast_monsoon"),
        "shot_04": ("s03_birth_of_calcutta/shot_04.jpg", 0.50, 0.36, 1.26, 1.44, 0.00, -0.01, "overcast_monsoon"),
        "shot_05": ("s03_birth_of_calcutta/shot_01.jpg", 0.54, 0.50, 1.02, 1.24, 0.03, -0.01, "overcast_monsoon"),
    },
    "s04_bribes_zamindari": {
        "shot_01": ("s04_bribes_zamindari/shot_01.jpg", 0.50, 0.50, 1.00, 1.12, 0.02, 0.00, "night_candle"),
        "shot_02": ("s04_bribes_zamindari/shot_01.jpg", 0.35, 0.44, 1.55, 1.72, 0.01, -0.01, "night_candle"),
        "shot_03": ("s04_bribes_zamindari/shot_03.jpg", 0.50, 0.54, 1.02, 1.18, 0.02, 0.01, "night_candle"),
        "shot_04": ("s04_bribes_zamindari/shot_01.jpg", 0.72, 0.44, 1.55, 1.72, -0.01, -0.01, "night_candle"),
    },
    "s05_dastak": {
        "shot_01": ("s05_dastak/shot_01.jpg", 0.52, 0.52, 1.00, 1.12, 0.03, 0.00, "day_clear"),
        "shot_02": ("s07_empty_revenue/shot_05.jpg", 0.62, 0.68, 1.38, 1.56, -0.02, 0.00, "day_parchment_adapt"),
        "shot_03": ("s05_dastak/shot_03.jpg", 0.64, 0.46, 1.02, 1.18, -0.01, -0.01, "day_clear"),
        "shot_04": ("s05_dastak/shot_01.jpg", 0.66, 0.50, 1.60, 1.78, 0.00, -0.01, "day_clear"),
        "shot_05": ("s05_dastak/shot_01.jpg", 0.75, 0.54, 1.35, 1.18, -0.04, 0.00, "day_clear"),
    },
    "s06_two_boats": {
        "shot_01": ("s06_two_boats/shot_01.jpg", 0.50, 0.52, 1.00, 1.12, 0.02, 0.00, "day_hot"),
        "shot_02": ("s06_two_boats/shot_02.jpg", 0.50, 0.44, 1.02, 1.18, -0.01, 0.00, "day_hot"),
        "shot_03": ("s06_two_boats/shot_01.jpg", 0.74, 0.58, 1.68, 1.85, -0.01, -0.01, "day_hot"),
        "shot_04": ("s07_empty_revenue/shot_05.jpg", 0.61, 0.68, 1.42, 1.62, 0.01, 0.00, "day_parchment_adapt"),
        "shot_05": ("s06_two_boats/shot_01.jpg", 0.50, 0.50, 1.16, 1.02, 0.00, -0.01, "day_hot"),
    },
    "s07_empty_revenue": {
        "shot_01": ("s07_empty_revenue/shot_04.jpg", 0.50, 0.48, 1.00, 1.10, 0.03, 0.00, "night_candle"),
        "shot_02": ("s04_bribes_zamindari/shot_01.jpg", 0.52, 0.64, 1.52, 1.72, 0.01, 0.01, "night_candle"),
        "shot_03": ("s02_nawab_petition/shot_02.jpg", 0.53, 0.44, 1.38, 1.56, 0.00, -0.01, "night_candle_adapt"),
        "shot_04": ("s07_empty_revenue/shot_04.jpg", 0.48, 0.64, 1.02, 1.34, 0.00, 0.03, "night_candle"),
        "shot_05": ("s07_empty_revenue/shot_05.jpg", 0.46, 0.50, 1.02, 1.18, 0.02, 0.00, "night_candle"),
    },
}

GRADE_FILTERS = {
    "dawn_misty": "eq=contrast=1.04:brightness=0.01:saturation=1.06,colorbalance=rs=0.04:gs=0.01:bs=-0.04:rh=0.05:bh=-0.04",
    "dawn_warm_adapt": "eq=contrast=1.05:brightness=0.02:saturation=0.98,colorbalance=rs=0.08:gs=0.03:bs=-0.10:rm=0.07:gm=0.02:bm=-0.09:rh=0.10:bh=-0.10",
    "darbar_afternoon": "eq=contrast=1.06:brightness=0.00:saturation=1.08,colorbalance=rs=0.03:gs=0.01:bs=-0.03",
    "overcast_monsoon": "eq=contrast=1.06:brightness=-0.01:saturation=0.88,colorbalance=rs=-0.04:gs=0.01:bs=0.05",
    "night_candle": "eq=contrast=1.08:brightness=-0.02:saturation=1.05,colorbalance=rs=0.06:gs=0.01:bs=-0.05",
    "night_candle_adapt": "eq=contrast=1.18:brightness=-0.14:saturation=0.90,colorbalance=rs=0.10:gs=0.01:bs=-0.12:rm=0.08:bm=-0.10",
    "day_clear": "eq=contrast=1.05:brightness=0.01:saturation=1.06",
    "day_parchment_adapt": "eq=contrast=1.02:brightness=0.09:saturation=0.95,colorbalance=rs=0.03:gs=0.03:bs=0.02",
    "day_hot": "eq=contrast=1.07:brightness=0.02:saturation=1.08,colorbalance=rs=0.05:gs=0.02:bs=-0.04",
}


def find_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in FFMPEG_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    raise RuntimeError("ffmpeg executable not found on PATH.")


def _load_font(candidates: list[str], size: int):
    for path in candidates:
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    return ImageFont.load_default()


def _escape_ffmpeg_filter_path(path: Path) -> str:
    posix = path.resolve().as_posix()
    return posix.replace(":", "\\:").replace("'", "\\'")


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def _render_bengali_overlay_with_libass(
    base_png: Path,
    out_png: Path,
    title_bn: str,
    width: int,
    height: int,
    y_frac: float = 0.49,
) -> bool:
    """Overlay complex-script Bengali text using FFmpeg libass/HarfBuzz for proper conjunct shaping."""
    if not title_bn.strip():
        return False
    try:
        ffmpeg = find_ffmpeg()
    except RuntimeError:
        return False

    font_size = max(24, int(round(height * 0.082)))
    cx = int(round(width / 2))
    cy = int(round(height * y_frac))
    ass_path = out_png.with_suffix(".bn.ass")
    # ASS colors are &HAABBGGRR; cream RGB(242, 232, 210) -> &H00D2E8F2
    ass_content = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: BnTitle,Nirmala UI,{font_size},&H00D2E8F2,&H000000FF,&H40000000,&H00000000,"
        "1,0,0,0,100,100,0,0,1,0,2,5,60,60,0,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        f"Dialogue: 0,0:00:00.00,0:00:05.00,BnTitle,,0,0,0,,{{\\pos({cx},{cy})}}{_escape_ass_text(title_bn)}\n"
    )
    ass_path.write_text(ass_content, encoding="utf-8")
    try:
        ass_escaped = _escape_ffmpeg_filter_path(ass_path)
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(base_png),
                "-vf",
                f"ass='{ass_escaped}'",
                "-frames:v",
                "1",
                str(out_png),
            ],
            check=True,
        )
        return out_png.exists() and out_png.stat().st_size > 0
    except Exception:
        return False
    finally:
        ass_path.unlink(missing_ok=True)


def render_title_card_image(scene_cfg: dict, episode: dict, out_png: Path, width: int = 1920, height: int = 1080) -> Path:
    """Create a rich, museum-grade historical period title card image with gold filigree framing."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), (14, 11, 9))
    draw = ImageDraw.Draw(img)

    # Subtle radial warm parchment vignette background
    for i in range(0, 60):
        t = i / 59.0
        r = int(34 - 22 * t)
        g = int(25 - 16 * t)
        b = int(17 - 10 * t)
        pad_x = int(width * 0.45 * (1.0 - t))
        pad_y = int(height * 0.45 * (1.0 - t))
        draw.rectangle([pad_x, pad_y, width - pad_x, height - pad_y], outline=(r, g, b), width=8)
    img = img.filter(ImageFilter.GaussianBlur(radius=36))
    draw = ImageDraw.Draw(img)

    gold = (206, 166, 94)
    gold_dim = (132, 102, 54)
    cream = (242, 232, 210)
    sub_col = (196, 182, 154)

    # Double ornamental border
    m1, m2 = int(width * 0.055), int(width * 0.064)
    draw.rectangle([m1, m1, width - m1, height - m1], outline=gold_dim, width=2)
    draw.rectangle([m2, m2, width - m2, height - m2], outline=gold, width=1)

    # Fonts (Noto Serif / Georgia for English; libass+HarfBuzz with Nirmala UI for Bengali shaping)
    bn_fonts = ["C:/Windows/Fonts/Nirmala.ttc", "C:/Windows/Fonts/NirmalaB.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    en_serif = ["C:/Windows/Fonts/NotoSerif-Regular.ttf", "C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/NotoSans-Regular.ttf"]
    en_bold = ["C:/Windows/Fonts/NotoSerif-Bold.ttf", "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/NotoSans-Bold.ttf"]

    f_year = _load_font(en_bold, int(height * 0.052))
    f_bn = _load_font(bn_fonts, int(height * 0.072))
    f_en = _load_font(en_serif, int(height * 0.044))
    f_series = _load_font(en_serif, int(height * 0.026))

    year_str = f"—  {scene_cfg.get('year', '')}  —"
    title_bn = scene_cfg.get("title", "")
    title_en = scene_cfg.get("title_en", "")
    is_finale = scene_cfg.get("scene_id") == episode["scenes"][-1]["scene_id"]
    footer_str = (
        f"EPISODE 01  ·  {episode.get('title_en', '').upper()}  ·  {episode.get('year_range', '')}"
        if not is_finale
        else "NEXT CHAPTER: PROTEST, CONSPIRACY, AND PLASSEY (1757)"
    )

    def draw_centered(text: str, y_frac: float, font, fill):
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((width - tw) / 2, height * y_frac - th / 2), text, font=font, fill=fill)

    draw_centered(year_str, 0.34, f_year, gold)
    draw.line([(width * 0.38, height * 0.40), (width * 0.62, height * 0.40)], fill=gold_dim, width=2)
    draw_centered(title_en, 0.59, f_en, sub_col)
    draw.line([(width * 0.42, height * 0.66), (width * 0.58, height * 0.66)], fill=gold_dim, width=1)
    draw_centered(footer_str, 0.78, f_series, gold_dim)

    base_png = out_png.with_suffix(".base.png")
    img.save(base_png)
    try:
        if not _render_bengali_overlay_with_libass(base_png, out_png, title_bn, width=width, height=height, y_frac=0.49):
            draw_centered(title_bn, 0.49, f_bn, cream)
            img.save(out_png)
    finally:
        base_png.unlink(missing_ok=True)
    return out_png


def _render_single_shot(
    ffmpeg: str,
    plate_path: Path,
    out_mp4: Path,
    duration_s: float,
    width: int,
    height: int,
    fps: int,
    fx: float,
    fy: float,
    z_start: float,
    z_end: float,
    pan_dx: float,
    pan_dy: float,
    grade: str,
    fade_in_s: float = 0.35,
    fade_out_s: float = 0.35,
    is_night_candle: bool = False,
    is_rain: bool = False,
) -> None:
    """Render one smooth 1080p @ 24fps shot clip with subpixel Ken Burns motion, color grade, and cinema grain."""
    total_frames = max(1, int(round(duration_s * fps)))
    denom = max(1, total_frames - 1)

    # Upscale source slightly for crisp zoompan without stepping artifacts
    up_w = int(round(width * 1.5))
    up_h = int(round(height * 1.5))

    # Smooth linear interpolation across normalized progress (on/denom)
    z_expr = f"{z_start:.4f}+({z_end - z_start:.4f})*(on/{denom})"
    cx_expr = f"({fx:.4f}+({pan_dx:.4f})*(on/{denom}))"
    cy_expr = f"({fy:.4f}+({pan_dy:.4f})*(on/{denom}))"
    x_expr = f"max(0,min(iw-iw/zoom,iw*{cx_expr}-(iw/zoom)/2))"
    y_expr = f"max(0,min(ih-ih/zoom,ih*{cy_expr}-(ih/zoom)/2))"

    filters = [
        f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase,crop={up_w}:{up_h},setsar=1",
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={total_frames}:s={width}x{height}:fps={fps}",
    ]

    if grade in GRADE_FILTERS:
        filters.append(GRADE_FILTERS[grade])

    # Subtle 35mm cinema film grain + vignette for organic live-action feel
    noise_str = 6 if is_rain else 4
    filters.append(f"noise=alls={noise_str}:allf=t+u")
    filters.append("vignette=angle=PI/5")

    if is_night_candle:
        # Subtle organic candle brightness breathe
        filters.append("eq=brightness='0.014*sin(2*PI*t*1.3)+0.008*sin(2*PI*t*2.9)':eval=frame")

    if fade_in_s > 0.01:
        filters.append(f"fade=t=in:st=0:d={fade_in_s:.2f}")
    if fade_out_s > 0.01:
        fade_start = max(0.0, duration_s - fade_out_s)
        filters.append(f"fade=t=out:st={fade_start:.2f}:d={fade_out_s:.2f}")

    filters.append("format=yuv420p")
    vf = ",".join(filters)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(plate_path),
            "-vf",
            vf,
            "-frames:v",
            str(total_frames),
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ],
        check=True,
    )


def render_scene_cinematic(episode: dict, scene_cfg: dict, shots_root: Path, out_mp4: Path, width: int = 1920, height: int = 1080, fps: int = 24) -> Path:
    ffmpeg = find_ffmpeg()
    scene_id = scene_cfg["scene_id"]
    work_dir = out_mp4.parent / "shots"
    work_dir.mkdir(parents=True, exist_ok=True)

    scene_plan = SHOT_PLAN.get(scene_id, {})
    lighting_preset = scene_cfg.get("lighting", {}).get("preset", "day_clear")
    is_night = lighting_preset == "night_candle"
    is_rain = scene_cfg.get("weather") == "rainy"

    shot_clips: list[Path] = []
    shots = scene_cfg.get("camera_shots", [])

    for idx, shot in enumerate(shots):
        shot_id = shot["id"]
        dur = float(shot["duration_s"])
        shot_mp4 = work_dir / f"{shot_id}.mp4"
        fade_in = 0.85 if idx == 0 else 0.30
        fade_out = 0.85 if idx == len(shots) - 1 else 0.30

        if shot["type"] == "title_card":
            card_png = work_dir / f"{shot_id}_card.png"
            render_title_card_image(scene_cfg, episode, card_png, width=width, height=height)
            _render_single_shot(
                ffmpeg,
                card_png,
                shot_mp4,
                dur,
                width,
                height,
                fps,
                fx=0.50,
                fy=0.50,
                z_start=1.00,
                z_end=1.05,
                pan_dx=0.0,
                pan_dy=0.0,
                grade="",
                fade_in_s=0.90,
                fade_out_s=0.90,
            )
        else:
            # Prefer exact dedicated file if user adds one later, otherwise follow directorial SHOT_PLAN
            direct_candidates = [
                shots_root / scene_id / f"{shot_id}.png",
                shots_root / scene_id / f"{shot_id}.jpg",
            ]
            direct_file = next((p for p in direct_candidates if p.exists()), None)

            if shot_id in scene_plan:
                rel_plate, fx, fy, z0, z1, dx, dy, grade = scene_plan[shot_id]
                plate_path = direct_file if direct_file is not None else (shots_root / rel_plate)
            else:
                plate_path = direct_file or (shots_root / scene_id / "shot_01.jpg")
                fx, fy, z0, z1, dx, dy, grade = 0.50, 0.50, 1.00, 1.12, 0.02, 0.0, lighting_preset

            if not plate_path.exists():
                raise FileNotFoundError(f"Missing photorealistic shot plate: {plate_path}")

            _render_single_shot(
                ffmpeg,
                plate_path,
                shot_mp4,
                dur,
                width,
                height,
                fps,
                fx=fx,
                fy=fy,
                z_start=z0,
                z_end=z1,
                pan_dx=dx,
                pan_dy=dy,
                grade=grade,
                fade_in_s=fade_in,
                fade_out_s=fade_out,
                is_night_candle=is_night and grade.startswith("night"),
                is_rain=is_rain,
            )
        shot_clips.append(shot_mp4)

    # Concatenate all shots in the scene cleanly with exact frame counts
    concat_file = work_dir / "concat.txt"
    concat_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in shot_clips), encoding="utf-8")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(out_mp4)],
        check=True,
    )
    return out_mp4


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--scene-id", required=True)
    parser.add_argument("--shots-dir", default="data/assets/cinematic_shots")
    parser.add_argument("--out", required=True)
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()

    episode_path = Path(args.episode)
    if not episode_path.is_absolute():
        episode_path = ROOT / episode_path
    shots_dir = Path(args.shots_dir)
    if not shots_dir.is_absolute():
        shots_dir = ROOT / shots_dir
    out_mp4 = Path(args.out)
    if not out_mp4.is_absolute():
        out_mp4 = ROOT / out_mp4

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    scene_cfg = next((s for s in episode["scenes"] if s["scene_id"] == args.scene_id), None)
    if scene_cfg is None:
        raise ValueError(f"Unknown scene: {args.scene_id}")

    width, height = map(int, args.resolution.split("x"))
    render_scene_cinematic(episode, scene_cfg, shots_dir, out_mp4, width=width, height=height, fps=args.fps)
    print(json.dumps({"scene_id": args.scene_id, "output": str(out_mp4.resolve()), "duration_s": scene_cfg["duration_s"], "resolution": [width, height], "fps": args.fps}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
