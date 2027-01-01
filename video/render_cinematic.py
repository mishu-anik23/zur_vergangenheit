#!/usr/bin/env python3
"""Render smooth 1920x1080 @ 30fps cinematic scenes with eased Ken Burns motion and optical xfade transitions."""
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
    "fact_plate": "eq=contrast=1.03:brightness=0.00:saturation=1.02",
}

ALLOWED_XFADES = {"dissolve", "fade", "fadeblack", "smoothleft", "smoothright", "wipeleft"}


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

    m1, m2 = int(width * 0.055), int(width * 0.064)
    draw.rectangle([m1, m1, width - m1, height - m1], outline=gold_dim, width=2)
    draw.rectangle([m2, m2, width - m2, height - m2], outline=gold, width=1)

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
    total_frames: int,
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
    fade_in_s: float = 0.0,
    fade_out_s: float = 0.0,
    is_night_candle: bool = False,
    is_rain: bool = False,
    is_fact_or_card: bool = False,
) -> None:
    """Render one smooth 1080p shot clip with sinusoidal ease-in/out Ken Burns motion."""
    total_frames = max(2, int(total_frames))
    denom = max(1, total_frames - 1)
    duration_s = total_frames / float(fps)

    # Upscale source for smooth subpixel motion without stepping artifacts
    scale_mult = 1.25 if is_fact_or_card else 1.5
    up_w = int(round(width * scale_mult))
    up_h = int(round(height * scale_mult))

    # Smooth cosine S-curve easing (0 -> 1) for stabilized dolly/slider feel
    ease = f"(0.5-0.5*cos(PI*on/{denom}))"
    z_expr = f"{z_start:.4f}+({z_end - z_start:.4f})*{ease}"
    cx_expr = f"({fx:.4f}+({pan_dx:.4f})*{ease})"
    cy_expr = f"({fy:.4f}+({pan_dy:.4f})*{ease})"
    x_expr = f"max(0,min(iw-iw/zoom,iw*{cx_expr}-(iw/zoom)/2))"
    y_expr = f"max(0,min(ih-ih/zoom,ih*{cy_expr}-(ih/zoom)/2))"

    filters = [
        f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase,crop={up_w}:{up_h},setsar=1",
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={total_frames}:s={width}x{height}:fps={fps}",
    ]

    if grade in GRADE_FILTERS:
        filters.append(GRADE_FILTERS[grade])

    if not is_fact_or_card:
        noise_str = 5 if is_rain else 3
        filters.append(f"noise=alls={noise_str}:allf=t+u")
        filters.append("vignette=angle=PI/5")
    else:
        filters.append("vignette=angle=PI/6.5")

    if is_night_candle and not is_fact_or_card:
        filters.append("eq=brightness='0.014*sin(2*PI*t*1.5)+0.008*sin(2*PI*t*3.1)':eval=frame")

    if fade_in_s > 0.01:
        filters.append(f"fade=t=in:st=0:d={fade_in_s:.3f}")
    if fade_out_s > 0.01:
        fade_start = max(0.0, duration_s - fade_out_s)
        filters.append(f"fade=t=out:st={fade_start:.3f}:d={fade_out_s:.3f}")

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
            "16",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ],
        check=True,
    )


def _stitch_shots_with_xfade(
    ffmpeg: str,
    shot_clips: list[Path],
    shot_frames: list[int],
    transitions: list[tuple[str, int]],
    out_mp4: Path,
    fps: int,
) -> None:
    """Stitch all shot clips in a scene with exact frame-aligned optical xfade transitions."""
    if len(shot_clips) == 1:
        shutil.copy2(shot_clips[0], out_mp4)
        return

    cmd = [ffmpeg, "-y", "-loglevel", "error"]
    for clip in shot_clips:
        cmd.extend(["-i", str(clip)])

    filter_parts: list[str] = []
    for i in range(len(shot_clips)):
        filter_parts.append(f"[{i}:v]settb=AVTB,fps={fps},format=yuv420p[v{i}]")

    cur_label = "v0"
    timeline_frames = shot_frames[0]
    for i in range(1, len(shot_clips)):
        trans_name, trans_frames = transitions[i - 1]
        if trans_name not in ALLOWED_XFADES:
            trans_name = "dissolve"
        half_f = trans_frames // 2
        offset_s = (timeline_frames - half_f) / float(fps)
        dur_s = trans_frames / float(fps)
        next_label = f"xf{i}" if i < len(shot_clips) - 1 else "vout"
        filter_parts.append(
            f"[{cur_label}][v{i}]xfade=transition={trans_name}:duration={dur_s:.6f}:offset={offset_s:.6f}[{next_label}]"
        )
        cur_label = next_label
        timeline_frames += shot_frames[i]

    total_scene_frames = sum(shot_frames)
    filter_complex = ";".join(filter_parts)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd.extend(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            f"[{cur_label}]",
            "-frames:v",
            str(total_scene_frames),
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
        ]
    )
    subprocess.run(cmd, check=True)


def render_scene_cinematic(
    episode: dict,
    scene_cfg: dict,
    shots_root: Path,
    out_mp4: Path,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
) -> Path:
    ffmpeg = find_ffmpeg()
    scene_id = scene_cfg["scene_id"]
    work_dir = out_mp4.parent / "shots"
    work_dir.mkdir(parents=True, exist_ok=True)

    lighting_preset = scene_cfg.get("lighting", {}).get("preset", "day_clear")
    is_night = lighting_preset == "night_candle"
    is_rain = scene_cfg.get("weather") == "rainy"
    shots = scene_cfg.get("camera_shots", [])

    # Snap every shot duration to exact even frame count & compute optical xfade half-overlaps
    shot_frames: list[int] = []
    for shot in shots:
        f = max(4, int(round(float(shot["duration_s"]) * fps)))
        if f % 2 != 0:
            f += 1
        shot_frames.append(f)

    transitions: list[tuple[str, int]] = []
    for i in range(1, len(shots)):
        shot = shots[i]
        t_name = str(shot.get("transition", "dissolve"))
        t_s = float(shot.get("transition_s", 0.3333))
        t_frames = max(4, int(round(t_s * fps)))
        if t_frames % 2 != 0:
            t_frames += 1
        # Keep xfade safely shorter than half of either adjacent shot
        max_allowed = min(shot_frames[i - 1], shot_frames[i]) - 4
        t_frames = max(4, min(t_frames, max_allowed))
        if t_frames % 2 != 0:
            t_frames -= 1
        transitions.append((t_name, t_frames))

    shot_clips: list[Path] = []
    for idx, shot in enumerate(shots):
        shot_id = shot["id"]
        lead_f = transitions[idx - 1][1] // 2 if idx > 0 else 0
        tail_f = transitions[idx][1] // 2 if idx < len(shots) - 1 else 0
        clip_frames = shot_frames[idx] + lead_f + tail_f

        # Only fade in/out at scene boundaries; interior transitions use seamless xfade dissolves!
        fade_in = 0.65 if idx == 0 else 0.0
        fade_out = 0.65 if idx == len(shots) - 1 else 0.0
        shot_mp4 = work_dir / f"{shot_id}.mp4"

        if shot.get("type") == "title_card" or shot.get("plate") == "title_card":
            card_png = work_dir / f"{shot_id}_card.png"
            render_title_card_image(scene_cfg, episode, card_png, width=width, height=height)
            _render_single_shot(
                ffmpeg,
                card_png,
                shot_mp4,
                clip_frames,
                width,
                height,
                fps,
                fx=0.50,
                fy=0.50,
                z_start=1.00,
                z_end=1.04,
                pan_dx=0.0,
                pan_dy=0.0,
                grade="",
                fade_in_s=fade_in,
                fade_out_s=fade_out,
                is_fact_or_card=True,
            )
        else:
            plate_rel = shot.get("plate")
            if plate_rel:
                plate_path = shots_root / plate_rel
            else:
                plate_path = shots_root / scene_id / f"{shot_id}.jpg"
                if not plate_path.exists():
                    plate_path = shots_root / scene_id / "shot_01.jpg"
            if not plate_path.exists():
                raise FileNotFoundError(f"Missing shot plate: {plate_path}")

            framing = shot.get("framing", [0.50, 0.50, 1.00, 1.12, 0.02, 0.00])
            fx, fy, z0, z1, dx, dy = [float(v) for v in framing]
            grade = str(shot.get("grade", lighting_preset))
            is_fact = grade == "fact_plate" or "fact_" in plate_path.name

            _render_single_shot(
                ffmpeg,
                plate_path,
                shot_mp4,
                clip_frames,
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
                is_fact_or_card=is_fact,
            )
        shot_clips.append(shot_mp4)

    _stitch_shots_with_xfade(ffmpeg, shot_clips, shot_frames, transitions, out_mp4, fps=fps)
    return out_mp4


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--scene-id", required=True)
    parser.add_argument("--shots-dir", default="data/assets/cinematic_shots")
    parser.add_argument("--out", required=True)
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--fps", type=int, default=30)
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
    print(
        json.dumps(
            {
                "scene_id": args.scene_id,
                "output": str(out_mp4.resolve()),
                "duration_s": scene_cfg["duration_s"],
                "resolution": [width, height],
                "fps": args.fps,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
