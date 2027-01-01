"""Headless Blender scene renderer with automatic camera shot switching."""
import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend")
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--output", required=True)
    parser.add_argument("--engine", default="BLENDER_EEVEE")
    script_args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(script_args)

    try:
        import bpy

        width, height = map(int, args.resolution.split("x"))
        scene = bpy.context.scene
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.resolution_percentage = 100
        scene.render.engine = args.engine
        scene.render.image_settings.file_format = "PNG"
        scene.render.fps = args.fps
        scene.frame_start = args.start
        scene.frame_end = args.end
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = args.samples

        cameras = sorted(
            (obj for obj in scene.objects if obj.type == "CAMERA" and obj.name.startswith("CAM_")),
            key=lambda obj: obj.get("shot_start_s", 0.0),
        )

        def switch_camera(active_scene):
            seconds = (active_scene.frame_current - 1) / float(args.fps)
            selected = cameras[0] if cameras else None
            elapsed = 0.0
            for cam in cameras:
                duration = float(cam.get("shot_duration_s", 0.0))
                if elapsed <= seconds < elapsed + duration:
                    selected = cam
                    break
                elapsed += duration
            if selected is not None:
                active_scene.camera = selected

        if cameras:
            bpy.app.handlers.frame_change_pre.clear()
            bpy.app.handlers.frame_change_pre.append(switch_camera)
            switch_camera(scene)

        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        if args.start == args.end:
            scene.frame_set(args.start)
            scene.render.filepath = str(output)
            bpy.ops.render.render(write_still=True)
        else:
            scene.render.filepath = str(output.parent / "####.png")
            bpy.ops.render.render(animation=True)
    except Exception as exc:
        raise RuntimeError(f"Blender render failed: {exc}") from exc


if __name__ == "__main__":
    main()
