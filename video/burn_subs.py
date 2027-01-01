#!/usr/bin/env python3
"""Burn styled subtitles onto the episode MP4 and embed an optional soft subtitle stream."""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FFMPEG_CANDIDATES = [
    Path(
        "C:/Users/AM/AppData/Local/Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
        "ffmpeg-9.1-full_build/bin/ffmpeg.exe"
    ),
]


def find_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in FFMPEG_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def _escape_ffmpeg_filter_path(path: Path) -> str:
    # Escape backslashes and Windows drive colons (e.g. C:\foo -> C\:/foo)
    posix = path.resolve().as_posix()
    return posix.replace(":", "\\:").replace("'", "\\'")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="input", required=True)
    parser.add_argument("--srt", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    input_path = Path(args.input)
    srt = Path(args.srt)
    out = Path(args.out)
    if not input_path.is_absolute():
        input_path = ROOT / input_path
    if not srt.is_absolute():
        srt = ROOT / srt
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print("ffmpeg not found; subtitle burn skipped")
        return 0
    if not input_path.exists():
        raise FileNotFoundError(input_path)
    if not srt.exists():
        raise FileNotFoundError(srt)

    srt_escaped = _escape_ffmpeg_filter_path(srt)
    style = (
        "FontName=Noto Sans,FontSize=15,PrimaryColour=&H00F4EFE4,"
        "OutlineColour=&H00000000,BackColour=&H96000000,BorderStyle=4,"
        "Outline=1,Shadow=0,MarginV=22,MarginL=36,MarginR=36,Alignment=2"
    )
    vf = f"subtitles='{srt_escaped}':force_style='{style}'"

    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(input_path),
            "-i",
            str(srt),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-map",
            "1:0",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=eng",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    print(f"Burned subtitles into {out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
