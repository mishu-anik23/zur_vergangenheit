def create_cameras(bpy, shots, scene, duration_s):
    cameras=[]
    start=0
    for shot in shots:
        bpy.ops.object.camera_add(location=(0,-8,2))
        cam=bpy.context.object
        cam.name=f"CAM_{shot['id']}"
        cam.data.lens={"close":85,"medium":50,"over_shoulder":50}.get(shot["type"],35)
        cam.data.dof.use_dof=shot["type"] in ("close","medium","over_shoulder")
        cam["shot_start_s"]=start
        cam["shot_duration_s"]=float(shot["duration_s"])
        cameras.append(cam)
        start += float(shot["duration_s"])
    if cameras:
        scene.camera=cameras[0]
        scene.frame_start=1
        scene.frame_end=max(1,int(duration_s*24))
    return cameras
