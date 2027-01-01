from math import radians

from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    ground_mat=material(bpy,"Hooghly riverbank",(0.31,0.25,0.16))
    river_mat=material(bpy,"Hooghly water",(0.08,0.22,0.30),0.35)
    wood_mat=material(bpy,"Weathered timber",(0.28,0.15,0.07))
    thatch_mat=material(bpy,"Thatch",(0.48,0.35,0.18))
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0,25,-0.05))
    apply_material(bpy.context.object,ground_mat).name="HooghlyRiverbank"
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0,-25,-0.09))
    apply_material(bpy.context.object,river_mat).name="HooghlyRiver"
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-2,2,1.1))
    hut=apply_material(bpy.context.object,wood_mat)
    hut.name="BambooFactory"
    hut.scale=(4,2.4,2.2)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.8, radius2=0, depth=1.2, location=(-2,2,2.8), rotation=(0,0,radians(45)))
    apply_material(bpy.context.object,thatch_mat).name="FactoryThatchRoof"
    anchors = {"char_job_pos":(-1.5,0,0), "char_merchant_pos":(1.5,0,0), "char_officer_pos":(3.0,0,0), "crowd_area":(0,-4,0)}
    bpy.ops.mesh.primitive_cube_add(size=1, location=(5,0,0.35))
    dock=apply_material(bpy.context.object,wood_mat)
    dock.name="WoodenGhat"
    dock.scale=(5,0.7,0.2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(-4,-3,0.10))
    boat=apply_material(bpy.context.object,material(bpy,"Cargo boat timber",(0.20,0.095,0.035)))
    boat.name="HooghlyCargoBoat"
    boat.scale=(1.5,0.38,0.20)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-4,-3,0.27))
    deck=apply_material(bpy.context.object,wood_mat)
    deck.name="CargoBoatDeck"
    deck.scale=(1.1,0.28,0.06)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=0.035,depth=2.1,location=(-4,-3,1.35))
    apply_material(bpy.context.object,wood_mat).name="CargoBoatMast"
    sail_mesh=bpy.data.meshes.new("CargoSailMesh")
    sail_mesh.from_pydata([(-4.02,-3.06,0.30),(-4.02,-3.06,2.25),(-3.15,-3.06,0.38)],[],[(0,2,1)])
    sail=bpy.data.objects.new("CargoBoatSail",sail_mesh)
    bpy.context.collection.objects.link(sail)
    sail.data.materials.append(material(bpy,"Natural canvas",(0.72,0.64,0.46)))
    sail_mesh.materials[0].diffuse_color=(0.72,0.64,0.46,1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=(-4.25,-3,0.35))
    sack=apply_material(bpy.context.object,material(bpy,"Jute cargo",(0.45,0.31,0.13)))
    sack.name="BoatCargoSack"
    sack.scale=(0.22,0.18,0.28)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=(-3.7,-3,0.35))
    sack=apply_material(bpy.context.object,material(bpy,"Jute cargo second sack",(0.38,0.25,0.10)))
    sack.name="BoatCargoSackSecond"
    sack.scale=(0.20,0.17,0.24)
    if scene_cfg.get("scene_id") == "s06_two_boats":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,radius=1,location=(3.7,-5,0.10))
        second_boat=apply_material(bpy.context.object,material(bpy,"Second boat timber",(0.24,0.12,0.055)))
        second_boat.name="HooghlySecondBoat"
        second_boat.scale=(1.3,0.34,0.18)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=0.03,depth=1.8,location=(3.7,-5,1.0))
        apply_material(bpy.context.object,wood_mat).name="SecondBoatMast"
        second_sail_mesh=bpy.data.meshes.new("SecondBoatSailMesh")
        second_sail_mesh.from_pydata([(3.72,-5.06,0.3),(3.72,-5.06,1.8),(4.5,-5.06,0.35)],[],[(0,2,1)])
        second_sail=bpy.data.objects.new("SecondBoatSail",second_sail_mesh)
        bpy.context.collection.objects.link(second_sail)
        second_sail.data.materials.append(material(bpy,"Second boat canvas",(0.62,0.57,0.43)))
        second_sail_mesh.materials[0].diffuse_color=(0.62,0.57,0.43,1)
    for i, y in enumerate((0,1,2)):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.25, radius2=0.08, depth=3, location=(-8+i*2,y,1.45))
        apply_material(bpy.context.object,wood_mat).name=f"PalmTree_{i}"
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","dawn_misty"))
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":-0.05}
