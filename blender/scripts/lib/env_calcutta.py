"""Rain-soaked 1690 Sutanuti & Kalikata (Birth of Calcutta) monsoon mudflats, curved Bengal huts, bamboo groves, and river boat."""
from __future__ import annotations

from math import cos, pi, radians, sin

import bmesh

from scene_utils import (
    _link_mesh,
    apply_material,
    create_curved_tube,
    material,
    setup_lighting,
    smooth_shade,
)
from env_hooghly import _add_pansi_boat


def _add_mud_terrain(bpy, mud_mat, puddle_mat):
    bm = bmesh.new()
    nx, ny = 40, 32
    grid = []
    for iy in range(ny):
        row = []
        y = -5.5 + iy * 1.4
        for ix in range(nx):
            x = -24.0 + ix * 1.25
            shore = max(0.0, min(1.0, (y + 2.8) / 3.2))
            z = -0.32 + shore * 0.40 + 0.14 * sin(x * 0.42 + y * 0.35) * shore
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    _link_mesh(bpy, "CalcuttaMonsoonMudflats", bm, mud_mat, subsurf=1)

    # Reflective rainwater puddles along the muddy footpath
    for px, py, rx, ry in [(-2.6, 0.4, 1.4, 0.7), (1.8, -0.5, 1.2, 0.65), (-0.4, 1.2, 1.1, 0.55)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=0.02, location=(px, py, 0.09))
        pud = apply_material(bpy.context.object, puddle_mat)
        pud.name = f"MonsoonPuddle_{px:.1f}"
        pud.scale = (rx, ry, 1.0)


def _add_village_hut(bpy, name: str, location, mud_mat, bamboo_mat, thatch_mat):
    hx, hy, hz = location
    # Raised mud plinth & mud-and-bamboo walls
    bpy.ops.mesh.primitive_cube_add(size=1, location=(hx, hy, hz + 0.18))
    p = apply_material(bpy.context.object, mud_mat)
    p.name = f"{name}_Plinth"
    p.scale = (3.8, 2.9, 0.36)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(hx, hy, hz + 1.20))
    w = apply_material(bpy.context.object, mud_mat)
    w.name = f"{name}_Walls"
    w.scale = (3.3, 2.4, 1.8)

    # Bamboo corner posts
    for dx in (-1.65, 1.65):
        for dy in (-1.2, 1.2):
            create_curved_tube(bpy, f"{name}_Post_{dx}_{dy}", [(hx + dx, hy + dy, hz + 0.1), (hx + dx, hy + dy, hz + 2.15)], [0.06, 0.055], bamboo_mat, 8, subsurf=0)

    # Curved Bengal chala thatched roof with overhanging eaves
    bm = bmesh.new()
    rows = []
    for iy in range(9):
        ty = (iy / 8.0) * 2.0 - 1.0
        row = []
        for ix in range(11):
            tx = (ix / 10.0) * 2.0 - 1.0
            rx = hx + tx * 2.25
            ry = hy + ty * 1.85
            rz = hz + 1.95 + (1.0 - abs(ty)) * 1.15 + 0.22 * (1.0 - tx * tx) - 0.15 * ty * ty
            row.append(bm.verts.new((rx, ry, rz)))
        rows.append(row)
    for iy in range(8):
        for ix in range(10):
            bm.faces.new((rows[iy][ix], rows[iy][ix + 1], rows[iy + 1][ix + 1], rows[iy + 1][ix]))
    roof = _link_mesh(bpy, f"{name}_ChalaRoof", bm, thatch_mat, subsurf=1)
    roof.modifiers.new("RoofThickness", "SOLIDIFY").thickness = 0.18


def _add_bamboo_grove(bpy, name: str, base_pos, bamboo_mat, leaf_mat):
    bx, by, bz = base_pos
    for i in range(6):
        ang = i * 1.05
        ox, oy = cos(ang) * 0.45, sin(ang) * 0.45
        h = 4.6 + (i % 3) * 0.9
        lean = 0.8 + (i % 2) * 0.5
        pts = [(bx + ox, by + oy, bz), (bx + ox + cos(ang) * lean * 0.35, by + oy + sin(ang) * lean * 0.35, bz + h * 0.55), (bx + ox + cos(ang) * lean, by + oy + sin(ang) * lean, bz + h)]
        create_curved_tube(bpy, f"{name}_Stalk_{i}", pts, [0.055, 0.042, 0.024], bamboo_mat, 8, subsurf=0)
        # Foliage canopy tuft near upper stalk
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.65, location=pts[-1])
        tuft = apply_material(bpy.context.object, leaf_mat)
        tuft.name = f"{name}_Leaves_{i}"
        tuft.scale = (1.2, 0.9, 0.6)
        smooth_shade(tuft)


def build(bpy, scene_cfg):
    mud_mat = material(bpy, "Calcutta_monsoon_mud", (0.20, 0.16, 0.11), 0.52, kind="stone")
    puddle_mat = material(bpy, "Calcutta_rain_puddle", (0.14, 0.18, 0.19), 0.05, kind="water")
    river_mat = material(bpy, "Calcutta_monsoon_river", (0.11, 0.16, 0.17), 0.08, kind="water")
    bamboo_mat = material(bpy, "Calcutta_wet_bamboo", (0.19, 0.28, 0.12), 0.48, kind="wood")
    leaf_mat = material(bpy, "Calcutta_monsoon_foliage", (0.10, 0.22, 0.08), 0.45, kind="foliage")
    thatch_mat = material(bpy, "Calcutta_wet_thatch", (0.28, 0.21, 0.12), 0.85, kind="thatch")
    boat_mat = material(bpy, "Calcutta_wet_boat_timber", (0.14, 0.08, 0.04), 0.45, kind="wood")
    sail_mat = material(bpy, "Calcutta_damp_canvas", (0.58, 0.53, 0.42), 0.78, kind="cloth")
    jute_mat = material(bpy, "Calcutta_jute_cargo", (0.36, 0.26, 0.14), 0.86, kind="thatch")

    _add_mud_terrain(bpy, mud_mat, puddle_mat)

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=36, y_subdivisions=36, size=85, location=(0, -32, -0.07))
    water = apply_material(bpy.context.object, river_mat)
    water.name = "CalcuttaMonsoonRiver"
    smooth_shade(water)

    for idx, (hx, hy) in enumerate([(-5.2, 3.6), (0.8, 4.4), (6.4, 3.4)]):
        _add_village_hut(bpy, f"SutanutiHut_{idx}", (hx, hy, 0.05), mud_mat, bamboo_mat, thatch_mat)

    for idx, (gx, gy) in enumerate([(-8.5, 2.4), (-2.4, 6.2), (4.2, 6.6), (9.0, 2.8)]):
        _add_bamboo_grove(bpy, f"BambooGrove_{idx}", (gx, gy, 0.05), bamboo_mat, leaf_mat)

    _add_pansi_boat(bpy, "SutanutiCountryBoat", (-4.2, -4.4, -0.05), 18.0, boat_mat, boat_mat, thatch_mat, sail_mat, jute_mat, scale=0.95)

    setup_lighting(bpy, scene_cfg.get("lighting", {}).get("preset", "overcast_monsoon"), scene_cfg.get("lighting"))

    anchors = {
        "char_job_charnock_pos": (-1.7, -0.4, 0.08),
        "char_job_pos": (-1.7, -0.4, 0.08),
        "char_jomidar_agent_pos": (1.4, -0.2, 0.08),
        "char_jomidar_pos": (1.4, -0.2, 0.08),
        "char_bengali_merchant_pos": (3.2, 0.9, 0.08),
        "char_merchant_pos": (3.2, 0.9, 0.08),
    }
    return {"anchors": anchors, "props": {}, "cameras": {}, "lights": [], "ground_y": 0.0}
