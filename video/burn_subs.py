#!/usr/bin/env python3
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--in",dest="input",required=True)
    parser.add_argument("--srt",required=True)
    parser.add_argument("--out",required=True)
    args=parser.parse_args()
    input_path=Path(args.input); srt=Path(args.srt); out=Path(args.out)
    if not input_path.is_absolute(): input_path=ROOT/input_path
    if not srt.is_absolute(): srt=ROOT/srt
    if not out.is_absolute(): out=ROOT/out
    out.parent.mkdir(parents=True,exist_ok=True)
    ffmpeg=shutil.which("ffmpeg") or r"C:\Users\AM\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
    if not Path(ffmpeg).exists():
        ffmpeg=None
    if not ffmpeg:
        print("ffmpeg not found; subtitle burn skipped")
        return
    if not input_path.exists():
        raise FileNotFoundError(input_path)
    vf=f"subtitles={srt.as_posix()}:force_style='FontName=Noto Sans Bengali,FontSize=22,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=3,Outline=1,Shadow=1,MarginV=40'"
    subprocess.run([ffmpeg,"-y","-i",str(input_path),"-vf",vf,"-c:v","libx264","-crf","18","-preset","slow","-c:a","aac","-b:a","192k",str(out)],check=True)

if __name__=="__main__":
    main()
