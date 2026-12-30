def build(bpy, scene_cfg):
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,0,-0.05))
    ground=bpy.context.object; ground.name="CalcuttaMud"
    anchors={"char_job_pos":(-2,0,0),"char_jomidar_pos":(2,0,0),"village_crowd":(0,-5,0)}
    for i in range(8):
        bpy.ops.mesh.primitive_cube_add(size=0.6, location=(-7+i*2,-2+i%2,0.5))
        stake=bpy.context.object; stake.name=f"BambooStake_{i}"; stake.scale=(0.08,0.08,1)
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
