#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def run_command(command):
    print("$"," ".join(map(str,command)),flush=True)
    return subprocess.run([str(x) for x in command],cwd=ROOT).returncode


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--episode",default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--stage",default="all",choices=["all","scenes","render","tts","subs","assemble"])
    parser.add_argument("--scene")
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()

    validate=[sys.executable,str(ROOT/"orchestrator"/"validate.py"),"--episode",args.episode,"--out","cache/logs/validation.json"]
    if run_command(validate)!=0:
        print("Validation failed",file=sys.stderr)
        return 1
    if args.dry_run:
        print(json.dumps({"ok":True,"dry_run":True},ensure_ascii=False))
        return 0

    episode_path=ROOT/args.episode
    episode=json.loads(episode_path.read_text(encoding="utf-8"))
    summaries={"validation":"ok","timings":{},"stages":[]}

    stages=["build_scenes","render_scenes","tts","subtitles","assemble","burn_subs"] if args.stage=="all" else [args.stage]
    for stage in stages:
        start=time.time(); status="ok"; failures=[]
        if stage=="build_scenes" or stage=="scenes":
            blender=shutil.which("blender")
            for scene in episode["scenes"]:
                if args.scene and scene["scene_id"]!=args.scene: continue
                output=ROOT/"cache"/"renders"/scene["scene_id"]/(scene["scene_id"]+".blend")
                if output.exists():
                    continue
                if not blender:
                    failures.append(f"{scene['scene_id']}: Blender executable not found")
                    continue
                code=run_command([blender,"--background","--python",str(ROOT/"blender"/"scripts"/"build_scene.py"),"--","--episode",args.episode,"--scene-id",scene["scene_id"],"--output",str(output)])
                if code!=0: failures.append(scene["scene_id"])
        elif stage=="render_scenes" or stage=="render":
            blender=shutil.which("blender")
            if not blender:
                failures.append("Blender executable not found")
            else:
                for scene in episode["scenes"]:
                    if args.scene and scene["scene_id"]!=args.scene: continue
                    blend=ROOT/"cache"/"renders"/scene["scene_id"]/(scene["scene_id"]+".blend")
                    if blend.exists():
                        code=run_command([blender,"--background",str(blend),"--python",str(ROOT/"blender"/"scripts"/"render_scene.py"),"--","--resolution","1920x1080","--fps","24","--start","1","--end",str(int(scene["duration_s"]*24)),"--output",str(ROOT/"cache"/"renders"/scene["scene_id"]/"frames"/"####.png")])
                        if code!=0: failures.append(scene["scene_id"])
        elif stage=="tts":
            code=run_command([sys.executable,str(ROOT/"audio"/"tts"/"generate_vo.py"),"--episode",args.episode,"--voices","config/voices.yaml","--out","cache/tts"])
            if code!=0: failures.append("tts")
        elif stage=="subtitles" or stage=="subs":
            code=run_command([sys.executable,str(ROOT/"audio"/"subtitles"/"align.py"),"--tts-manifest","cache/tts/manifest.json","--episode",args.episode,"--out","cache/subtitles/ep01.srt"])
            if code!=0: failures.append("subtitles")
        elif stage=="assemble":
            clips=[]
            for scene in episode["scenes"]:
                mp4=ROOT/"cache"/"renders"/scene["scene_id"]/(scene["scene_id"]+".mp4")
                if mp4.exists(): clips.append(str(mp4))
            code=run_command([sys.executable,str(ROOT/"video"/"assemble.py"),"--scene-clips",*clips,"--tts-manifest","cache/tts/manifest.json","--episode",args.episode,"--sfx-dir","data/assets/audio_sfx","--out","cache/video/ep01_rough.mp4"])
            if code!=0: failures.append("assemble")
        elif stage=="burn_subs":
            code=run_command([sys.executable,str(ROOT/"video"/"burn_subs.py"),"--in","cache/video/ep01_rough.mp4","--srt","cache/subtitles/ep01.srt","--out","output/ep01_merchant_privilege.mp4"])
            if code!=0: failures.append("burn_subs")

        if failures:
            status="warn" if not args.strict else "error"
            if args.strict:
                summaries["stages"].append({"stage":stage,"status":status,"failures":failures})
                break
        summaries["stages"].append({"stage":stage,"status":status,"failures":failures})
        summaries["timings"][stage]=round(time.time()-start,3)

    out=ROOT/"cache"/"logs"/"run_summary.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summaries,ensure_ascii=False,indent=2))
    return 1 if summaries["stages"] and any(s["status"]=="error" for s in summaries["stages"]) else 0

if __name__=="__main__":
    raise SystemExit(main())
