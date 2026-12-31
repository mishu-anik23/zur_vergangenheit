from math import radians

from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    ground_mat=material(bpy,"Hooghly riverbank",(0.31,0.25,0.16))
    river_mat=material(bpy,"Hooghly water",(0.08,0.22,0.30),0.35)
    wood_mat=material(bpy,"Weathered timber",(0.28,0.15,0.07))
    thatch_mat=material(bpy,"Thatch",(0.48,0.35,0.18))
    bpy.ops.mesh.primitive_plane_add(size=34, location=(0,0,-0.05))
    apply_material(bpy.context.object,ground_mat).name="HooghlyRiverbank"
    bpy.ops.mesh.primitive_plane_add(size=34, location=(0,10,-0.08))
    bpy.context.object.rotation_euler[0]=0
    apply_material(bpy.context.object,river_mat).name="HooghlyRiver"
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-2,2,1.1))
    hut=apply_material(bpy.context.object,wood_mat)
    hut.name="BambooFactory"
    hut.scale=(4,2.4,2.2)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.8, radius2=0, depth=1.2, location=(-2,2,2.8), rotation=(0,0,radians(45)))
    apply_material(bpy.context.object,thatch_mat).name="FactoryThatchRoof"
    anchors = {"char_job_pos":(-1.5,0,0), "char_merchant_pos":(1.5,0,0), "char_officer_pos":(3.0,0,0), "crowd_area":(0,-4,0)}
    bpy.ops.mesh.primitive_cube_add(size=1, location=(5,-1,0.35))
    dock=apply_material(bpy.context.object,wood_mat)
    dock.name="WoodenGhat"
    dock.scale=(5,0.7,0.2)
    for i, y in enumerate((-3,-2,-1)):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.25, radius2=0.08, depth=3, location=(-8+i*2,y,1.45))
        apply_material(bpy.context.object,wood_mat).name=f"PalmTree_{i}"
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","dawn_misty"))
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
