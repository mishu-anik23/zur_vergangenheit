"""Procedural PBR shaders, sculpted humanoid anatomy, asset import, and cinematic lighting for Blender 4.2+/5.x."""
from __future__ import annotations

import math
from pathlib import Path
from math import cos, pi, radians, sin

import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]

FABRIC_COLORS = {
    "wool_black": (0.045, 0.052, 0.068),
    "wool_dark": (0.09, 0.105, 0.13),
    "velvet_blue": (0.055, 0.10, 0.22),
    "wide_brim_felt_black": (0.025, 0.028, 0.036),
    "tricorn_brown": (0.16, 0.085, 0.042),
    "tricorn_dark": (0.05, 0.042, 0.038),
    "linen_white": (0.80, 0.75, 0.65),
    "leather_brown_dull": (0.15, 0.075, 0.038),
    "cotton_white": (0.83, 0.79, 0.68),
    "cotton_cream": (0.72, 0.61, 0.43),
    "cotton_plain": (0.50, 0.40, 0.28),
    "cotton_dark": (0.16, 0.13, 0.10),
    "silk_white_gold": (0.78, 0.66, 0.38),
    "silk_white": (0.82, 0.76, 0.60),
    "cotton_blue": (0.11, 0.18, 0.34),
}

SKIN_TONES = (
    (0.42, 0.22, 0.13),
    (0.54, 0.30, 0.19),
    (0.64, 0.39, 0.26),
    (0.34, 0.17, 0.10),
)

DEFAULT_PROFILES = {
    "job_charnock": {
        "height_m": 1.80,
        "build": 0.94,
        "skin_tone": "fair",
        "facial_hair": "short_beard",
        "headwear": "wide_brim_hat",
        "age": 0.68,
    },
    "company_agent": {
        "height_m": 1.72,
        "build": 1.04,
        "skin_tone": "fair",
        "facial_hair": "moustache",
        "headwear": "tricorn_hat",
        "age": 0.42,
    },
    "bengali_merchant": {
        "height_m": 1.68,
        "build": 1.08,
        "skin_tone": "medium",
        "facial_hair": "moustache",
        "headwear": "oiled_hair",
        "age": 0.60,
    },
    "jomidar_agent": {
        "height_m": 1.71,
        "build": 0.86,
        "skin_tone": "deep",
        "facial_hair": "thin_moustache",
        "headwear": "oiled_hair",
        "age": 0.48,
    },
    "murshid_quli_khan": {
        "height_m": 1.74,
        "build": 1.16,
        "skin_tone": "medium",
        "facial_hair": "full_beard",
        "headwear": "jeweled_turban",
        "age": 0.76,
    },
    "mughal_officer": {
        "height_m": 1.79,
        "build": 1.03,
        "skin_tone": "deep",
        "facial_hair": "full_beard",
        "headwear": "blue_turban",
        "age": 0.52,
    },
}

TONE_COLORS = {
    "fair": (0.64, 0.41, 0.29),
    "medium": (0.45, 0.26, 0.16),
    "deep": (0.31, 0.16, 0.10),
}


def _set_input(node, name: str, value) -> None:
    inp = node.inputs.get(name)
    if inp is not None:
        inp.default_value = value


def _detect_material_kind(name: str) -> str:
    low = name.lower()
    if any(k in low for k in ("water", "river", "puddle")):
        return "water"
    if any(k in low for k in ("skin", "face", "hand")):
        return "skin"
    if any(k in low for k in ("flame", "lamp", "glow", "candle_flame")):
        return "flame"
    if any(k in low for k in ("gold", "brass", "gild", "coin", "jewel", "iron", "steel", "spear", "metal", "lock")):
        return "metal"
    if any(k in low for k in ("wood", "timber", "boat", "oak", "pillar", "bamboo", "bark", "palm_trunk", "table", "chest")):
        return "wood"
    if any(k in low for k in ("thatch", "straw", "jute", "burlap", "sack", "rope")):
        return "thatch"
    if any(k in low for k in ("stone", "plaster", "mud", "riverbank", "floor", "wall", "parchment", "paper", "ledger")):
        return "stone"
    if any(k in low for k in ("cloth", "shirt", "jama", "chadar", "dhoti", "turban", "silk", "carpet", "sail", "canvas", "coat", "hat")):
        return "cloth"
    if any(k in low for k in ("leaf", "frond", "foliage", "grass")):
        return "foliage"
    return "generic"


def material(bpy, name: str, color, roughness: float = 0.80, metallic: float | None = None, kind: str | None = None):
    """Create a rich procedural PBR material with bump, color variation, sheen/SSS/metal."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    principled = nodes.get("Principled BSDF")
    if principled is None:
        principled = nodes.new("ShaderNodeBsdfPrincipled")

    mat_kind = kind or _detect_material_kind(name)
    _set_input(principled, "Base Color", (*color, 1.0))
    _set_input(principled, "Roughness", roughness)

    tex_coord = nodes.new("ShaderNodeTexCoord")

    if mat_kind == "flame":
        _set_input(principled, "Base Color", (1.0, 0.72, 0.25, 1.0))
        _set_input(principled, "Emission Color", (1.0, 0.52, 0.12, 1.0))
        _set_input(principled, "Emission Strength", 18.0)
        _set_input(principled, "Roughness", 0.2)
        return mat

    if mat_kind == "water":
        _set_input(principled, "Roughness", min(roughness, 0.08))
        _set_input(principled, "IOR", 1.333)
        _set_input(principled, "Specular IOR Level", 0.65)
        _set_input(principled, "Coat Weight", 0.35)
        noise1 = nodes.new("ShaderNodeTexNoise")
        noise1.inputs["Scale"].default_value = 9.5
        noise1.inputs["Detail"].default_value = 7.0
        noise1.inputs["Roughness"].default_value = 0.55
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.inputs["Scale"].default_value = 6.0
        wave.inputs["Distortion"].default_value = 4.5
        wave.inputs["Detail"].default_value = 4.0
        mix_h = nodes.new("ShaderNodeMath")
        mix_h.operation = "MULTIPLY_ADD"
        mix_h.inputs[1].default_value = 0.45
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.04
        links.new(tex_coord.outputs["Object"], noise1.inputs["Vector"])
        links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
        links.new(wave.outputs["Fac"], mix_h.inputs[0])
        links.new(noise1.outputs["Fac"], mix_h.inputs[2])
        links.new(mix_h.outputs["Value"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], principled.inputs["Normal"])
        return mat

    if mat_kind == "skin":
        _set_input(principled, "Roughness", 0.46)
        _set_input(principled, "Subsurface Weight", 0.28)
        _set_input(principled, "Subsurface Scale", 0.025)
        _set_input(principled, "Specular IOR Level", 0.45)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 140.0
        noise.inputs["Detail"].default_value = 6.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.06
        bump.inputs["Distance"].default_value = 0.004
        links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], principled.inputs["Normal"])
        return mat

    if mat_kind == "metal":
        _set_input(principled, "Metallic", 0.92 if metallic is None else metallic)
        _set_input(principled, "Roughness", min(roughness, 0.36))
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 28.0
        noise.inputs["Detail"].default_value = 6.0
        ramp = nodes.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value = 0.16
        ramp.inputs["To Max"].default_value = 0.46
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.008
        links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        links.new(ramp.outputs["Result"], principled.inputs["Roughness"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], principled.inputs["Normal"])
        return mat

    # Wood / Stone / Thatch / Cloth / Foliage procedural PBR shading
    mapping = nodes.new("ShaderNodeMapping")
    if mat_kind == "wood":
        mapping.inputs["Scale"].default_value = (1.5, 1.5, 9.0)
        scale_val, detail_val, bump_str = 12.0, 8.0, 0.24
    elif mat_kind == "thatch":
        mapping.inputs["Scale"].default_value = (2.5, 12.0, 2.5)
        scale_val, detail_val, bump_str = 34.0, 9.0, 0.38
    elif mat_kind == "stone":
        mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
        scale_val, detail_val, bump_str = 10.0, 10.0, 0.32
    elif mat_kind == "cloth":
        mapping.inputs["Scale"].default_value = (8.0, 8.0, 8.0)
        scale_val, detail_val, bump_str = 55.0, 5.0, 0.16
        _set_input(principled, "Sheen Weight", 0.45)
        if "silk" in name.lower():
            _set_input(principled, "Roughness", 0.38)
            _set_input(principled, "Coat Weight", 0.25)
    elif mat_kind == "foliage":
        mapping.inputs["Scale"].default_value = (3.0, 8.0, 3.0)
        scale_val, detail_val, bump_str = 18.0, 5.0, 0.16
        _set_input(principled, "Subsurface Weight", 0.22)
        _set_input(principled, "Roughness", 0.52)
    else:
        scale_val, detail_val, bump_str = 16.0, 5.0, 0.14

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale_val
    noise.inputs["Detail"].default_value = detail_val
    noise.inputs["Roughness"].default_value = 0.62

    dark_col = tuple(max(0.0, c * 0.66) for c in color)
    light_col = tuple(min(1.0, c * 1.18) for c in color)
    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (*dark_col, 1.0)
    mix_col.inputs["B"].default_value = (*light_col, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.02

    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])
    links.new(mix_col.outputs["Result"], principled.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    return mat


def apply_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def smooth_shade(obj) -> None:
    if obj.type == "MESH" and obj.data:
        for poly in obj.data.polygons:
            poly.use_smooth = True


def _link_mesh(bpy, name: str, bm, mat, location=(0, 0, 0), subsurf: int = 0):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    if mat is not None:
        obj.data.materials.append(mat)
    smooth_shade(obj)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def create_lofted_mesh(bpy, name: str, rings: list[tuple[float, float, float, float]], mat, segments: int = 20, cap: bool = True, location=(0, 0, 0), subsurf: int = 1):
    """Build a smooth organic mesh by lofting elliptical rings: [(z, rx, ry, y_offset), ...]."""
    bm = bmesh.new()
    ring_verts = []
    for z, rx, ry, y_off in rings:
        row = []
        for i in range(segments):
            ang = 2.0 * pi * i / segments
            row.append(bm.verts.new((rx * cos(ang), y_off + ry * sin(ang), z)))
        ring_verts.append(row)
    bm.verts.ensure_lookup_table()
    for r in range(len(ring_verts) - 1):
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((ring_verts[r][i], ring_verts[r][ni], ring_verts[r + 1][ni], ring_verts[r + 1][i]))
    if cap and len(ring_verts) >= 2:
        bm.faces.new(list(reversed(ring_verts[0])))
        bm.faces.new(ring_verts[-1])
    return _link_mesh(bpy, name, bm, mat, location=location, subsurf=subsurf)


def create_curved_tube(bpy, name: str, points: list[tuple[float, float, float]], radii: list[float], mat, segments: int = 14, subsurf: int = 1):
    """Create a smooth tapered organic limb/trunk/branch along 3D centerline points."""
    bm = bmesh.new()
    rings = []
    vecs = [Vector(p) for p in points]
    for idx, p in enumerate(vecs):
        if idx == 0:
            tangent = (vecs[1] - vecs[0]).normalized()
        elif idx == len(vecs) - 1:
            tangent = (vecs[-1] - vecs[-2]).normalized()
        else:
            tangent = (vecs[idx + 1] - vecs[idx - 1]).normalized()
        ref = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        r = radii[idx]
        row = []
        for i in range(segments):
            ang = 2.0 * pi * i / segments
            pt = p + (side * cos(ang) + up * sin(ang)) * r
            row.append(bm.verts.new(pt))
        rings.append(row)
    for idx in range(len(rings) - 1):
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((rings[idx][i], rings[idx][ni], rings[idx + 1][ni], rings[idx + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _link_mesh(bpy, name, bm, mat, subsurf=subsurf)


def setup_lighting(bpy, preset: str = "day_clear", lighting_cfg: dict | None = None):
    """Configure atmospheric world sky, volumetric mist, cinema 3-point lighting, and color management."""
    scene = bpy.context.scene
    lighting_cfg = lighting_cfg or {}
    if scene.world is None:
        scene.world = bpy.data.worlds.new("HistoricalSceneWorld")
    scene.world.use_nodes = True
    wnodes = scene.world.node_tree.nodes
    wlinks = scene.world.node_tree.links
    wnodes.clear()

    presets = {
        "dawn_misty": {
            "zenith": (0.18, 0.24, 0.36),
            "horizon": (0.95, 0.62, 0.34),
            "world_str": 0.95,
            "sun_color": (1.0, 0.72, 0.44),
            "sun_energy": 4.2,
            "sun_elev": 11.0,
            "sun_azim": 32.0,
            "fill_color": (0.55, 0.68, 0.88),
            "fill_energy": 360.0,
            "rim_color": (1.0, 0.66, 0.35),
            "rim_energy": 520.0,
            "fog": 0.014,
        },
        "darbar_afternoon": {
            "zenith": (0.28, 0.38, 0.54),
            "horizon": (0.96, 0.82, 0.58),
            "world_str": 0.65,
            "sun_color": (1.0, 0.84, 0.58),
            "sun_energy": 5.2,
            "sun_elev": 36.0,
            "sun_azim": -38.0,
            "fill_color": (0.85, 0.68, 0.46),
            "fill_energy": 420.0,
            "rim_color": (1.0, 0.74, 0.38),
            "rim_energy": 680.0,
            "fog": 0.005,
        },
        "overcast_monsoon": {
            "zenith": (0.20, 0.24, 0.28),
            "horizon": (0.42, 0.48, 0.50),
            "world_str": 1.05,
            "sun_color": (0.72, 0.80, 0.88),
            "sun_energy": 2.4,
            "sun_elev": 26.0,
            "sun_azim": -18.0,
            "fill_color": (0.52, 0.62, 0.68),
            "fill_energy": 520.0,
            "rim_color": (0.75, 0.84, 0.90),
            "rim_energy": 380.0,
            "fog": 0.018,
        },
        "night_candle": {
            "zenith": (0.012, 0.015, 0.025),
            "horizon": (0.04, 0.028, 0.02),
            "world_str": 0.22,
            "sun_color": (0.35, 0.45, 0.70),
            "sun_energy": 0.35,
            "sun_elev": 22.0,
            "sun_azim": 50.0,
            "fill_color": (1.0, 0.58, 0.22),
            "fill_energy": 240.0,
            "rim_color": (0.38, 0.50, 0.78),
            "rim_energy": 180.0,
            "fog": 0.012,
        },
        "day_clear": {
            "zenith": (0.18, 0.38, 0.72),
            "horizon": (0.86, 0.84, 0.72),
            "world_str": 1.1,
            "sun_color": (1.0, 0.92, 0.76),
            "sun_energy": 5.5,
            "sun_elev": 48.0,
            "sun_azim": 28.0,
            "fill_color": (0.68, 0.80, 0.98),
            "fill_energy": 440.0,
            "rim_color": (1.0, 0.88, 0.66),
            "rim_energy": 500.0,
            "fog": 0.004,
        },
        "day_hot": {
            "zenith": (0.24, 0.44, 0.74),
            "horizon": (0.98, 0.90, 0.74),
            "world_str": 1.25,
            "sun_color": (1.0, 0.94, 0.82),
            "sun_energy": 6.4,
            "sun_elev": 65.0,
            "sun_azim": 14.0,
            "fill_color": (0.84, 0.88, 0.95),
            "fill_energy": 520.0,
            "rim_color": (1.0, 0.92, 0.74),
            "rim_energy": 580.0,
            "fog": 0.006,
        },
    }
    cfg = presets.get(preset, presets["day_clear"])

    # Sky vertical gradient shader
    out_node = wnodes.new("ShaderNodeOutputWorld")
    bg = wnodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = cfg["world_str"]
    tc = wnodes.new("ShaderNodeTexCoord")
    sep = wnodes.new("ShaderNodeSeparateXYZ")
    ramp = wnodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*cfg["horizon"], 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (*cfg["zenith"], 1.0)
    wlinks.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wlinks.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wlinks.new(ramp.outputs["Color"], bg.inputs["Color"])
    wlinks.new(bg.outputs["Background"], out_node.inputs["Surface"])

    # Directional sunlight
    elev = float(lighting_cfg.get("sun_elevation_deg", cfg["sun_elev"]))
    elev = max(6.0, elev) if preset != "night_candle" else 20.0
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 12))
    sun = bpy.context.object
    sun.name = "SceneSunLight"
    sun.data.energy = cfg["sun_energy"]
    sun.data.color = cfg["sun_color"]
    sun.data.angle = radians(2.5 if preset != "overcast_monsoon" else 14.0)
    sun.rotation_euler = (radians(90.0 - elev), 0.0, radians(cfg["sun_azim"]))

    # Soft cinema key/fill bounce area light
    bpy.ops.object.light_add(type="AREA", location=(-5.5, -7.5, 6.2))
    fill = bpy.context.object
    fill.name = "SceneFillLight"
    fill.data.energy = cfg["fill_energy"]
    fill.data.color = cfg["fill_color"]
    fill.data.shape = "DISK"
    fill.data.size = 6.5
    fill.rotation_euler = (Vector((0, 0, 1.2)) - fill.location).to_track_quat("-Z", "Y").to_euler()

    # Back/rim highlight for photographic subject separation
    bpy.ops.object.light_add(type="AREA", location=(5.2, 6.8, 5.4))
    rim = bpy.context.object
    rim.name = "SceneRimLight"
    rim.data.energy = cfg["rim_energy"]
    rim.data.color = cfg["rim_color"]
    rim.data.shape = "RECTANGLE"
    rim.data.size = 5.0
    rim.data.size_y = 2.5
    rim.rotation_euler = (Vector((0, 0, 1.4)) - rim.location).to_track_quat("-Z", "Y").to_euler()

    # Color management — safely pick AgX / Filmic / Standard depending on Blender build
    available = {item.identifier for item in scene.view_settings.bl_rna.properties["view_transform"].enum_items}
    for pref in ("AgX", "Filmic", "Standard"):
        if pref in available:
            scene.view_settings.view_transform = pref
            break
    try:
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05 if preset != "night_candle" else -0.15
    scene.view_settings.gamma = 1.0


def _ellipsoid(bpy, name, location, scale, mat, segments=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    smooth_shade(obj)
    return obj


def _curve(bpy, name, points, bevel_depth, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 3
    spline = curve.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for point, coordinates in zip(spline.points, points):
        point.co = (*coordinates, 1)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def _garment_color(appearance, fallback):
    garments = appearance.get("materials", {})
    for token in garments.values():
        for key, value in FABRIC_COLORS.items():
            if key in str(token):
                return value
    return fallback


def import_character_asset(bpy, name: str, appearance: dict, location, target_height: float = 1.75):
    """Import an external photorealistic .glb/.gltf/.fbx/.blend character model if present."""
    model_rel = appearance.get("model", "")
    if not model_rel:
        return None
    candidates = [
        ROOT / "data" / "assets" / model_rel,
        ROOT / model_rel,
        ROOT / "data" / "assets" / "models" / "characters" / f"{name}.glb",
        ROOT / "data" / "assets" / "models" / "characters" / f"{name}.fbx",
    ]
    asset_path = next((p for p in candidates if p.exists() and p.is_file()), None)
    if asset_path is None:
        return None

    before = set(bpy.data.objects)
    suffix = asset_path.suffix.lower()
    if suffix in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(asset_path))
    elif suffix == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(asset_path))
    elif suffix == ".obj":
        bpy.ops.wm.obj_import(filepath=str(asset_path))
    else:
        return None

    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        return None

    root = bpy.data.objects.new(f"CHAR_{name}", None)
    bpy.context.collection.objects.link(root)
    root.location = location

    # Compute bounding box height and normalize to target_height with feet at z=0
    min_z, max_z = float("inf"), float("-inf")
    for obj in imported:
        if obj.type == "MESH":
            for corner in obj.bound_box:
                wc = obj.matrix_world @ Vector(corner)
                min_z = min(min_z, wc.z)
                max_z = max(max_z, wc.z)
    scale_factor = target_height / max(0.2, max_z - min_z) if min_z < max_z else 1.0
    for obj in imported:
        if obj.parent is None:
            obj.parent = root
            obj.scale = obj.scale * scale_factor
            obj.location.z -= min_z * scale_factor
    root["asset_source"] = str(asset_path)
    return root


def add_humanoid(bpy, name: str, location, color, appearance=None, profile=None, facing_target=None, dialogue_times=None, fps: int = 24):
    """Build a sculpted anatomical period human figure (or import external .glb asset if available)."""
    appearance = appearance or {}
    profile = {**DEFAULT_PROFILES.get(name, {}), **(profile or {})}
    target_height = float(profile.get("height_m", 1.72))

    # First try external photorealistic 3D character asset if installed in data/assets/models/characters/
    imported_root = import_character_asset(bpy, name, appearance, location, target_height=target_height)
    if imported_root is not None:
        if facing_target is not None:
            direction = Vector(facing_target) - Vector(location)
            direction.z = 0
            if direction.length > 0.05:
                imported_root.rotation_euler.z = math.atan2(direction.y, direction.x) + pi * 0.5
        return imported_root

    outfit = appearance.get("materials", {})
    style_hint = " ".join([name, str(appearance.get("model", "")), *map(str, outfit.values())]).lower()
    european = any(word in style_hint for word in ("european", "charnock", "wool", "tricorn"))
    mughal = any(word in style_hint for word in ("mughal", "jama", "turban", "nawab", "silk"))
    is_guard = "guard" in name or "officer" in name

    fabric_color = _garment_color(appearance, color)
    skin_color = TONE_COLORS.get(
        profile.get("skin_tone"),
        SKIN_TONES[sum(ord(char) for char in name) % len(SKIN_TONES)],
    )
    build = float(profile.get("build", 1.0))

    cloth = material(bpy, f"{name}_cloth", fabric_color, roughness=0.72, kind="cloth")
    trim_color = (0.76, 0.56, 0.20) if mughal else (0.58, 0.44, 0.18)
    trim = material(bpy, f"{name}_trim", trim_color, roughness=0.32, kind="metal" if mughal else "cloth")
    skin = material(bpy, f"{name}_skin", skin_color, roughness=0.45, kind="skin")
    hair_col = (0.14, 0.11, 0.09) if float(profile.get("age", 0.5)) > 0.65 else (0.045, 0.032, 0.024)
    hair_mat = material(bpy, f"{name}_hair", hair_col, roughness=0.62, kind="cloth")
    eye_iris = material(bpy, f"{name}_eyes", (0.05, 0.032, 0.022), roughness=0.06, kind="generic")
    eye_white = material(bpy, f"{name}_eye_whites", (0.86, 0.82, 0.76), roughness=0.14, kind="generic")
    lip_mat = material(bpy, f"{name}_lips", tuple(max(0.0, c * 0.78) for c in skin_color), roughness=0.38, kind="skin")
    shoe = material(bpy, f"{name}_shoes", (0.09, 0.05, 0.028), roughness=0.55, kind="wood")

    root = bpy.data.objects.new(f"CHAR_{name}", None)
    bpy.context.collection.objects.link(root)
    root.location = location

    parts = []

    # Sculpted continuous torso + neck (in local character space, height ~1.75 m)
    w = build
    torso_rings = [
        (0.82, 0.175 * w, 0.115 * w, 0.0),    # hips
        (0.95, 0.155 * w, 0.105 * w, 0.0),    # waist
        (1.12, 0.185 * w, 0.125 * w, -0.01),  # lower ribcage
        (1.30, 0.215 * w, 0.135 * w, -0.015), # chest/pectorals
        (1.42, 0.230 * w, 0.115 * w, 0.0),    # broad shoulders
        (1.48, 0.115, 0.095, 0.0),            # trapezius / collar
    ]
    torso_mat = cloth if (european or mughal) else skin
    parts.append(create_lofted_mesh(bpy, f"{name}_torso", torso_rings, torso_mat, segments=22, subsurf=1))

    # Anatomical neck
    neck_rings = [
        (1.45, 0.072, 0.068, 0.0),
        (1.53, 0.058, 0.056, -0.005),
        (1.59, 0.060, 0.062, -0.008),
    ]
    parts.append(create_lofted_mesh(bpy, f"{name}_neck", neck_rings, skin, segments=18, subsurf=1))

    # Period lower garments & footwear
    if european:
        shirt_mat = material(bpy, f"{name}_shirt_cloth", FABRIC_COLORS.get(outfit.get("shirt"), (0.82, 0.78, 0.68)), 0.74, kind="cloth")
        vest_rings = [
            (0.88, 0.155 * w, 0.118 * w, -0.012),
            (1.15, 0.182 * w, 0.132 * w, -0.016),
            (1.40, 0.165 * w, 0.118 * w, -0.012),
        ]
        parts.append(create_lofted_mesh(bpy, f"{name}_shirt_vest", vest_rings, shirt_mat, segments=18, subsurf=1))
        # Split coat tails / flared 17th-century frock coat
        coat_skirt = [
            (0.56, 0.245 * w, 0.165 * w, 0.025),
            (0.76, 0.205 * w, 0.140 * w, 0.015),
            (0.96, 0.172 * w, 0.120 * w, 0.008),
        ]
        parts.append(create_lofted_mesh(bpy, f"{name}_coat_skirt", coat_skirt, cloth, segments=20, subsurf=1))
        for i in range(5):
            parts.append(_ellipsoid(bpy, f"{name}_button_{i}", (0.045, -0.132 * w, 1.33 - i * 0.085), (0.012, 0.008, 0.012), trim, 10, 8))
        # Cravat
        parts.append(_ellipsoid(bpy, f"{name}_cravat", (0.0, -0.068, 1.46), (0.055, 0.032, 0.062), shirt_mat, 14, 10))
        for side in (-1, 1):
            parts.append(create_curved_tube(bpy, f"{name}_leg_{side}", [(side * 0.095, 0.0, 0.86), (side * 0.10, -0.015, 0.48), (side * 0.105, 0.01, 0.09)], [0.082 * w, 0.066 * w, 0.054], cloth, 14))
            parts.append(_ellipsoid(bpy, f"{name}_boot_{side}", (side * 0.105, -0.045, 0.055), (0.055, 0.125, 0.052), shoe, 14, 10))
    elif mughal:
        # Flared pleated Mughal Jama robe + gold-embroidered waist patka sash
        jama_rings = [
            (0.24, 0.34 * w, 0.25 * w, 0.0),
            (0.54, 0.27 * w, 0.20 * w, 0.0),
            (0.84, 0.20 * w, 0.14 * w, 0.0),
            (0.98, 0.175 * w, 0.122 * w, 0.0),
        ]
        parts.append(create_lofted_mesh(bpy, f"{name}_jama", jama_rings, cloth, segments=28, subsurf=1))
        patka_rings = [
            (0.93, 0.195 * w, 0.138 * w, 0.0),
            (1.01, 0.190 * w, 0.135 * w, 0.0),
            (1.06, 0.186 * w, 0.132 * w, 0.0),
        ]
        parts.append(create_lofted_mesh(bpy, f"{name}_patka", patka_rings, trim, segments=24, subsurf=1))
        parts.append(_curve(bpy, f"{name}_sash", [(-0.14 * w, -0.115 * w, 1.42), (-0.04, -0.142 * w, 1.24), (0.09 * w, -0.136 * w, 1.04)], 0.024, trim))
        for side in (-1, 1):
            parts.append(create_curved_tube(bpy, f"{name}_pyjama_{side}", [(side * 0.09, 0.0, 0.32), (side * 0.095, 0.0, 0.08)], [0.062, 0.048], cloth, 12))
            parts.append(_ellipsoid(bpy, f"{name}_jutti_{side}", (side * 0.095, -0.04, 0.045), (0.052, 0.115, 0.04), shoe, 14, 10))
    else:
        # Authentic Bengali draped dhoti + diagonal woven cotton chadar shawl
        dhoti_rings = [
            (0.22, 0.25 * w, 0.18 * w, 0.0),
            (0.55, 0.22 * w, 0.155 * w, 0.0),
            (0.86, 0.19 * w, 0.132 * w, 0.0),
            (0.96, 0.175 * w, 0.120 * w, 0.0),
        ]
        parts.append(create_lofted_mesh(bpy, f"{name}_dhoti", dhoti_rings, cloth, segments=24, subsurf=1))
        chadar_col = FABRIC_COLORS.get(outfit.get("chadar"), (0.72, 0.61, 0.43))
        chadar_mat = material(bpy, f"{name}_chadar_cloth", chadar_col, roughness=0.78, kind="cloth")
        parts.append(_curve(bpy, f"{name}_chadar_drape", [(-0.19 * w, 0.04, 1.44), (-0.16 * w, -0.135 * w, 1.38), (-0.02, -0.152 * w, 1.22), (0.14 * w, -0.135 * w, 1.05), (0.20 * w, 0.03, 0.94)], 0.062, chadar_mat))
        parts.append(_curve(bpy, f"{name}_chadar_border", [(-0.15 * w, -0.155 * w, 1.39), (-0.01, -0.172 * w, 1.23), (0.14 * w, -0.152 * w, 1.06)], 0.011, trim))
        for side in (-1, 1):
            parts.append(create_curved_tube(bpy, f"{name}_ankle_{side}", [(side * 0.095, 0.0, 0.28), (side * 0.10, 0.0, 0.06)], [0.052, 0.042], skin, 12))
            parts.append(_ellipsoid(bpy, f"{name}_sandal_{side}", (side * 0.10, -0.035, 0.035), (0.050, 0.108, 0.032), shoe, 12, 8))

    # Tapered articulated arms & sculpted hands
    sleeve_mat = cloth if (european or mughal) else skin
    for side in (-1, 1):
        # Slight natural asymmetry so characters don't look robotic
        elbow_y = -0.04 if side == 1 else -0.02
        wrist_y = -0.13 if side == 1 else -0.08
        wrist_z = 0.96 if side == 1 else 0.89
        arm_pts = [
            (side * 0.215 * w, 0.0, 1.40),
            (side * 0.255 * w, elbow_y, 1.15),
            (side * 0.225 * w, wrist_y, wrist_z),
        ]
        parts.append(create_curved_tube(bpy, f"{name}_arm_{side}", arm_pts, [0.062 * w, 0.052 * w, 0.038], sleeve_mat, 14))
        parts.append(_ellipsoid(bpy, f"{name}_hand_{side}", (side * 0.22 * w, wrist_y - 0.025, wrist_z - 0.055), (0.036, 0.024, 0.056), skin, 12, 8))

    # Sculpted anatomical head (cranium, cheeks, jawline, chin)
    head_root = bpy.data.objects.new(f"{name}_head_rig", None)
    bpy.context.collection.objects.link(head_root)
    head_root.location = (0.0, -0.008, 1.59)
    parts.append(head_root)

    head_rings = [
        (0.00, 0.054, 0.064, -0.015),  # chin / jaw base
        (0.04, 0.074, 0.088, -0.010),  # jawline
        (0.09, 0.084, 0.098, -0.004),  # cheekbones
        (0.14, 0.086, 0.102, 0.002),   # brow / temples
        (0.19, 0.080, 0.096, 0.008),   # forehead / upper cranium
        (0.23, 0.056, 0.068, 0.008),   # crown
    ]
    head_mesh = create_lofted_mesh(bpy, f"{name}_head", head_rings, skin, segments=24, subsurf=2)
    head_parts = [head_mesh]

    # Nose bridge, ears, eye sockets, realistic eyeballs, brows, lips
    nose = create_lofted_mesh(
        bpy,
        f"{name}_nose",
        [(0.065, 0.016, 0.018, -0.105), (0.095, 0.012, 0.016, -0.102), (0.125, 0.009, 0.011, -0.092)],
        skin,
        segments=12,
        subsurf=1,
    )
    head_parts.append(nose)
    head_parts.append(_curve(bpy, f"{name}_lips", [(-0.026, -0.086, 0.046), (0.0, -0.096, 0.044), (0.026, -0.086, 0.046)], 0.0065, lip_mat))
    for side in (-1, 1):
        head_parts.append(_ellipsoid(bpy, f"{name}_ear_{side}", (side * 0.086, 0.005, 0.105), (0.016, 0.022, 0.034), skin, 12, 8))
        head_parts.append(_ellipsoid(bpy, f"{name}_eye_white_{side}", (side * 0.033, -0.085, 0.118), (0.016, 0.012, 0.011), eye_white, 14, 10))
        head_parts.append(_ellipsoid(bpy, f"{name}_iris_{side}", (side * 0.033, -0.095, 0.118), (0.008, 0.006, 0.009), eye_iris, 12, 8))
        head_parts.append(_curve(bpy, f"{name}_brow_{side}", [(side * 0.056, -0.084, 0.136), (side * 0.034, -0.096, 0.141), (side * 0.012, -0.092, 0.137)], 0.006, hair_mat))

    # Hair cap
    hair_rings = [
        (0.11, 0.086, 0.098, 0.014),
        (0.17, 0.090, 0.104, 0.012),
        (0.22, 0.072, 0.084, 0.010),
        (0.245, 0.042, 0.050, 0.008),
    ]
    head_parts.append(create_lofted_mesh(bpy, f"{name}_hair_cap", hair_rings, hair_mat, segments=20, subsurf=1))

    # Facial hair
    facial_hair = profile.get("facial_hair", "none")
    if facial_hair in ("short_beard", "full_beard"):
        b_rings = [
            (-0.025 if facial_hair == "full_beard" else -0.005, 0.042, 0.034, -0.052),
            (0.025, 0.068, 0.058, -0.042),
            (0.065, 0.078, 0.064, -0.032),
        ]
        head_parts.append(create_lofted_mesh(bpy, f"{name}_beard", b_rings, hair_mat, segments=18, subsurf=1))
    if facial_hair in ("moustache", "thin_moustache", "short_beard", "full_beard"):
        m_thick = 0.007 if facial_hair == "thin_moustache" else 0.011
        head_parts.append(_curve(bpy, f"{name}_moustache", [(-0.040, -0.082, 0.052), (-0.016, -0.098, 0.060), (0.016, -0.098, 0.060), (0.040, -0.082, 0.052)], m_thick, hair_mat))

    # Historical headwear
    headwear = profile.get("headwear", "none")
    if headwear in ("jeweled_turban", "blue_turban") or mughal:
        turban_col = FABRIC_COLORS.get(outfit.get("turban"), (0.82, 0.76, 0.62) if headwear == "jeweled_turban" else (0.11, 0.18, 0.34))
        turban_mat = material(bpy, f"{name}_turban_cloth", turban_col, roughness=0.58, kind="cloth")
        turban_rings = [
            (0.155, 0.098, 0.110, 0.006),
            (0.195, 0.122, 0.132, 0.004),
            (0.245, 0.115, 0.124, 0.006),
            (0.285, 0.078, 0.086, 0.008),
        ]
        head_parts.append(create_lofted_mesh(bpy, f"{name}_turban", turban_rings, turban_mat, segments=26, subsurf=1))
        if headwear == "jeweled_turban" or "quli" in name:
            ruby = material(bpy, f"{name}_sarpech_ruby", (0.65, 0.04, 0.04), roughness=0.12, kind="metal")
            head_parts.append(_ellipsoid(bpy, f"{name}_sarpech_mount", (0.0, -0.124, 0.228), (0.022, 0.010, 0.036), trim, 12, 8))
            head_parts.append(_ellipsoid(bpy, f"{name}_sarpech_ruby", (0.0, -0.132, 0.228), (0.013, 0.008, 0.020), ruby, 12, 8))
    elif headwear in ("wide_brim_hat", "tricorn_hat") or european:
        hat_col = FABRIC_COLORS.get(outfit.get("hat"), (0.03, 0.03, 0.038))
        hat_mat = material(bpy, f"{name}_hat_felt", hat_col, roughness=0.82, kind="cloth")
        brim_rings = [
            (0.185, 0.095, 0.105, 0.005),
            (0.195, 0.205, 0.215, 0.005),
            (0.206, 0.205, 0.215, 0.005),
            (0.208, 0.095, 0.105, 0.005),
        ]
        head_parts.append(create_lofted_mesh(bpy, f"{name}_hat_brim", brim_rings, hat_mat, segments=28, subsurf=1))
        crown_rings = [
            (0.198, 0.094, 0.104, 0.004),
            (0.265, 0.086, 0.095, 0.004),
            (0.305, 0.072, 0.080, 0.004),
        ]
        head_parts.append(create_lofted_mesh(bpy, f"{name}_hat_crown", crown_rings, hat_mat, segments=22, subsurf=1))
        if headwear == "tricorn_hat":
            for side in (-1, 1):
                flap = _ellipsoid(bpy, f"{name}_tricorn_flap_{side}", (side * 0.12, -0.02, 0.24), (0.065, 0.095, 0.038), hat_mat, 14, 10)
                flap.rotation_euler = (0.0, side * 0.65, side * 0.25)
                head_parts.append(flap)

    for hp in head_parts:
        hp.parent = head_root

    # Mughal guard spear
    if is_guard:
        spear_wood = material(bpy, f"{name}_spear_shaft", (0.24, 0.13, 0.06), roughness=0.62, kind="wood")
        spear_steel = material(bpy, f"{name}_spear_steel", (0.58, 0.60, 0.64), roughness=0.25, kind="metal")
        parts.append(create_curved_tube(bpy, f"{name}_spear", [(0.34, -0.08, 0.02), (0.34, -0.08, 2.25)], [0.017, 0.015], spear_wood, 12, subsurf=0))
        parts.append(create_lofted_mesh(bpy, f"{name}_spear_head", [(2.24, 0.016, 0.010, -0.08), (2.34, 0.032, 0.012, -0.08), (2.52, 0.003, 0.003, -0.08)], spear_steel, segments=10, location=(0.34, 0, 0), subsurf=0))

    for obj in parts:
        if obj.parent is None:
            obj.parent = root

    # Scale to exact target height
    scale_val = target_height / 1.84
    root.scale = (scale_val, scale_val, scale_val)

    # Orient toward dialogue partner / focal point (character front is -Y)
    if facing_target is not None:
        direction = Vector(facing_target) - Vector(location)
        direction.z = 0
        if direction.length > 0.05:
            root.rotation_euler.z = math.atan2(direction.y, direction.x) + pi * 0.5

    # Subtle breathing & speaking animation keyframes
    scene_end = max(24, getattr(bpy.context.scene, "frame_end", 240))
    breath_step = max(12, int(fps * 2.2))
    for frame in range(1, scene_end + 1, breath_step):
        phase = ((frame // breath_step) % 2)
        root.scale.z = scale_val * (1.008 if phase else 0.996)
        root.keyframe_insert(data_path="scale", index=2, frame=frame)
        head_root.rotation_euler.x = radians(2.5 if phase else -1.5)
        head_root.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)

    for start_s in (dialogue_times or []):
        f0 = max(1, int(round(start_s * fps)))
        for k, (rx, rz) in enumerate([(0.0, 0.0), (5.5, 4.0), (-3.0, -4.5), (4.0, 2.0), (0.0, 0.0)]):
            head_root.rotation_euler.x = radians(rx)
            head_root.rotation_euler.z = radians(rz)
            head_root.keyframe_insert(data_path="rotation_euler", frame=f0 + k * max(4, int(fps * 0.55)))

    root["body_height_m"] = target_height
    root["attire_style"] = "mughal_jama" if mughal else "european_coat" if european else "bengali_dhoti_chadar"
    root["profile_height_m"] = target_height
    return root
