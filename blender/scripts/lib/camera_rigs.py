from math import radians

from mathutils import Vector


def create_cameras(bpy, shots, scene, duration_s):
    cameras=[]
    elapsed=0.0
    for shot in shots:
        shot_type=shot["type"]
        target_name=shot.get("target","env")
        target=Vector((0.0,0.0,1.0))
        if target_name not in ("env","coin_bag","dastak_document","ledger_book","iron_chest","candle"):
            target=Vector((0.0,0.0,1.3))
        if shot_type=="wide":
            location=Vector((0.0,-13.0,6.0))
        elif shot_type=="wide_slow_push":
            location=Vector((0.0,-15.0,7.0))
        elif shot_type=="over_shoulder":
            location=Vector((4.0,-8.0,3.0))
        elif shot_type in ("close","low_angle"):
            location=Vector((2.2,-5.0,2.1 if shot_type=="close" else 0.8))
        elif shot_type=="title_card":
            location=Vector((0.0,-12.0,4.0))
        else:
            location=Vector((0.0,-9.0,3.0))
        bpy.ops.object.camera_add(location=location)
        cam=bpy.context.object
        cam.name=f"CAM_{shot['id']}"
        cam.data.lens={"close":70,"medium":50,"over_shoulder":50}.get(shot_type,35)
        cam.data.dof.use_dof=False
        cam.rotation_euler=(target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
        cam["shot_start_s"]=elapsed
        cam["shot_duration_s"]=float(shot["duration_s"])
        cameras.append(cam)
        elapsed += float(shot["duration_s"])
    if cameras:
        scene.camera=cameras[0]
        scene.frame_start=1
        scene.frame_end=max(1,int(duration_s*scene.render.fps))
    return cameras
