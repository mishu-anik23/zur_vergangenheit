from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    floor_mat=material(bpy,"Darbar red carpet",(0.42,0.055,0.035))
    wall_mat=material(bpy,"Darbar plaster",(0.69,0.56,0.37))
    pillar_mat=material(bpy,"Darbar carved wood",(0.30,0.17,0.075))
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0,0,-0.05))
    apply_material(bpy.context.object,floor_mat).name="DarbarFloor"
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,4,2.5))
    wall=apply_material(bpy.context.object,wall_mat)
    wall.name="DarbarRearWall"
    wall.scale=(14,0.4,5)
    for x in (-5,5):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.25, depth=5, location=(x,0,2.5))
        apply_material(bpy.context.object,pillar_mat).name="DarbarPillar"
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,2,0.45))
    dais=apply_material(bpy.context.object,pillar_mat)
    dais.name="NawabDais"
    dais.scale=(3.4,1.5,0.9)
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","day_clear"))
    anchors={"char_nawab_pos":(0,2,0),"char_agent_pos":(-3,-2,0),"court_attendants":(0,-5,0)}
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
