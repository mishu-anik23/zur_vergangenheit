def build(bpy, scene_cfg):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,2))
    room=bpy.context.object; room.name="TreasuryRoomShell"
    room.scale=(8,5,2)
    for i in range(2):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-3+i*6,-1,0.8))
        chest=bpy.context.object; chest.name=f"IronChest_{i}"; chest.scale=(1.2,0.8,0.8)
    anchors={"char_agent_pos":(-2,-1,0),"char_official_pos":(2,-1,0),"ledger_pos":(0,-1,1),"iron_chest_pos":(3,-1,0)}
    return {"anchors":anchors,"cameras":{},"lights":[],"ground_y":0}
