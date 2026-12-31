#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scene-clips",nargs="*",default=[])
    parser.add_argument("--tts-manifest",default="cache/tts/manifest.json")
    parser.add_argument("--episode",default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--sfx-dir",default="data/assets/audio_sfx")
    parser.add_argument("--out",default="cache/video/ep01_rough.mp4")
    args=parser.parser_args() if hasattr(parser,"parser_args") else parser.parse_args()

    episode_path=Path(args.episode)
    if not episode_path.is_absolute(): episode_path=ROOT/episode_path
    out=Path(args.out)
    if not out.is_absolute(): out=ROOT/out
    out.parent.mkdir(parents=True,exist_ok=True)

    ffmpeg=shutil.which("ffmpeg") or r"C:\Users\AM\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
    if not Path(ffmpeg).exists():
        ffmpeg=None
    clips=[Path(p) for p in args.scene_clips if Path(p).exists()]
    if clips and ffmpeg:
        list_file=out.parent/"scene_clips.txt"
        list_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in clips),encoding="utf-8")
        subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(list_file),"-c","copy",str(out)],check=True)
    elif ffmpeg:
        episode=json.loads(episode_path.read_text(encoding="utf-8"))
        duration=sum(float(s["duration_s"])+0.0 for s in episode["scenes"])
        subprocess.run([ffmpeg,"-y","-f","lavfi","-i","color=c=0x1b1b1b:s=1920x1080:r=24:d=%.3f"%duration,"-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t",str(duration),"-c:v","libx264","-c:a","aac","-shortest",str(out)],check=False)

    (out.with_suffix(".json")).write_text(json.dumps({"output":str(out.resolve()),"ffmpeg_available":bool(ffmpeg),"clip_count":len(clips)},indent=2),encoding="utf-8")
    print(json.dumps({"output":str(out),"clip_count":len(clips)},ensure_ascii=False))

if __name__=="__main__":
    main()
