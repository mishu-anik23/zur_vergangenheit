def build(bpy, scene_cfg):
    scene = bpy.context.scene
    scene.world.color = (0.08, 0.12, 0.16)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.05))
    ground = bpy.context.object; ground.name = "HooghlyRiverGround"
    anchors = {"char_job_pos":(-1.5,0,0), "char_merchant_pos":(1.5,0,0), "char_officer_pos":(3.0,0,0), "crowd_area":(0,-4,0)}
    for i, y in enumerate((-3,-2,-1)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-8+i*2,y,1))
        obj=bpy.context.object; obj.name=f"BambooStake_{i}"; obj.scale=(0.08,0.08,1)
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
