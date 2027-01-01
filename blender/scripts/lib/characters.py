"""Load, anchor, orient, and animate historical characters in Blender scenes."""
from __future__ import annotations

import json
from mathutils import Vector

from scene_utils import add_humanoid

ANCHOR_ALIASES = {
    "job_charnock": ("char_job_charnock_pos", "char_job_pos", "char_agent_pos"),
    "company_agent": ("char_company_agent_pos", "char_agent_pos", "char_job_pos"),
    "bengali_merchant": ("char_bengali_merchant_pos", "char_merchant_pos"),
    "mughal_officer": ("char_mughal_officer_pos", "char_officer_pos", "char_official_pos"),
    "murshid_quli_khan": ("char_murshid_quli_khan_pos", "char_nawab_pos", "char_official_pos"),
    "jomidar_agent": ("char_jomidar_agent_pos", "char_jomidar_pos", "char_official_pos"),
}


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


def _resolve_anchor(character_id: str, anchors: dict, used_keys: set[str], index: int) -> tuple[float, float, float]:
    for key in ANCHOR_ALIASES.get(character_id, (f"char_{character_id}_pos",)):
        if key in anchors and key not in used_keys:
            used_keys.add(key)
            return tuple(anchors[key])
    # Natural staggered blocking fallback (not a flat police lineup)
    angle_offsets = [(-2.0, -0.4, 0.0), (1.8, -0.2, 0.0), (0.3, 0.8, 0.0), (-3.1, 0.6, 0.0), (3.1, 0.5, 0.0)]
    return angle_offsets[index % len(angle_offsets)]


def load_characters(bpy, character_ids, characters_dir, anchors, year, dialogue=None, fps: int = 24):
    dialogue = dialogue or []
    visible_ids = [cid for cid in character_ids if cid != "narrator"]
    used_keys: set[str] = set()
    placements = {}
    for index, cid in enumerate(visible_ids):
        placements[cid] = _resolve_anchor(cid, anchors, used_keys, index)

    # Compute dialogue group center so characters naturally face one another
    if placements:
        center = sum((Vector(p) for p in placements.values()), Vector((0, 0, 0))) / len(placements)
    else:
        center = Vector((0, 0, 0))

    loaded = []
    for index, character_id in enumerate(visible_ids):
        path = characters_dir / f"{character_id}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        fallback = (0.35 + (index % 3) * 0.08, 0.28 + (index % 2) * 0.08, 0.20)
        location = placements[character_id]

        # Face toward the conversational focal center (except Nawab seated facing forward toward envoy)
        if character_id == "murshid_quli_khan":
            facing_target = Vector((location[0], location[1] - 4.0, location[2]))
        else:
            facing_target = center + Vector((0, -0.8, 0))

        char_times = [float(line["start_s"]) for line in dialogue if line.get("character") == character_id]
        actor = add_humanoid(
            bpy,
            character_id,
            location,
            fallback,
            _appearance_for_year(data, year),
            data.get("procedural_profile", {}),
            facing_target=facing_target,
            dialogue_times=char_times,
            fps=fps,
        )
        actor["display_name_bn"] = data.get("display_name_bn", "")
        actor["model_asset"] = data.get("appearance", {}).get("model", "procedural_historical_figure")
        loaded.append(actor)
    return loaded
