import argparse
import sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--blend")
    parser.add_argument("--resolution",default="1920x1080")
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--start",type=int,default=1)
    parser.add_argument("--end",type=int,required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--engine",default="BLENDER_EEVEE")
    script_args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    args=parser.parse_args(script_args)
    # This entrypoint is invoked through Blender --background --python.
    try:
        import bpy
        width,height=map(int,args.resolution.split("x"))
        bpy.context.scene.render.resolution_x=width
        bpy.context.scene.render.resolution_y=height
        bpy.context.scene.render.resolution_percentage=100
        bpy.context.scene.render.engine=args.engine
        bpy.context.scene.render.image_settings.file_format="PNG"
        bpy.context.scene.render.fps=args.fps
        bpy.context.scene.frame_start=args.start
        bpy.context.scene.frame_end=args.end
        cameras=sorted((obj for obj in bpy.context.scene.objects if obj.type=="CAMERA" and obj.name.startswith("CAM_")),key=lambda obj:obj.get("shot_start_s",0.0))
        def switch_camera(scene):
            seconds=(scene.frame_current-1)/args.fps
            selected=cameras[0] if cameras else None
            elapsed=0.0
            for cam in cameras:
                duration=float(cam.get("shot_duration_s",0.0))
                if elapsed <= seconds < elapsed+duration:
                    selected=cam
                    break
                elapsed+=duration
            if selected is not None:
                scene.camera=selected
        if cameras:
            bpy.app.handlers.frame_change_pre.clear()
            bpy.app.handlers.frame_change_pre.append(switch_camera)
        output=Path(args.output)
        output.parent.mkdir(parents=True,exist_ok=True)
        bpy.context.scene.render.filepath=str(output.parent/"####.png")
        bpy.ops.render.render(animation=True)
    except Exception as exc:
        raise RuntimeError(f"Blender render failed: {exc}")

if __name__=="__main__":
    main()
