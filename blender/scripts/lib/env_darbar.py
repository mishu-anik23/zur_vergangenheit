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
    gold=material(bpy,"Court gilding",(0.62,0.41,0.12),0.48)
    for x in (-5,5):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,3.72,2.4))
        panel=apply_material(bpy.context.object,gold)
        panel.name="Persian calligraphy panel"
        panel.scale=(1.1,0.08,1.6)
        for z in (1.8,2.15,2.5,2.85):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=(x,3.62,z))
            ornament=apply_material(bpy.context.object,material(bpy,f"Court calligraphy ornament {x}-{z}",(0.22,0.12,0.055)))
            ornament.name="Calligraphy ornament"
            ornament.scale=(0.26,0.04,0.035)
    for x in (-3.5,3.5):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=0.07,depth=1.2,location=(x,-2,0.75))
        stand=apply_material(bpy.context.object,gold)
        stand.name="Court candle stand"
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=0.14,location=(x,-2,1.45))
        flame=apply_material(bpy.context.object,material(bpy,f"Court lamp flame {x}",(1.0,0.45,0.08)))
        flame.name="Court lamp"
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","day_clear"))
    anchors={"char_nawab_pos":(0,2,0),"char_agent_pos":(-3,-2,0),"court_attendants":(0,-5,0)}
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
