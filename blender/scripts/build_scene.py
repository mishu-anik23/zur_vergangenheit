#!/usr/bin/env python3
import argparse
import importlib
import json
import sys
from pathlib import Path

try:
    import bpy
except ImportError:
    bpy = None

ROOT = Path(__file__).resolve().parents[2]
LIB = Path(__file__).resolve().parent / "lib"
sys.path.insert(0, str(LIB))


def build_scene(episode_path, scene_id, output):
    if bpy is None:
        raise RuntimeError("This script must run inside Blender's Python (blender --background ...)")
    episode=json.loads(episode_path.read_text(encoding="utf-8"))
    scene_cfg=next((s for s in episode["scenes"] if s["scene_id"]==scene_id),None)
    if scene_cfg is None:
        raise ValueError(f"Unknown scene: {scene_id}")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    env_module=importlib.import_module(f"env_{scene_cfg['environment']}")
    env_result=env_module.build(bpy,scene_cfg)

    from characters import load_characters
    characters_dir=ROOT/"data"/"characters"
    actors=load_characters(
        bpy,
        scene_cfg.get("characters_present",[]),
        characters_dir,
        env_result["anchors"],
        int(scene_cfg["year"]),
    )

    from camera_rigs import create_cameras
    actor_targets={actor.name.removeprefix("CHAR_"):actor.location.copy() for actor in actors}
    cameras=create_cameras(
        bpy,
        scene_cfg.get("camera_shots",[]),
        bpy.context.scene,
        float(scene_cfg["duration_s"]),
        actor_targets,
    )

    bpy.context.scene.render.engine="BLENDER_EEVEE"
    bpy.context.scene.render.resolution_x=480
    bpy.context.scene.render.resolution_y=270
    bpy.context.scene.render.resolution_percentage=100
    bpy.context.scene.render.fps=min(int(episode.get("fps",6)),6)

    for line in scene_cfg.get("dialogue",[]):
        bpy.context.scene.timeline_markers.new(line["line_id"],frame=int(float(line["start_s"])*bpy.context.scene.render.fps)+1)

    output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print(json.dumps({
        "scene_id":scene_id,
        "output":str(output),
        "cameras":len(cameras),
        "characters":len(actors),
        "mesh_objects":sum(obj.type=="MESH" for obj in bpy.context.scene.objects),
    },ensure_ascii=False))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--episode",default="data/episodes/ep01_merchant_privilege.json")
    parser.add_argument("--scene-id",required=True)
    parser.add_argument("--output",required=True)
    if "--" in sys.argv:
        script_args=sys.argv[sys.argv.index("--")+1:]
    else:
        script_args=sys.argv[1:]
    args=parser.parse_args(script_args)
    episode_path=Path(args.episode)
    if not episode_path.is_absolute(): episode_path=ROOT/episode_path
    output=Path(args.output)
    if not output.is_absolute(): output=ROOT/output
    build_scene(episode_path,args.scene_id,output)

if __name__=="__main__":
    main()
