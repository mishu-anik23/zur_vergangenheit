"""Grand 17th-century Mughal Bengal Darbar audience hall with scalloped multifoil arches, fluted pillars, masnad dais, and candelabras."""
from __future__ import annotations

from math import cos, pi, radians, sin

import bmesh

from scene_utils import (
    _link_mesh,
    apply_material,
    create_lofted_mesh,
    material,
    setup_lighting,
    smooth_shade,
)


def _add_mughal_pillar(bpy, name: str, location, stone_mat, gold_mat):
    px, py, pz = location
    rings = [
        (0.00, 0.44, 0.44, 0.0),
        (0.35, 0.42, 0.42, 0.0),
        (0.55, 0.32, 0.32, 0.0),
        (0.80, 0.27, 0.27, 0.0),
        (4.20, 0.24, 0.24, 0.0),
        (4.55, 0.36, 0.36, 0.0),
        (4.95, 0.46, 0.46, 0.0),
        (5.20, 0.48, 0.48, 0.0),
    ]
    create_lofted_mesh(bpy, name, rings, stone_mat, segments=16, location=(px, py, pz), subsurf=0)
    # Gilded lotus collar ring
    create_lofted_mesh(bpy, f"{name}_Gilding", [(4.35, 0.27, 0.27, 0.0), (4.50, 0.32, 0.32, 0.0)], gold_mat, segments=16, location=(px, py, pz), subsurf=0)


def _add_scalloped_arch(bpy, name: str, center_x: float, y: float, z_base: float, span: float, height: float, stone_mat):
    """Build a classic Mughal cusped/multifoil arch beam spanning between two columns."""
    bm = bmesh.new()
    segs = 28
    half_s = span * 0.5
    top_z = z_base + height + 0.65
    front_y = y - 0.28
    back_y = y + 0.28
    front_in, front_out, back_in, back_out = [], [], [], []
    for i in range(segs + 1):
        t = i / segs
        ang = pi * (1.0 - t)
        cusp = 0.09 * abs(sin(t * 7.0 * pi))
        ax = center_x + cos(ang) * half_s
        az = z_base + sin(ang) * height - cusp
        front_in.append(bm.verts.new((ax, front_y, az)))
        front_out.append(bm.verts.new((ax, front_y, top_z)))
        back_in.append(bm.verts.new((ax, back_y, az)))
        back_out.append(bm.verts.new((ax, back_y, top_z)))
    for i in range(segs):
        bm.faces.new((front_in[i], front_in[i + 1], front_out[i + 1], front_out[i]))
        bm.faces.new((back_out[i], back_out[i + 1], back_in[i + 1], back_in[i]))
        bm.faces.new((front_in[i], back_in[i], back_in[i + 1], front_in[i + 1]))
        bm.faces.new((front_out[i], front_out[i + 1], back_out[i + 1], back_out[i]))
    return _link_mesh(bpy, name, bm, stone_mat)


def _add_candelabra(bpy, name: str, location, brass_mat, wax_mat, flame_mat):
    cx, cy, cz = location
    stand_rings = [
        (0.00, 0.24, 0.24, 0.0),
        (0.08, 0.19, 0.19, 0.0),
        (0.22, 0.06, 0.06, 0.0),
        (0.85, 0.04, 0.04, 0.0),
        (1.05, 0.09, 0.09, 0.0),
        (1.38, 0.04, 0.04, 0.0),
        (1.48, 0.20, 0.20, 0.0),
    ]
    create_lofted_mesh(bpy, f"{name}_Stand", stand_rings, brass_mat, segments=16, location=(cx, cy, cz), subsurf=1)
    for dx in (-0.12, 0.0, 0.12):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.022, depth=0.22, location=(cx + dx, cy, cz + 1.58))
        apply_material(bpy.context.object, wax_mat).name = f"{name}_Candle_{dx:.2f}"
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.032, location=(cx + dx, cy, cz + 1.72))
        fl = apply_material(bpy.context.object, flame_mat)
        fl.name = f"{name}_Flame_{dx:.2f}"
        fl.scale = (0.7, 0.7, 1.5)
    bpy.ops.object.light_add(type="POINT", location=(cx, cy, cz + 1.82))
    pt = bpy.context.object
    pt.name = f"{name}_Glow"
    pt.data.energy = 110.0
    pt.data.color = (1.0, 0.62, 0.24)
    pt.data.shadow_soft_size = 0.25


def build(bpy, scene_cfg):
    carpet_mat = material(bpy, "Darbar_crimson_carpet", (0.38, 0.045, 0.035), 0.88, kind="cloth")
    marble_mat = material(bpy, "Darbar_sandstone_plaster", (0.68, 0.56, 0.40), 0.68, kind="stone")
    pillar_mat = material(bpy, "Darbar_red_sandstone_pillar", (0.38, 0.21, 0.13), 0.62, kind="stone")
    teak_mat = material(bpy, "Darbar_carved_teak", (0.20, 0.11, 0.055), 0.54, kind="wood")
    gold_mat = material(bpy, "Darbar_court_gold", (0.72, 0.52, 0.16), 0.28, kind="metal")
    velvet_mat = material(bpy, "Darbar_bolster_velvet", (0.48, 0.05, 0.04), 0.74, kind="cloth")
    wax_mat = material(bpy, "Darbar_candle_wax", (0.86, 0.80, 0.65), 0.55, kind="generic")
    flame_mat = material(bpy, "Darbar_candle_flame", (1.0, 0.65, 0.20), 0.2, kind="flame")

    # Full palace audience hall floor, ceiling, rear & side arcade walls
    bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0, 0.0))
    apply_material(bpy.context.object, carpet_mat).name = "DarbarCarpetFloor"

    bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0, 5.4), rotation=(radians(180), 0, 0))
    apply_material(bpy.context.object, marble_mat).name = "DarbarCeiling"

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 6.2, 2.7))
    rear = apply_material(bpy.context.object, marble_mat)
    rear.name = "DarbarRearWall"
    rear.scale = (18.0, 0.5, 5.6)

    for sx in (-8.5, 8.5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0.0, 2.7))
        sw = apply_material(bpy.context.object, marble_mat)
        sw.name = f"DarbarSideWall_{sx}"
        sw.scale = (0.5, 16.0, 5.6)

    # Colonnade of fluted pillars & Mughal multifoil arches
    col_xs = (-6.0, -3.0, 0.0, 3.0, 6.0)
    for row_y in (4.8, 0.8, -3.5):
        for cx in col_xs:
            if row_y == 0.8 and cx == 0.0:
                continue
            if row_y == -3.5 and cx in (-3.0, 0.0, 3.0):
                continue
            _add_mughal_pillar(bpy, f"DarbarPillar_{cx}_{row_y}", (cx, row_y, 0.0), pillar_mat, gold_mat)
    for ax in (-4.5, -1.5, 1.5, 4.5):
        _add_scalloped_arch(bpy, f"DarbarRearArch_{ax}", ax, 4.8, 3.2, 3.0, 1.45, marble_mat)

    # Stepped carved teak Masnad throne dais with crimson carpet steps and bolsters
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 2.2, 0.25))
    step1 = apply_material(bpy.context.object, teak_mat)
    step1.name = "MasnadBaseStep"
    step1.scale = (4.6, 2.8, 0.50)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 2.45, 0.62))
    dais = apply_material(bpy.context.object, teak_mat)
    dais.name = "NawabMasnadDais"
    dais.scale = (3.8, 2.1, 0.28)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.35, 0.26))
    runner = apply_material(bpy.context.object, velvet_mat)
    runner.name = "MasnadCarpetSteps"
    runner.scale = (1.8, 1.2, 0.52)

    # Royal velvet bolsters (takia)
    for bx, by, rot in [(-0.78, 2.55, 12), (0.78, 2.55, -12), (0.0, 3.12, 90)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.19, depth=0.88, location=(bx, by, 0.94), rotation=(radians(90), 0, radians(rot)))
        bol = apply_material(bpy.context.object, velvet_mat)
        bol.name = f"RoyalBolster_{bx:.1f}"
        smooth_shade(bol)

    # Framed gilded Persian calligraphy panels on rear wall
    for px in (-4.5, 4.5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(px, 5.88, 2.65))
        frame = apply_material(bpy.context.object, gold_mat)
        frame.name = f"CalligraphyFrame_{px}"
        frame.scale = (1.5, 0.10, 2.1)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(px, 5.82, 2.65))
        inset = apply_material(bpy.context.object, teak_mat)
        inset.name = f"CalligraphyPanel_{px}"
        inset.scale = (1.26, 0.08, 1.84)

    # Ornate multi-branch brass floor candelabras
    for lx, ly in [(-2.6, 0.6), (2.6, 0.6), (-3.8, -2.2), (3.8, -2.2)]:
        _add_candelabra(bpy, f"DarbarCandelabra_{lx}_{ly}", (lx, ly, 0.0), gold_mat, wax_mat, flame_mat)

    setup_lighting(bpy, scene_cfg.get("lighting", {}).get("preset", "darbar_afternoon"), scene_cfg.get("lighting"))

    anchors = {
        "char_murshid_quli_khan_pos": (0.0, 2.35, 0.76),
        "char_nawab_pos": (0.0, 2.35, 0.76),
        "char_company_agent_pos": (-1.4, -1.6, 0.0),
        "char_agent_pos": (-1.4, -1.6, 0.0),
        "char_mughal_officer_pos": (2.9, 1.5, 0.0),
        "char_officer_pos": (2.9, 1.5, 0.0),
    }
    return {"anchors": anchors, "props": {}, "cameras": {}, "lights": [], "ground_y": 0.0}
