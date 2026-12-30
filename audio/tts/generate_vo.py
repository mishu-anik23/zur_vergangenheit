#!/usr/bin/env python3
import argparse
import json
import math
import wave
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def write_silent_wav(path:Path,duration_s:float,sample_rate:int=48000):
    path.parent.mkdir(parents=True,exist_ok=True)
    frame_count=int(duration_s*sample_rate)
    with wave.open(str(path),'wb') as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(sample_rate)
        wav.writeframes(b'\x00\x00'*frame_count)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--episode",default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--voices",default="config/voices.yaml")
    parser.add_argument("--out",default="cache/tts")
    args=parser.parse_args()

    episode_path=Path(args.episode)
    if not episode_path.is_absolute(): episode_path=ROOT/episode_path
    out=Path(args.out)
    if not out.is_absolute(): out=ROOT/out
    episode=json.loads(episode_path.read_text(encoding="utf-8"))

    manifest={}
    warnings=[]
    scene_offset=0.0
    for scene in episode["scenes"]:
        lines=scene.get("dialogue",[])
        for index,line in enumerate(lines):
            next_start=lines[index+1]["start_s"] if index+1<len(lines) else float(scene["duration_s"])
            target=max(1.0,float(next_start)-float(line["start_s"])-0.3)
            duration=min(target,max(1.5,len(line["text_bn"])*0.09))
            line_id=line["line_id"]
            voice_id=line["voice_id"]
            path=out/f"{line_id}_{voice_id}.wav"
            write_silent_wav(path,duration)
            manifest[line_id]={"path":str(path.resolve()),"duration_s":duration,"speed":1.0,"absolute_start_s":scene_offset+float(line["start_s"]),"voice_id":voice_id}
            if duration>=target:
                warnings.append({"line_id":line_id,"warning":"TIMING_WARN","duration_s":duration,"target_s":target})
        scene_offset+=float(scene["duration_s"])

    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps({"lines":manifest,"warnings":warnings},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"count":len(manifest),"warnings":len(warnings),"manifest":str(out/"manifest.json")},ensure_ascii=False))

if __name__=="__main__":
    main()
