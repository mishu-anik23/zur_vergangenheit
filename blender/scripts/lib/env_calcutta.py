from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    mud_mat=material(bpy,"Calcutta monsoon mud",(0.24,0.19,0.13))
    bamboo_mat=material(bpy,"Bamboo",(0.25,0.34,0.13))
    thatch_mat=material(bpy,"Village thatch",(0.47,0.34,0.16))
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,20,-0.05))
    apply_material(bpy.context.object,mud_mat).name="CalcuttaMud"
    anchors={"char_job_pos":(-2,0,0),"char_jomidar_pos":(2,0,0),"village_crowd":(0,-5,0)}
    for i in range(8):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=3, location=(-7+i*2,-2+i%2,1.45))
        apply_material(bpy.context.object,bamboo_mat).name=f"BambooStake_{i}"
    for i,x in enumerate((-5,1,6)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x,3,0.9))
        hut=apply_material(bpy.context.object,bamboo_mat)
        hut.name=f"VillageHut_{i}"
        hut.scale=(3,2,1.8)
        bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=2.2,radius2=0,depth=1,location=(x,3,2.3),rotation=(0,0,0.785))
        apply_material(bpy.context.object,thatch_mat).name=f"VillageHutRoof_{i}"
    river_mat=material(bpy,"Monsoon river",(0.08,0.18,0.23),0.42)
    bpy.ops.mesh.primitive_plane_add(size=50,location=(0,-25,-0.08))
    apply_material(bpy.context.object,river_mat).name="Calcutta river"
    boat_mat=material(bpy,"Calcutta boat timber",(0.17,0.085,0.04))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1,location=(-4,-4,0.14))
    boat=apply_material(bpy.context.object,boat_mat)
    boat.name="Sutanuti river boat"
    boat.scale=(1.8,0.45,0.25)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=0.04,depth=2.8,location=(-4,-4,1.6))
    apply_material(bpy.context.object,boat_mat).name="River boat mast"
    sail_mesh=bpy.data.meshes.new("Small boat sail mesh")
    sail_mesh.from_pydata([(-4,-4.06,0.35),(-4,-4.06,2.9),(-2.85,-4.06,0.4)],[],[(0,2,1)])
    sail=bpy.data.objects.new("Small boat sail",sail_mesh)
    bpy.context.collection.objects.link(sail)
    sail.data.materials.append(material(bpy,"Monsoon sail canvas",(0.67,0.60,0.44)))
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","overcast_monsoon"))
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
