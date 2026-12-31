import json
from scene_utils import add_humanoid


def load_characters(bpy, character_ids, characters_dir, anchors):
    loaded=[]
    for index, character_id in enumerate(character_ids):
        path=characters_dir/f"{character_id}.json"
        if not path.exists():
            continue
        data=json.loads(path.read_text(encoding="utf-8"))
        palette={
            "job_charnock":(0.11,0.12,0.16),
            "company_agent":(0.16,0.17,0.20),
            "murshid_quli_khan":(0.72,0.58,0.25),
            "mughal_officer":(0.27,0.36,0.44),
            "bengali_merchant":(0.68,0.61,0.43),
            "jomidar_agent":(0.40,0.33,0.24),
            "narrator":(0.55,0.55,0.55),
        }
        key=character_id
        if key.startswith("company_") or key.startswith("mughal_"):
            key=key.split("_")[0]+"_agent" if key.startswith("company_") else "mughal_officer"
        location=anchors.get(f"char_{character_id}_pos",(index*1.3-3.0,0,0))
        actor=add_humanoid(bpy,character_id,location,palette.get(key,(0.45,0.38,0.29)))
        actor["display_name_bn"]=data.get("display_name_bn","")
        actor["model_asset"]="procedural_placeholder"
        loaded.append(actor)
    return loaded
