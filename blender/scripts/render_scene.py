import argparse
import subprocess
from pathlib import Path


def parse_args():
    parser=argparse.ArgumentParser()
    parser.add_argument("--blend",required=True)
    parser.add_argument("--resolution",default="1920x1080")
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--start",type=int,default=1)
    parser.add_argument("--end",type=int,required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--engine",default="BLENDER_EEVEE_NEXT")
    return parser.parse_args()


def main():
    args=parse_args()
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
        output=Path(args.output)
        output.parent.mkdir(parents=True,exist_ok=True)
        bpy.context.scene.render.filepath=str(output.parent/"frames"/"####.png")
        bpy.ops.render.render(animation=True)
    except Exception as exc:
        raise RuntimeError(f"Blender render failed: {exc}")

if __name__=="__main__":
    main()
