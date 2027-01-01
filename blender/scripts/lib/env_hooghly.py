"""Detailed 17th-century Hooghly Riverbank environment: Bengali factory, wooden ghat, pansi boats, palm groves, dastak prop."""
from __future__ import annotations

from math import cos, pi, radians, sin

import bmesh
from mathutils import Vector

from scene_utils import (
    _link_mesh,
    apply_material,
    create_curved_tube,
    create_lofted_mesh,
    material,
    setup_lighting,
    smooth_shade,
)


def _add_terrain(bpy, name: str, mat):
    bm = bmesh.new()
    nx, ny = 42, 34
    verts = []
    for iy in range(ny):
        row = []
        y = -6.0 + iy * 1.45
        for ix in range(nx):
            x = -26.0 + ix * 1.3
            # Gentle slope down toward river at y <= -2.0 + organic mud bank undulation
            shore = max(0.0, min(1.0, (y + 3.2) / 3.5))
            undul = 0.14 * sin(x * 0.35 + y * 0.25) + 0.08 * cos(x * 0.8 - y * 0.5)
            z = -0.35 + shore * 0.42 + undul * shore
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    return _link_mesh(bpy, name, bm, mat, subsurf=1)


def _add_palm_tree(bpy, name: str, base_pos, height: float, lean_x: float, lean_y: float, trunk_mat, frond_mat):
    bx, by, bz = base_pos
    pts = []
    radii = []
    steps = 8
    for i in range(steps):
        t = i / (steps - 1)
        curve = t * t
        pts.append((bx + lean_x * curve, by + lean_y * curve, bz + height * t))
        radii.append(0.24 * (1.0 - 0.52 * t) + 0.02 * sin(i * 2.4))
    create_curved_tube(bpy, f"{name}_Trunk", pts, radii, trunk_mat, segments=12, subsurf=0)

    top = Vector(pts[-1])
    for f_idx in range(11):
        ang = 2.0 * pi * f_idx / 11.0 + (0.2 if f_idx % 2 else 0.0)
        elev = 0.55 if f_idx % 2 == 0 else 0.18
        length = 2.4 + (f_idx % 3) * 0.35
        bm = bmesh.new()
        prev_l = prev_r = None
        for s in range(7):
            u = s / 6.0
            r_dist = length * u
            z_off = length * (elev * u - 0.58 * u * u)
            width = 0.34 * sin(pi * max(0.05, u * 0.92))
            cx = top.x + cos(ang) * r_dist
            cy = top.y + sin(ang) * r_dist
            cz = top.z + z_off
            px, py = -sin(ang) * width, cos(ang) * width
            vl = bm.verts.new((cx + px, cy + py, cz - width * 0.22))
            vc = bm.verts.new((cx, cy, cz))
            vr = bm.verts.new((cx - px, cy - py, cz - width * 0.22))
            if prev_l is not None:
                bm.faces.new((prev_l, prev_c, vc, vl))
                bm.faces.new((prev_c, prev_r, vr, vc))
            prev_l, prev_c, prev_r = vl, vc, vr
        _link_mesh(bpy, f"{name}_Frond_{f_idx}", bm, frond_mat)


def _add_pansi_boat(bpy, name: str, location, yaw_deg: float, hull_mat, deck_mat, thatch_mat, sail_mat, jute_mat, scale: float = 1.0):
    """Build an authentic curved Bengali wooden cargo pansi boat with thatched chhai canopy, mast, billowing sail, and cargo."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, radians(yaw_deg))
    root.scale = (scale, scale, scale)

    # Lofted curved clinker hull (length 5.4m, pointed upturned prow & stern)
    bm = bmesh.new()
    stations = [
        (-2.70, 0.04, 0.72, 0.45),
        (-2.10, 0.48, 0.56, 0.14),
        (-1.10, 0.88, 0.50, -0.02),
        (0.00, 0.96, 0.48, -0.05),
        (1.10, 0.85, 0.50, -0.02),
        (2.10, 0.46, 0.58, 0.15),
        (2.75, 0.04, 0.76, 0.48),
    ]
    rows = []
    for x, half_w, gunwale_z, keel_z in stations:
        prof = [
            (x, -half_w, gunwale_z),
            (x, -half_w * 0.72, keel_z + (gunwale_z - keel_z) * 0.25),
            (x, 0.0, keel_z),
            (x, half_w * 0.72, keel_z + (gunwale_z - keel_z) * 0.25),
            (x, half_w, gunwale_z),
        ]
        rows.append([bm.verts.new(p) for p in prof])
    for i in range(len(rows) - 1):
        for j in range(len(rows[i]) - 1):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    hull = _link_mesh(bpy, f"{name}_Hull", bm, hull_mat, subsurf=1)
    solid = hull.modifiers.new("HullThickness", "SOLIDIFY")
    solid.thickness = 0.06
    hull.parent = root

    # Planks deck
    for p_idx in range(-4, 5):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(p_idx * 0.42, 0.0, 0.26))
        plank = apply_material(bpy.context.object, deck_mat)
        plank.name = f"{name}_DeckPlank_{p_idx}"
        plank.scale = (0.38, 1.38 * (1.0 - abs(p_idx) * 0.09), 0.04)
        plank.parent = root

    # Curved arched bamboo-and-thatch chhai canopy over aft cargo hold
    bm_c = bmesh.new()
    c_rows = []
    for ix in range(7):
        x = -1.35 + ix * 0.34
        row = []
        for ia in range(9):
            ang = pi * ia / 8.0
            y = cos(ang) * 0.84
            z = 0.46 + sin(ang) * 0.78
            row.append(bm_c.verts.new((x, y, z)))
        c_rows.append(row)
    for i in range(len(c_rows) - 1):
        for j in range(len(c_rows[i]) - 1):
            bm_c.faces.new((c_rows[i][j], c_rows[i + 1][j], c_rows[i + 1][j + 1], c_rows[i][j + 1]))
    canopy = _link_mesh(bpy, f"{name}_ChhaiCanopy", bm_c, thatch_mat, subsurf=1)
    canopy.modifiers.new("ThatchDepth", "SOLIDIFY").thickness = 0.06
    canopy.parent = root

    # Mast, yardarm, and billowing curved canvas sail
    mast = create_curved_tube(bpy, f"{name}_Mast", [(0.65, 0.0, 0.25), (0.68, 0.0, 3.65)], [0.055, 0.036], hull_mat, 10, subsurf=0)
    mast.parent = root
    yard = create_curved_tube(bpy, f"{name}_Yardarm", [(0.68, -1.05, 3.25), (0.68, 1.05, 3.35)], [0.028, 0.028], hull_mat, 8, subsurf=0)
    yard.parent = root

    bm_s = bmesh.new()
    s_rows = []
    for iz in range(7):
        tz = iz / 6.0
        z = 1.05 + tz * 2.25
        row = []
        for iy in range(7):
            ty = (iy / 6.0) * 2.0 - 1.0
            y = ty * (0.95 + 0.12 * tz)
            billow = 0.36 * sin(pi * tz) * (1.0 - 0.35 * ty * ty)
            row.append(bm_s.verts.new((0.68 + billow, y, z)))
        s_rows.append(row)
    for i in range(6):
        for j in range(6):
            bm_s.faces.new((s_rows[i][j], s_rows[i][j + 1], s_rows[i + 1][j + 1], s_rows[i + 1][j]))
    sail = _link_mesh(bpy, f"{name}_BillowingSail", bm_s, sail_mat, subsurf=1)
    sail.parent = root

    # Stacked burlap jute cargo sacks
    for sx, sy, sz in [(1.15, -0.25, 0.44), (1.22, 0.26, 0.44), (1.58, 0.0, 0.42), (1.30, 0.0, 0.72)]:
        sack = create_lofted_mesh(
            bpy,
            f"{name}_JuteSack_{sx:.1f}_{sy:.1f}",
            [(-0.14, 0.24, 0.18, 0.0), (0.0, 0.28, 0.21, 0.0), (0.14, 0.22, 0.17, 0.0)],
            jute_mat,
            segments=14,
            location=(sx, sy, sz),
            subsurf=1,
        )
        sack.parent = root

    # Subtle animated river bobbing
    for f in range(1, 300, 36):
        phase = (f // 36) % 2
        root.location.z = location[2] + (0.04 if phase else -0.02)
        root.rotation_euler.x = radians(1.6 if phase else -1.4)
        root.keyframe_insert(data_path="location", index=2, frame=f)
        root.keyframe_insert(data_path="rotation_euler", index=0, frame=f)
    return root


def _add_bengali_factory(bpy, location, wood_mat, mud_plaster_mat, thatch_mat, crate_mat):
    """Build a multi-part 17th-century Bengal bamboo-and-mud East India Company factory warehouse with curved chala thatch roof."""
    fx, fy, fz = location
    # Raised mud-brick plinth
    bpy.ops.mesh.primitive_cube_add(size=1, location=(fx, fy, fz + 0.22))
    plinth = apply_material(bpy.context.object, mud_plaster_mat)
    plinth.name = "FactoryPlinth"
    plinth.scale = (6.6, 4.4, 0.45)

    # Wattle-and-daub main walls
    bpy.ops.mesh.primitive_cube_add(size=1, location=(fx, fy + 0.25, fz + 1.65))
    walls = apply_material(bpy.context.object, mud_plaster_mat)
    walls.name = "FactoryWalls"
    walls.scale = (5.8, 3.2, 2.5)

    # Exposed timber corner posts & veranda columns
    for px in (-2.9, -1.0, 1.0, 2.9):
        for py in (-1.95, 1.85):
            create_curved_tube(bpy, f"FactoryPost_{px}_{py}", [(fx + px, fy + py, fz + 0.2), (fx + px, fy + py, fz + 2.95)], [0.095, 0.088], wood_mat, 10, subsurf=0)

    # Recessed dark wooden doorway & shuttered windows
    dark_interior = material(bpy, "FactoryInteriorDark", (0.04, 0.03, 0.02), 0.95)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(fx, fy - 1.36, fz + 1.40))
    door = apply_material(bpy.context.object, dark_interior)
    door.name = "FactoryDoorway"
    door.scale = (1.15, 0.14, 1.95)
    for wx in (-1.85, 1.85):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(fx + wx, fy - 1.36, fz + 1.75))
        win = apply_material(bpy.context.object, wood_mat)
        win.name = f"FactoryWindow_{wx}"
        win.scale = (0.85, 0.16, 0.78)

    # Authentic curved Bengal dochala / charchala overhanging thatched roof
    bm = bmesh.new()
    nx, ny = 15, 11
    grid = []
    for iy in range(ny):
        ty = (iy / (ny - 1)) * 2.0 - 1.0
        row = []
        for ix in range(nx):
            tx = (ix / (nx - 1)) * 2.0 - 1.0
            rx = fx + tx * 3.75
            ry = fy + ty * 2.75
            # Curved gable ridge with characteristic drooping Bengali eaves
            ridge = 1.0 - abs(ty)
            sag = 0.28 * (1.0 - tx * tx)
            rz = fz + 2.65 + ridge * 1.65 + sag - 0.18 * (ty * ty)
            row.append(bm.verts.new((rx, ry, rz)))
        grid.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    roof = _link_mesh(bpy, "FactoryChalaThatchRoof", bm, thatch_mat, subsurf=1)
    roof.modifiers.new("ThatchBulk", "SOLIDIFY").thickness = 0.22

    # Stacked cargo crates & wicker baskets on veranda
    for cx, cy, cz, sc in [(fx - 2.2, fy - 1.65, fz + 0.72, (0.68, 0.56, 0.56)), (fx - 1.4, fy - 1.65, fz + 0.68, (0.58, 0.52, 0.48)), (fx + 2.2, fy - 1.65, fz + 0.72, (0.65, 0.55, 0.54))]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
        crate = apply_material(bpy.context.object, crate_mat)
        crate.name = f"VerandaCrate_{cx:.1f}"
        crate.scale = sc


def _add_wooden_ghat(bpy, start_x: float, y_shore: float, wood_mat):
    """Build a weathered wooden Hooghly river jetty/ghat on driven pilings with individual deck planks."""
    for idx in range(18):
        px = start_x + idx * 0.34
        bpy.ops.mesh.primitive_cube_add(size=1, location=(px, y_shore - 1.8, 0.42))
        plank = apply_material(bpy.context.object, wood_mat)
        plank.name = f"GhatPlank_{idx}"
        plank.scale = (0.30, 1.85, 0.08)
    for p_idx in range(6):
        px = start_x + p_idx * 1.15
        for py in (y_shore - 2.55, y_shore - 1.05):
            create_curved_tube(bpy, f"GhatPiling_{p_idx}_{py:.1f}", [(px, py, -0.8), (px, py, 0.85)], [0.085, 0.075], wood_mat, 10, subsurf=0)


def _add_dastak_prop(bpy, location, parchment_mat, wax_mat):
    """Create a detailed rolled & stamped crimson-wax-sealed 1717 dastak document prop."""
    dx, dy, dz = location
    scroll = create_curved_tube(bpy, "DastakParchmentScroll", [(dx - 0.16, dy, dz), (dx + 0.16, dy, dz)], [0.032, 0.032], parchment_mat, 16, subsurf=1)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.028, depth=0.012, location=(dx, dy - 0.032, dz + 0.008), rotation=(radians(85), 0, 0))
    seal = apply_material(bpy.context.object, wax_mat)
    seal.name = "DastakCrimsonWaxSeal"
    smooth_shade(seal)
    return scroll


def build(bpy, scene_cfg):
    ground_mat = material(bpy, "Hooghly_mud_riverbank", (0.24, 0.19, 0.13), 0.78, kind="stone")
    river_mat = material(bpy, "Hooghly_river_water", (0.09, 0.16, 0.18), 0.06, kind="water")
    wood_mat = material(bpy, "Hooghly_weathered_timber", (0.22, 0.13, 0.065), 0.76, kind="wood")
    plaster_mat = material(bpy, "Hooghly_mud_plaster", (0.42, 0.33, 0.22), 0.88, kind="stone")
    thatch_mat = material(bpy, "Hooghly_thatch_roof", (0.38, 0.29, 0.15), 0.92, kind="thatch")
    sail_mat = material(bpy, "Hooghly_canvas_sail", (0.76, 0.69, 0.55), 0.82, kind="cloth")
    jute_mat = material(bpy, "Hooghly_jute_sack", (0.44, 0.33, 0.18), 0.90, kind="thatch")
    palm_trunk_mat = material(bpy, "Hooghly_palm_bark", (0.23, 0.17, 0.12), 0.88, kind="wood")
    palm_frond_mat = material(bpy, "Hooghly_palm_frond", (0.12, 0.24, 0.08), 0.56, kind="foliage")
    crate_mat = material(bpy, "Hooghly_cargo_crate", (0.30, 0.20, 0.10), 0.78, kind="wood")
    parchment_mat = material(bpy, "Dastak_parchment", (0.82, 0.73, 0.54), 0.80, kind="stone")
    wax_mat = material(bpy, "Dastak_crimson_wax", (0.52, 0.05, 0.04), 0.28, kind="generic")

    _add_terrain(bpy, "HooghlyRiverbankTerrain", ground_mat)

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=90, location=(0, -34, -0.08))
    water = apply_material(bpy.context.object, river_mat)
    water.name = "HooghlyRiverWater"
    smooth_shade(water)

    _add_bengali_factory(bpy, (-2.4, 3.6, 0.0), wood_mat, plaster_mat, thatch_mat, crate_mat)
    _add_wooden_ghat(bpy, 2.2, -0.6, wood_mat)

    _add_pansi_boat(bpy, "HooghlyCargoBoat", (-4.4, -4.6, -0.06), 14.0, wood_mat, crate_mat, thatch_mat, sail_mat, jute_mat, scale=1.0)
    if scene_cfg.get("scene_id") == "s06_two_boats":
        _add_pansi_boat(bpy, "HooghlyEnglishBoat", (3.8, -5.4, -0.06), -12.0, material(bpy, "English_hull_oak", (0.16, 0.09, 0.045), 0.70, kind="wood"), crate_mat, thatch_mat, sail_mat, jute_mat, scale=1.12)

    # Lush palm grove framing the riverbank
    palms = [
        (-8.6, 3.2, 6.2, 0.9, -0.4),
        (-6.2, 5.8, 7.4, -0.7, 0.5),
        (-1.2, 7.6, 6.8, 0.6, 0.3),
        (5.4, 4.6, 7.1, -0.8, -0.4),
        (8.8, 2.8, 5.9, 1.1, 0.2),
    ]
    for idx, (px, py, h, lx, ly) in enumerate(palms):
        _add_palm_tree(bpy, f"HooghlyPalm_{idx}", (px, py, 0.05), h, lx, ly, palm_trunk_mat, palm_frond_mat)

    dastak_loc = (0.4, -0.9, 1.05)
    _add_dastak_prop(bpy, dastak_loc, parchment_mat, wax_mat)

    setup_lighting(bpy, scene_cfg.get("lighting", {}).get("preset", "dawn_misty"), scene_cfg.get("lighting"))

    anchors = {
        "char_job_charnock_pos": (-1.6, -0.4, 0.08),
        "char_company_agent_pos": (-0.4, -0.7, 0.08),
        "char_bengali_merchant_pos": (1.6, -0.5, 0.08),
        "char_mughal_officer_pos": (2.9, -1.2, 0.08),
        "char_job_pos": (-1.6, -0.4, 0.08),
        "char_merchant_pos": (1.6, -0.5, 0.08),
        "char_officer_pos": (2.9, -1.2, 0.08),
    }
    props = {"dastak_document": dastak_loc}
    return {"anchors": anchors, "props": props, "cameras": {}, "lights": [], "ground_y": 0.0}
