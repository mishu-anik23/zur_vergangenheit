from math import radians

from mathutils import Vector


FABRIC_COLORS = {
    "wool_black": (0.055, 0.065, 0.085),
    "wool_dark": (0.12, 0.13, 0.16),
    "velvet_blue": (0.08, 0.13, 0.28),
    "wide_brim_felt_black": (0.035, 0.04, 0.055),
    "tricorn_brown": (0.20, 0.105, 0.05),
    "linen_white": (0.78, 0.73, 0.61),
    "leather_brown_dull": (0.19, 0.10, 0.055),
    "cotton_white": (0.82, 0.78, 0.65),
    "cotton_cream": (0.68, 0.54, 0.34),
    "cotton_plain": (0.44, 0.33, 0.22),
    "cotton_dark": (0.22, 0.17, 0.12),
    "silk_white_gold": (0.72, 0.61, 0.36),
    "silk_white": (0.78, 0.71, 0.54),
    "cotton_blue": (0.19, 0.27, 0.38),
}

SKIN_TONES = (
    (0.46, 0.25, 0.15),
    (0.56, 0.32, 0.20),
    (0.64, 0.39, 0.26),
    (0.38, 0.20, 0.13),
)

DEFAULT_PROFILES = {
    "job_charnock": {
        "height_m": 1.80, "build": 0.94, "skin_tone": "fair",
        "facial_hair": "short_beard", "headwear": "wide_brim_hat", "age": 0.68,
    },
    "company_agent": {
        "height_m": 1.72, "build": 1.08, "skin_tone": "fair",
        "facial_hair": "moustache", "headwear": "tricorn_hat", "age": 0.42,
    },
    "bengali_merchant": {
        "height_m": 1.67, "build": 1.12, "skin_tone": "medium",
        "facial_hair": "moustache", "headwear": "oiled_hair", "age": 0.60,
    },
    "jomidar_agent": {
        "height_m": 1.71, "build": 0.82, "skin_tone": "deep",
        "facial_hair": "thin_moustache", "headwear": "oiled_hair", "age": 0.48,
    },
    "murshid_quli_khan": {
        "height_m": 1.73, "build": 1.22, "skin_tone": "medium",
        "facial_hair": "full_beard", "headwear": "jeweled_turban", "age": 0.76,
    },
    "mughal_officer": {
        "height_m": 1.79, "build": 1.02, "skin_tone": "deep",
        "facial_hair": "full_beard", "headwear": "blue_turban", "age": 0.52,
    },
}

TONE_COLORS = {
    "fair": (0.66, 0.43, 0.30),
    "medium": (0.49, 0.29, 0.19),
    "deep": (0.36, 0.19, 0.12),
}


def material(bpy, name, color, roughness=0.85):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    principled = mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (*color, 1.0)
    principled.inputs["Roughness"].default_value = roughness
    if any(word in name.lower() for word in ("cloth", "shirt", "jama", "chadar", "dhoti", "turban")):
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        noise=nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=72
        noise.inputs["Detail"].default_value=2
        bump=nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=0.14
        bump.inputs["Distance"].default_value=0.018
        links.new(noise.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],principled.inputs["Normal"])
    return mat


def apply_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def setup_lighting(bpy, preset="day"):
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Historical Scene World")
    scene.world.use_nodes = True
    world_bg = scene.world.node_tree.nodes.get("Background")
    world_bg.inputs["Color"].default_value = (0.18, 0.20, 0.24, 1.0)
    world_bg.inputs["Strength"].default_value = 0.55

    color, energy = {
        "night_candle": ((1.0, 0.48, 0.18), 900),
        "dawn_misty": ((1.0, 0.72, 0.46), 1500),
        "day_clear": ((1.0, 0.88, 0.68), 2200),
        "overcast_monsoon": ((0.63, 0.76, 1.0), 1300),
    }.get(preset, ((1.0, 0.82, 0.62), 1800))
    bpy.ops.object.light_add(type="AREA", location=(0, -6, 10))
    light = bpy.context.object
    light.name = "SceneKeyLight"
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = 9
    light.rotation_euler = (radians(25), 0, 0)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1


def _ellipsoid(bpy, name, location, scale, mat, segments=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def _cylinder(bpy, name, location, radius, depth, mat, vertices=20, radius_top=None):
    if radius_top is None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=radius, depth=depth, location=location
        )
    else:
        bpy.ops.mesh.primitive_cone_add(
            vertices=vertices,
            radius1=radius,
            radius2=radius_top,
            depth=depth,
            location=location,
        )
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Soft cloth edges", "BEVEL")
    bevel.width = min(0.035, radius * 0.12)
    bevel.segments = 2
    obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def _limb(bpy, name, start, end, radius, mat):
    start_vec, end_vec = Vector(start), Vector(end)
    direction = end_vec - start_vec
    obj = _cylinder(
        bpy, name, (start_vec + end_vec) * 0.5, radius, direction.length, mat, 16
    )
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj


def _curve(bpy, name, points, bevel_depth, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coordinates in zip(spline.points, points):
        point.co = (*coordinates, 1)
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


def add_humanoid(bpy, name, location, color, appearance=None, profile=None):
    """Build a clothed, proportioned stand-in with facial features and distinct period dress."""
    appearance = appearance or {}
    profile = {**DEFAULT_PROFILES.get(name, {}), **(profile or {})}
    outfit = appearance.get("materials", {})
    style_hint = " ".join(
        [name, str(appearance.get("model", "")), *map(str, outfit.values())]
    ).lower()
    european = any(word in style_hint for word in ("european", "charnock", "wool", "tricorn"))
    mughal = any(word in style_hint for word in ("mughal", "jama", "turban", "nawab", "silk"))
    is_guard = "guard" in name or "officer" in name
    x, y, z = location
    fabric_color = _garment_color(appearance, color)
    skin_color = TONE_COLORS.get(
        profile.get("skin_tone"),
        SKIN_TONES[sum(ord(char) for char in name) % len(SKIN_TONES)],
    )
    build = float(profile.get("build", 1.0))
    body_width = 0.34 * build
    cloth = material(bpy, f"{name}_cloth", fabric_color)
    trim_color = (0.68, 0.48, 0.18) if mughal else (0.31, 0.20, 0.12)
    trim = material(bpy, f"{name}_trim", trim_color)
    skin = material(bpy, f"{name}_skin", skin_color)
    dark = material(bpy, f"{name}_hair", (0.055, 0.035, 0.025))
    eye = material(bpy, f"{name}_eyes", (0.045, 0.028, 0.018), 0.35)
    ivory = material(bpy, f"{name}_eye_whites", (0.78, 0.70, 0.56), 0.45)
    shoe = material(bpy, f"{name}_shoes", (0.095, 0.052, 0.031))

    root = bpy.data.objects.new(f"CHAR_{name}", None)
    bpy.context.collection.objects.link(root)
    root.location = location

    def pos(dx, dy, dz):
        return (x + dx, y + dy, z + dz)

    _ellipsoid(bpy, f"{name}_pelvis", pos(0, 0, 0.93), (0.30*build, 0.21, 0.22), cloth)
    _ellipsoid(bpy, f"{name}_torso", pos(0, 0, 1.32), (body_width, 0.23, 0.42), cloth)
    _cylinder(bpy, f"{name}_neck", pos(0, 0, 1.75), 0.105, 0.19, skin, 16)

    if european:
        # Split coat panels, white shirt front, waistcoat, cuffs, and buttons.
        _ellipsoid(bpy, f"{name}_shirt", pos(0, -0.205, 1.35), (body_width*0.49, 0.045, 0.31), material(bpy, f"{name}_shirt_cloth", FABRIC_COLORS.get(outfit.get("shirt"), (0.76, 0.72, 0.62))))
        for side in (-1, 1):
            panel = _ellipsoid(
                bpy, f"{name}_coat_panel_{side}", pos(side * 0.16, -0.19, 1.28),
                (0.13, 0.07, 0.39), cloth
            )
        for i in range(4):
            _ellipsoid(bpy, f"{name}_coat_button_{i}", pos(0.015, -0.266, 1.45 - i * 0.105), (0.025, 0.012, 0.025), trim, 12, 8)
        for side in (-1, 1):
            _limb(bpy, f"{name}_trouser_{side}", pos(side * 0.13, 0, 0.87), pos(side * 0.14, 0, 0.25), 0.12, cloth)
            _ellipsoid(bpy, f"{name}_boot_{side}", pos(side * 0.14, -0.07, 0.13), (0.14, 0.25, 0.11), shoe)
    else:
        # Wrapped dhoti silhouette over separate legs; the angled sash/chadar
        # distinguishes Bengali merchants from the longer Mughal jama.
        for side in (-1, 1):
            _limb(bpy, f"{name}_dhoti_leg_{side}", pos(side * 0.14, 0, 0.88), pos(side * 0.17, 0, 0.20), 0.13, cloth)
            _ellipsoid(bpy, f"{name}_sandal_{side}", pos(side * 0.17, -0.05, 0.10), (0.13, 0.22, 0.07), shoe)
        if mughal:
            robe = _cylinder(bpy, f"{name}_jama", pos(0, 0, 1.16), 0.49, 1.12, cloth, 24, 0.27)
            robe.scale.x = 0.82
            robe.scale.y = 0.68
            _curve(bpy, f"{name}_sash", [pos(-0.25,-0.22,1.63),pos(-0.10,-0.25,1.42),pos(0.08,-0.24,1.20),pos(0.28,-0.18,1.02)], 0.055, trim)
        else:
            _cylinder(bpy, f"{name}_dhoti_wrap", pos(0, 0, 0.67), 0.43, 0.52, cloth, 24, 0.30)
            _ellipsoid(bpy, f"{name}_bare_torso", pos(0, -0.01, 1.31), (body_width, 0.23, 0.39), skin)
            _ellipsoid(bpy, f"{name}_chadar", pos(-0.035,-0.245,1.34), (0.13,0.065,0.48), cloth).rotation_euler[1]=-0.48
            _curve(bpy, f"{name}_chadar_edge", [pos(-0.12,-0.304,1.63),pos(-0.04,-0.314,1.43),pos(0.04,-0.304,1.23),pos(0.16,-0.275,1.08)], 0.012, trim)

    # Articulated sleeves/arms, palms, and individually modelled fingers.
    for side in (-1, 1):
        shoulder = pos(side * 0.32, 0, 1.57)
        elbow = pos(side * 0.48, -0.015, 1.18)
        wrist = pos(side * 0.43, -0.08, 0.90)
        _limb(bpy, f"{name}_upper_arm_{side}", shoulder, elbow, 0.105, cloth)
        _ellipsoid(bpy, f"{name}_elbow_{side}", elbow, (0.11, 0.11, 0.11), cloth)
        _limb(bpy, f"{name}_forearm_{side}", elbow, wrist, 0.075, skin if not mughal else cloth)
        _ellipsoid(bpy, f"{name}_hand_{side}", pos(side * 0.43, -0.10, 0.82), (0.075, 0.055, 0.10), skin)
        for finger in range(3):
            fx = side * (0.39 + finger * 0.035)
            _limb(bpy, f"{name}_finger_{side}_{finger}", pos(fx,-0.105,0.78), pos(fx,-0.11,0.72), 0.018, skin)

    # Head, ears, eyes, brows, nose and mouth are separate, readable forms.
    _ellipsoid(bpy, f"{name}_head", pos(0, 0, 2.00), (0.18*min(build,1.12), 0.16, 0.17), skin)
    for side in (-1, 1):
        _ellipsoid(bpy, f"{name}_ear_{side}", pos(side * 0.18, -0.005, 2.00), (0.04, 0.045, 0.06), skin, 16, 10)
        _ellipsoid(bpy, f"{name}_eye_white_{side}", pos(side * 0.067, -0.148, 2.02), (0.038, 0.019, 0.023), ivory, 16, 10)
        _ellipsoid(bpy, f"{name}_pupil_{side}", pos(side * 0.067, -0.166, 2.02), (0.016, 0.009, 0.019), eye, 12, 8)
        _curve(bpy, f"{name}_eyebrow_{side}", [pos(side*0.12,-0.15,2.07),pos(side*0.067,-0.17,2.08),pos(side*0.02,-0.15,2.07)], 0.014, dark)
    _ellipsoid(bpy, f"{name}_nose", pos(0, -0.17, 1.985), (0.035, 0.05, 0.06), skin, 16, 10)
    _curve(bpy, f"{name}_mouth", [pos(-0.045,-0.148,1.94),pos(0,-0.17,1.93),pos(0.045,-0.148,1.94)], 0.009, dark)
    headwear = profile.get("headwear", "none")
    _ellipsoid(bpy, f"{name}_hair", pos(0, 0.02, 2.14), (0.18, 0.15, 0.065), dark)

    if headwear in ("jeweled_turban", "blue_turban") or mughal:
        _ellipsoid(bpy, f"{name}_turban_base", pos(0, 0.005, 2.18), (0.23, 0.18, 0.09), trim)
        for band in range(3):
            _ellipsoid(bpy, f"{name}_turban_fold_{band}", pos(0, -0.015, 2.15 + band * 0.035), (0.23 - band*0.018, 0.18 - band*0.012, 0.035), cloth)
        if headwear == "jeweled_turban" or "quli" in name:
            _ellipsoid(bpy, f"{name}_turban_jewel", pos(0, -0.19, 2.19), (0.035, 0.02, 0.045), material(bpy, f"{name}_jewel", (0.45,0.055,0.035)), 16, 10)
    elif headwear in ("wide_brim_hat", "tricorn_hat") or european:
        _ellipsoid(bpy,f"{name}_hat_brim",pos(0,0,2.18),(0.28,0.22,0.035),dark)
        _ellipsoid(bpy, f"{name}_hat_crown", pos(0,0,2.25), (0.15,0.14,0.09), dark)
        _ellipsoid(bpy, f"{name}_hat_band", pos(0,-0.01,2.23), (0.155,0.145,0.025), trim)
        if headwear == "tricorn_hat":
            for side in (-1,1):
                brim_tip=_ellipsoid(bpy,f"{name}_tricorn_tip_{side}",pos(side*0.20,0.015,2.23),(0.11,0.09,0.05),dark)
                brim_tip.rotation_euler[1]=side*0.45
    elif headwear == "oiled_hair":
        _ellipsoid(bpy, f"{name}_side_part", pos(-0.08,-0.12,2.16), (0.10,0.07,0.035), dark)

    facial_hair=profile.get("facial_hair","none")
    beard = material(bpy, f"{name}_beard", (0.13,0.085,0.055))
    if facial_hair in ("short_beard","full_beard"):
        beard_height=0.12 if facial_hair=="full_beard" else 0.09
        _ellipsoid(bpy, f"{name}_beard", pos(0,-0.13,1.84), (0.12,0.065,beard_height), beard)
    if facial_hair in ("moustache","thin_moustache","short_beard","full_beard"):
        mustache_width=0.14 if facial_hair=="full_beard" else 0.11
        _ellipsoid(bpy, f"{name}_mustache", pos(0,-0.151,1.93), (mustache_width*0.8,0.028,0.03), beard)
    if float(profile.get("age",0)) > 0.65:
        wrinkle=material(bpy,f"{name}_wrinkles",(0.31,0.17,0.12))
        for side in (-1,1):
            _curve(bpy,f"{name}_eye_wrinkle_{side}",[pos(side*0.105,-0.153,1.99),pos(side*0.135,-0.145,1.985)],0.006,wrinkle)

    if is_guard:
        _limb(bpy, f"{name}_spear", pos(0.68,0,0.15), pos(0.68,0,2.6), 0.025, trim)
        _cylinder(bpy, f"{name}_spear_head", pos(0.68,0,2.68), 0.07, 0.28, trim, 8, 0.0)

    for obj in list(bpy.context.scene.objects):
        if obj.name != root.name and obj.name.startswith(f"{name}_"):
            obj.parent = root
            obj.matrix_parent_inverse = root.matrix_world.inverted()
    root["body_height_m"] = 2.45 if mughal else 2.40
    root["attire_style"] = "mughal_jama" if mughal else "european_coat" if european else "bengali_dhoti_chadar"
    root["profile_height_m"] = float(profile.get("height_m",1.70))
    root.scale.z = float(profile.get("height_m",1.70)) / 2.40
    return root
