"""17th-18th century Bengal candlelit stone treasury vault with arches, oak table, iron-banded chests, open ledger, coin bag, and flickering candles."""
from __future__ import annotations

from math import cos, pi, radians, sin

from scene_utils import (
    apply_material,
    create_curved_tube,
    create_lofted_mesh,
    material,
    setup_lighting,
    smooth_shade,
)
from env_darbar import _add_scalloped_arch


def _add_treasure_chest(bpy, name: str, location, yaw_deg: float, wood_mat, iron_mat, brass_mat, coin_mat, open_lid: bool = False):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, radians(yaw_deg))

    # Main heavy oak chest box (hollowed look if open)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.36))
    body = apply_material(bpy.context.object, wood_mat)
    body.name = f"{name}_Body"
    body.scale = (1.35, 0.82, 0.72)
    body.parent = root

    # Riveted iron strapping bands
    for bx in (-0.52, 0.0, 0.52):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(bx, 0, 0.36))
        band = apply_material(bpy.context.object, iron_mat)
        band.name = f"{name}_IronBand_{bx:.2f}"
        band.scale = (0.08, 0.85, 0.74)
        band.parent = root

    # Arched / hinged chest lid
    lid_loc = (0, 0.42, 1.06) if open_lid else (0, 0, 0.78)
    lid_rot = (radians(-78), 0, 0) if open_lid else (0, 0, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=lid_loc, rotation=lid_rot)
    lid = apply_material(bpy.context.object, wood_mat)
    lid.name = f"{name}_Lid"
    lid.scale = (1.38, 0.84, 0.14)
    lid.parent = root

    # Heavy aged brass padlock on front face
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.44, 0.56))
    lock = apply_material(bpy.context.object, brass_mat)
    lock.name = f"{name}_BrassLock"
    lock.scale = (0.14, 0.06, 0.18)
    lock.parent = root

    if open_lid:
        # Sparse scattered coins at bottom of nearly-empty treasury chest
        for idx in range(14):
            cx = -0.45 + (idx % 5) * 0.20 + (idx * 0.013)
            cy = -0.22 + (idx // 5) * 0.18
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.032, depth=0.008, location=(cx, cy, 0.725))
            c = apply_material(bpy.context.object, coin_mat)
            c.name = f"{name}_Coin_{idx}"
            c.parent = root
    return root


def _add_candle(bpy, name: str, location, brass_mat, wax_mat, flame_mat, light_energy: float = 160.0):
    cx, cy, cz = location
    holder_rings = [
        (0.00, 0.085, 0.085, 0.0),
        (0.02, 0.075, 0.075, 0.0),
        (0.05, 0.022, 0.022, 0.0),
        (0.14, 0.020, 0.020, 0.0),
        (0.17, 0.055, 0.055, 0.0),
    ]
    create_lofted_mesh(bpy, f"{name}_Holder", holder_rings, brass_mat, segments=16, location=(cx, cy, cz), subsurf=1)
    create_lofted_mesh(bpy, f"{name}_Wax", [(0.16, 0.026, 0.026, 0.0), (0.31, 0.024, 0.024, 0.0)], wax_mat, segments=14, location=(cx, cy, cz), subsurf=1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.018, location=(cx, cy, cz + 0.345))
    fl = apply_material(bpy.context.object, flame_mat)
    fl.name = f"{name}_Flame"
    fl.scale = (0.7, 0.7, 1.9)

    bpy.ops.object.light_add(type="POINT", location=(cx, cy, cz + 0.42))
    pt = bpy.context.object
    pt.name = f"{name}_Light"
    pt.data.energy = light_energy
    pt.data.color = (1.0, 0.54, 0.18)
    pt.data.shadow_soft_size = 0.22
    # Gentle animated candle flicker
    for f in range(1, 300, 8):
        pt.data.energy = light_energy * (0.90 + 0.20 * ((f * 7) % 5) / 4.0)
        pt.data.keyframe_insert(data_path="energy", frame=f)


def build(bpy, scene_cfg):
    stone_mat = material(bpy, "Treasury_ashlar_stone", (0.20, 0.17, 0.13), 0.84, kind="stone")
    floor_mat = material(bpy, "Treasury_stone_flagstone", (0.18, 0.15, 0.11), 0.76, kind="stone")
    oak_mat = material(bpy, "Treasury_aged_oak", (0.16, 0.09, 0.045), 0.62, kind="wood")
    iron_mat = material(bpy, "Treasury_riveted_iron", (0.09, 0.10, 0.11), 0.38, kind="metal")
    brass_mat = material(bpy, "Treasury_aged_brass", (0.62, 0.44, 0.14), 0.30, kind="metal")
    gold_coin_mat = material(bpy, "Treasury_gold_mohur", (0.88, 0.66, 0.18), 0.20, kind="metal")
    leather_mat = material(bpy, "Treasury_ledger_leather", (0.24, 0.07, 0.03), 0.58, kind="wood")
    paper_mat = material(bpy, "Treasury_parchment_pages", (0.82, 0.74, 0.56), 0.80, kind="stone")
    burlap_mat = material(bpy, "Treasury_coin_burlap", (0.42, 0.31, 0.18), 0.90, kind="thatch")
    wax_mat = material(bpy, "Treasury_tallow_wax", (0.88, 0.80, 0.62), 0.52, kind="generic")
    flame_mat = material(bpy, "Treasury_candle_flame", (1.0, 0.62, 0.18), 0.20, kind="flame")

    # Fully enclosed vaulted stone treasury chamber
    bpy.ops.mesh.primitive_plane_add(size=18, location=(0, 0, 0.0))
    apply_material(bpy.context.object, floor_mat).name = "TreasuryFlagstoneFloor"

    bpy.ops.mesh.primitive_plane_add(size=18, location=(0, 0, 4.6), rotation=(radians(180), 0, 0))
    apply_material(bpy.context.object, stone_mat).name = "TreasuryVaultCeiling"

    for sx in (-5.2, 5.2):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0.5, 2.3))
        sw = apply_material(bpy.context.object, stone_mat)
        sw.name = f"TreasurySideWall_{sx}"
        sw.scale = (0.45, 13.0, 4.8)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 5.2, 2.3))
    rw = apply_material(bpy.context.object, stone_mat)
    rw.name = "TreasuryRearWall"
    rw.scale = (11.0, 0.45, 4.8)

    # Vaulted Mughal stone arches framing the chamber
    for ax in (-2.6, 2.6):
        _add_scalloped_arch(bpy, f"TreasuryVaultArch_{ax}", ax, 4.6, 2.2, 4.8, 1.7, stone_mat)

    # Heavy carved oak central accounting table (top surface at z=0.80)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.6, 0.76))
    top = apply_material(bpy.context.object, oak_mat)
    top.name = "TreasuryOakTableTop"
    top.scale = (2.6, 1.35, 0.10)
    for lx in (-1.12, 1.12):
        for ly in (-1.12, -0.08):
            create_curved_tube(bpy, f"TableLeg_{lx}_{ly}", [(lx, ly, 0.0), (lx, ly, 0.74)], [0.065, 0.075], oak_mat, 10, subsurf=0)

    # Open leather-bound revenue ledger book with pages & quill on table
    ledger_loc = (-0.25, -0.65, 0.84)
    bpy.ops.mesh.primitive_cube_add(size=1, location=ledger_loc)
    cover = apply_material(bpy.context.object, leather_mat)
    cover.name = "LedgerBookCover"
    cover.scale = (0.64, 0.44, 0.04)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(ledger_loc[0] + side * 0.145, ledger_loc[1], ledger_loc[2] + 0.025), rotation=(0, side * radians(-6), 0))
        pg = apply_material(bpy.context.object, paper_mat)
        pg.name = f"LedgerPages_{side}"
        pg.scale = (0.28, 0.40, 0.03)

    # Bulging woven burlap coin bag spilling hammered gold mohur coins
    coin_bag_loc = (0.45, -0.72, 0.88)
    create_lofted_mesh(
        bpy,
        "CoinBagPouch",
        [(-0.07, 0.16, 0.14, 0.0), (0.01, 0.18, 0.15, 0.0), (0.11, 0.07, 0.07, 0.0), (0.16, 0.10, 0.09, 0.0)],
        burlap_mat,
        segments=18,
        location=coin_bag_loc,
        subsurf=1,
    )
    for idx in range(18):
        ang = idx * 0.9
        r = 0.10 + (idx % 4) * 0.045
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.022, depth=0.006, location=(coin_bag_loc[0] - 0.12 + cos(ang) * r, coin_bag_loc[1] - 0.08 + sin(ang) * r, 0.815))
        apply_material(bpy.context.object, gold_coin_mat).name = f"SpilledMohurCoin_{idx}"

    # Main table candle & wall sconces
    candle_loc = (0.85, -0.45, 0.81)
    _add_candle(bpy, "TableCandle", candle_loc, brass_mat, wax_mat, flame_mat, light_energy=240.0)
    _add_candle(bpy, "LeftSconceCandle", (-4.4, 1.4, 1.6), brass_mat, wax_mat, flame_mat, light_energy=130.0)
    _add_candle(bpy, "RightSconceCandle", (4.4, 1.4, 1.6), brass_mat, wax_mat, flame_mat, light_energy=130.0)

    # Riveted iron-banded royal treasure chests (open in s07_empty_revenue)
    is_empty_scene = scene_cfg.get("scene_id") == "s07_empty_revenue"
    _add_treasure_chest(bpy, "IronChest_Left", (-3.1, 1.8, 0.0), 18.0, oak_mat, iron_mat, brass_mat, gold_coin_mat, open_lid=False)
    chest_loc = (2.8, 1.5, 0.45)
    _add_treasure_chest(bpy, "IronChest_Right", (2.8, 1.5, 0.0), -24.0, oak_mat, iron_mat, brass_mat, gold_coin_mat, open_lid=is_empty_scene)

    setup_lighting(bpy, scene_cfg.get("lighting", {}).get("preset", "night_candle"), scene_cfg.get("lighting"))

    anchors = {
        "char_company_agent_pos": (-1.55, -0.55, 0.0),
        "char_agent_pos": (-1.55, -0.55, 0.0),
        "char_jomidar_agent_pos": (1.55, -0.55, 0.0),
        "char_jomidar_pos": (1.55, -0.55, 0.0),
        "char_murshid_quli_khan_pos": (-0.6, 1.05, 0.0),
        "char_nawab_pos": (-0.6, 1.05, 0.0),
        "char_mughal_officer_pos": (3.2, 2.8, 0.0),
        "char_official_pos": (1.55, -0.55, 0.0),
    }
    props = {
        "coin_bag": coin_bag_loc,
        "ledger_book": ledger_loc,
        "iron_chest": chest_loc,
        "candle": (candle_loc[0], candle_loc[1], candle_loc[2] + 0.28),
    }
    return {"anchors": anchors, "props": props, "cameras": {}, "lights": [], "ground_y": 0.0}
