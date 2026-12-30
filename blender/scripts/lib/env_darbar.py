def build(bpy, scene_cfg):
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0,0,-0.05))
    ground=bpy.context.object; ground.name="DarbarFloor"
    for x in (-5,5):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.25, depth=5, location=(x,0,2.5))
        bpy.context.object.name="DarbarPillar"
    anchors={"char_nawab_pos":(0,2,0),"char_agent_pos":(-3,-2,0),"court_attendants":(0,-5,0)}
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
