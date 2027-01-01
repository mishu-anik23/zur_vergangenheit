from scene_utils import apply_material, material, setup_lighting


def build(bpy, scene_cfg):
    room_mat=material(bpy,"Treasury stone",(0.21,0.18,0.14))
    iron_mat=material(bpy,"Iron chest",(0.055,0.065,0.075),0.35)
    floor_mat=material(bpy,"Treasury floor",(0.30,0.22,0.12))
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0,0,-0.05))
    apply_material(bpy.context.object,floor_mat).name="TreasuryFloor"
    for x in (-5.0,5.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x,1.5,2.5))
        wall=apply_material(bpy.context.object,room_mat)
        wall.name="TreasurySideWall"
        wall.scale=(0.25,12,5)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,7.5,2.5))
    wall=apply_material(bpy.context.object,room_mat)
    wall.name="TreasuryRearWall"
    wall.scale=(10,0.25,5)
    for i in range(2):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-3+i*6,-1,0.8))
        chest=apply_material(bpy.context.object,iron_mat)
        chest.name=f"IronChest_{i}"
        chest.scale=(1.2,0.8,0.8)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,-2,0.8))
    ledger=apply_material(bpy.context.object,material(bpy,"Ledger leather",(0.27,0.08,0.035)))
    ledger.name="LedgerBook"
    ledger.scale=(1.4,0.9,0.18)
    gold=material(bpy,"Aged brass",(0.50,0.34,0.10),0.38)
    for chest_x in (-3,3):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(chest_x,-1,1.22))
        lock=apply_material(bpy.context.object,gold)
        lock.name="Chest brass lock"
        lock.scale=(0.20,0.10,0.25)
    bpy.ops.object.light_add(type="POINT",location=(0,-0.5,3.6))
    candle_light=bpy.context.object
    candle_light.name="Treasury candle glow"
    candle_light.data.energy=220
    candle_light.data.color=(1.0,0.48,0.18)
    candle_light.data.shadow_soft_size=1.1
    setup_lighting(bpy,scene_cfg.get("lighting",{}).get("preset","night_candle"))
    anchors={"char_agent_pos":(-2,-1,0),"char_official_pos":(2,-1,0),"ledger_pos":(0,-1,1),"iron_chest_pos":(3,-1,0)}
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":0}
