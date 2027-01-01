import json
from scene_utils import add_humanoid


def _appearance_for_year(character, year):
    appearance = character.get("appearance", {})
    outfits = [
        (int(key.removeprefix("outfit_")), value)
        for key, value in appearance.items()
        if key.startswith("outfit_") and key.removeprefix("outfit_").isdigit()
    ]
    if outfits:
        eligible = [outfit for outfit in outfits if outfit[0] <= year]
        return max(eligible or outfits, key=lambda outfit: outfit[0])[1]
    return appearance.get("outfit", {})


def load_characters(bpy, character_ids, characters_dir, anchors, year):
    loaded=[]
    for index, character_id in enumerate(character_ids):
        if character_id == "narrator":
            continue
        path=characters_dir/f"{character_id}.json"
        if not path.exists():
            continue
        data=json.loads(path.read_text(encoding="utf-8"))
        fallback=(0.35 + (index % 3) * 0.08, 0.28 + (index % 2) * 0.08, 0.20)
        location=anchors.get(f"char_{character_id}_pos",(index*1.3-3.0,0,0))
        actor=add_humanoid(
            bpy,
            character_id,
            location,
            fallback,
            _appearance_for_year(data, year),
            data.get("procedural_profile", {}),
        )
        actor["display_name_bn"]=data.get("display_name_bn","")
        actor["model_asset"]=data.get("appearance",{}).get("model","procedural_historical_figure")
        loaded.append(actor)
    return loaded
