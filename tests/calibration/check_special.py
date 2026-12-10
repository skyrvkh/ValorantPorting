"""Check the melee and gun-buddy attachment scenes."""

import importlib.util
import json
import os
import sys

import bpy
from mathutils import Vector


def load_repo_addon():
    package = r"F:\ValorantPorting\ValorantPortingBlender"
    spec = importlib.util.spec_from_file_location("vp_repo", package + r"\__init__.py",
                                                  submodule_search_locations=[package])
    module = importlib.util.module_from_spec(spec)
    sys.modules["vp_repo"] = module
    spec.loader.exec_module(module)
    return module


vp = load_repo_addon()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
scene_path = argv[0]
render_path = argv[1] if len(argv) > 1 else None
with open(scene_path, encoding="utf-8") as file:
    scene_data = json.load(file)
bpy.ops.wm.read_factory_settings(use_empty=True)
vp.import_response(scene_data)
scene = bpy.context.scene

agent = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("TP_")), None)
gun = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("GN_AK_Hellfire")), None)
attached = []
for obj in bpy.data.objects:
    for constraint in obj.constraints:
        if constraint.type == "CHILD_OF" and constraint.target in (agent, gun):
            attached.append({
                "object": obj.name,
                "type": obj.type,
                "target": constraint.target.name if constraint.target else None,
                "bone": constraint.subtarget,
            })
result = {
    "scene": os.path.basename(scene_path),
    "agent": agent.name if agent else None,
    "gun": gun.name if gun else None,
    "attached": attached,
}
print("SPECIAL_RESULT", json.dumps(result))

if render_path:
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
    floor = bpy.context.object
    floor.name = "Special Floor"
    material = bpy.data.materials.new("Special Floor")
    material.diffuse_color = (0.035, 0.04, 0.05, 1)
    floor.data.materials.append(material)
    bpy.ops.object.camera_add(location=(2.7, -3.4, 1.55))
    camera = bpy.context.object
    camera.data.lens = 55
    target = bpy.data.objects.new("Special Target", None)
    scene.collection.objects.link(target)
    target.location = (0, 0, 0.95)
    constraint = camera.constraints.new("TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"
    for location, energy, size in [((3.5, -3.0, 4.0), 900, 4.0), ((-3.0, -1.5, 2.5), 400, 3.0), ((0.0, 3.5, 3.0), 600, 3.0)]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background:
        background.inputs[0].default_value = (0.02, 0.025, 0.04, 1)
        background.inputs[1].default_value = 0.35
    scene.camera = camera
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.render.filepath = render_path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", render_path)
