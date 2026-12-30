#!/usr/bin/env python3
import argparse
import json
import wave
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def format_timestamp(seconds):
    seconds=max(0,float(seconds))
    millis=int(round(seconds*1000))
    h,millis=divmod(millis,3600000)
    m,millis=divmod(millis,60000)
    s,millis=divmod(millis,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{millis:03d}"


def split_text(text,max_chars=42,max_lines=2):
    words=text.split()
    lines=[]; current=""
    for word in words:
        candidate=f"{current} {word}".strip()
        if len(candidate)>max_chars and current:
            lines.append(current); current=word
        else:
            current=candidate
    if current: lines.append(current)
    if len(lines)>max_lines:
        lines=[" ".join(lines[:max_lines]), " ".join(lines[max_lines:])]
    return "\n".join(lines[:max_lines])


def concatenate_wavs(paths,output):
    params=None; frames=[]
    for path in paths:
        with wave.open(str(path),'rb') as wav:
            if params is None: params=wav.getparams()
            frames.append(wav.readframes(wav.getnframes()))
    output.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(output),'wb') as wav:
        wav.setnchannels(params.nchannels); wav.setsampwidth(params.sampwidth); wav.setframerate(params.framerate)
        for frame in frames: wav.writeframes(frame)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--tts-manifest",default="cache/tts/manifest.json")
    parser.add_argument("--episode",default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--out",default="cache/subtitles/ep01.srt")
    args=parser.parse_args()

    episode_path=Path(args.episode)
    if not episode_path.is_absolute(): episode_path=ROOT/episode_path
    manifest_path=Path(args.tts_manifest)
    if not manifest_path.is_absolute(): manifest_path=ROOT/manifest_path
    out=Path(args.out)
    if not out.is_absolute(): out=ROOT/out

    episode=json.loads(episode_path.read_text(encoding="utf-8"))
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))["lines"]
    all_lines=[]; scene_offset=0.0
    for scene in episode["scenes"]:
        for line in scene["dialogue"]:
            all_lines.append((scene_offset+float(line["start_s"]),scene,float(line["start_s"]),line))
        scene_offset+=float(scene["duration_s"])

    wav_paths=[]
    cues=[]
    for absolute_start,scene,relative_start,line in sorted(all_lines,key=lambda item:item[0]):
        entry=manifest[line["line_id"]]
        start=entry["absolute_start_s"]
        end=start+float(entry["duration_s"])+0.5
        wav_paths.append(Path(entry["path"]))
        cues.append((start,end,split_text(line["text_en"])))

    if wav_paths:
        concatenate_wavs(wav_paths,ROOT/"cache"/"tts"/"ep01_vo_full.wav")

    out.parent.mkdir(parents=True,exist_ok=True)
    srt_parts=[]
    for index,(start,end,text) in enumerate(cues,1):
        srt_parts.append(f"{index}\n{format_timestamp(start)} --> {format_timestamp(end)}\n{text}\n")
    out.write_text("\n".join(srt_parts),encoding="utf-8")
    print(json.dumps({"cues":len(cues),"out":str(out.resolve())},ensure_ascii=False))

if __name__=="__main__":
    main()
