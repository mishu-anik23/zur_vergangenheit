"""Cinematic camera rigs with prop/character targeting, animated dolly/pan motion, and DoF."""
from __future__ import annotations

from mathutils import Vector


def create_cameras(bpy, shots, scene, duration_s, actor_targets=None, prop_targets=None):
    cameras = []
    elapsed = 0.0
    actor_targets = actor_targets or {}
    prop_targets = prop_targets or {}
    fps = max(1, int(scene.render.fps))

    for shot in shots:
        shot_type = shot["type"]
        target_name = shot.get("target", "env")
        target = Vector((0.0, 0.0, 1.15))

        if target_name in prop_targets:
            target = Vector(prop_targets[target_name])
        elif target_name in actor_targets:
            target = Vector(actor_targets[target_name]) + Vector((0.0, 0.0, 1.42))
        elif target_name != "env":
            normalized = target_name.lower()
            matching = next(
                (pos for name, pos in actor_targets.items() if name.lower() in normalized or normalized in name.lower()),
                None,
            )
            if matching is not None:
                target = Vector(matching) + Vector((0.0, 0.0, 1.42))

        is_prop = target_name in prop_targets
        if is_prop and shot_type == "close":
            start_loc = target + Vector((0.35, -1.25, 0.45))
            end_loc = target + Vector((0.15, -1.00, 0.38))
            lens = 75
        elif shot_type == "wide":
            start_loc = target + Vector((-1.2, -11.5, 3.8))
            end_loc = target + Vector((0.6, -10.8, 3.6))
            lens = 32
        elif shot_type == "wide_slow_push":
            start_loc = target + Vector((0.0, -13.5, 4.4))
            end_loc = target + Vector((0.0, -9.8, 3.2))
            lens = 35
        elif shot_type == "over_shoulder":
            start_loc = target + Vector((1.8, -4.4, 0.35))
            end_loc = target + Vector((1.4, -3.9, 0.30))
            lens = 50
        elif shot_type == "low_angle":
            start_loc = target + Vector((0.7, -3.6, -0.55))
            end_loc = target + Vector((0.4, -3.1, -0.45))
            lens = 55
        elif shot_type == "close":
            start_loc = target + Vector((0.55, -2.25, 0.08))
            end_loc = target + Vector((0.35, -1.95, 0.06))
            lens = 85
        elif shot_type == "title_card":
            start_loc = target + Vector((0.0, -10.0, 3.2))
            end_loc = target + Vector((0.0, -9.2, 3.0))
            lens = 35
        else:
            start_loc = target + Vector((-0.6, -5.2, 0.65))
            end_loc = target + Vector((0.3, -4.6, 0.58))
            lens = 50

        bpy.ops.object.camera_add(location=start_loc)
        cam = bpy.context.object
        cam.name = f"CAM_{shot['id']}"
        cam.data.lens = lens
        cam.data.sensor_width = 36.0
        cam.data.clip_start = 0.05
        cam.data.clip_end = 400.0

        # Subtle cinema depth of field on medium/close shots
        cam.data.dof.use_dof = shot_type in ("close", "medium", "over_shoulder", "low_angle")
        cam.data.dof.focus_distance = max(0.6, (target - start_loc).length)
        cam.data.dof.aperture_fstop = 2.8 if shot_type == "close" else 4.5

        f_start = max(1, int(round(elapsed * fps)) + 1)
        f_end = max(f_start + 1, int(round((elapsed + float(shot["duration_s"])) * fps)))

        cam.location = start_loc
        cam.rotation_euler = (target - start_loc).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f_start)
        cam.keyframe_insert(data_path="rotation_euler", frame=f_start)

        cam.location = end_loc
        cam.rotation_euler = (target - end_loc).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f_end)
        cam.keyframe_insert(data_path="rotation_euler", frame=f_end)

        cam["shot_start_s"] = elapsed
        cam["shot_duration_s"] = float(shot["duration_s"])
        cameras.append(cam)
        elapsed += float(shot["duration_s"])

    if cameras:
        scene.camera = cameras[0]
        scene.frame_start = 1
        scene.frame_end = max(1, int(round(duration_s * fps)))
    return cameras
