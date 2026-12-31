from math import radians


def material(bpy, name, color, roughness=0.85):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.0)
    mat.use_nodes=True
    principled=mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value=(*color,1.0)
    principled.inputs["Roughness"].default_value=roughness
    return mat


def apply_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def setup_lighting(bpy, preset="day"):
    scene=bpy.context.scene
    if scene.world is None:
        scene.world=bpy.data.worlds.new("Historical Scene World")
    scene.world.use_nodes=True
    world_bg=scene.world.node_tree.nodes.get("Background")
    world_bg.inputs["Color"].default_value=(0.18,0.20,0.24,1.0)
    world_bg.inputs["Strength"].default_value=0.55

    color,energy={
        "night_candle":((1.0,0.48,0.18),900),
        "dawn_misty":((1.0,0.72,0.46),1500),
        "day_clear":((1.0,0.88,0.68),2200),
        "overcast_monsoon":((0.63,0.76,1.0),1300),
    }.get(preset,((1.0,0.82,0.62),1800))
    bpy.ops.object.light_add(type="AREA", location=(0,-6,10))
    light=bpy.context.object
    light.name="SceneKeyLight"
    light.data.energy=energy
    light.data.color=color
    light.data.shape="DISK"
    light.data.size=9
    light.rotation_euler=(radians(25),0,0)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="Medium High Contrast"
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1


def add_humanoid(bpy, name, location, color):
    x,y,z=location
    body_mat=material(bpy,f"{name}_cloth",color)
    skin_mat=material(bpy,f"{name}_skin",(0.55,0.32,0.20))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.28, depth=1.05, location=(x,y,z+0.75))
    body=apply_material(bpy.context.object,body_mat)
    body.name=f"CHAR_{name}_body"
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.23, location=(x,y,z+1.42))
    head=apply_material(bpy.context.object,skin_mat)
    head.name=f"CHAR_{name}_head"
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=0.70, location=(x-0.36,y,z+0.70), rotation=(0,0,-0.28))
    apply_material(bpy.context.object,body_mat).name=f"CHAR_{name}_arm_l"
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=0.70, location=(x+0.36,y,z+0.70), rotation=(0,0,0.28))
    apply_material(bpy.context.object,body_mat).name=f"CHAR_{name}_arm_r"
    return body
