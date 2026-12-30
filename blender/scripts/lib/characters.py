import json
from pathlib import Path


def load_characters(bpy, character_ids, characters_dir, anchors):
    loaded=[]
    for index, character_id in enumerate(character_ids):
        path=characters_dir/f"{character_id}.json"
        if not path.exists():
            continue
        data=json.loads(path.read_text(encoding="utf-8"))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45, location=(index*1.2-3,0,1))
        placeholder=bpy.context.object
        placeholder.name=f"CHAR_{character_id}"
        placeholder["display_name_bn"]=data.get("display_name_bn","")
        placeholder["model_asset"]=str(next(iter((data.get("appearance",{}).values())),{}))
        loaded.append(placeholder)
    return loaded
