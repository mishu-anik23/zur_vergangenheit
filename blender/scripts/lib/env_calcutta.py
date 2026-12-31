from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    mud_mat=material(bpy,"Calcutta monsoon mud",(0.24,0.19,0.13))
    bamboo_mat=material(bpy,"Bamboo",(0.25,0.34,0.13))
    thatch_mat=material(bpy,"Village thatch",(0.47,0.34,0.16))
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,0,-0.05))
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
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","overcast_monsoon"))
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
