"""Import one matrix scene, measure the calibrated hold, and optionally render a preview."""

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
view = argv[1] if len(argv) > 1 else "tp"
out_path = argv[2] if len(argv) > 2 else None
render_path = argv[3] if len(argv) > 3 else None

with open(scene_path, encoding="utf-8") as file:
    scene_data = json.load(file)
bpy.ops.wm.read_factory_settings(use_empty=True)
vp.import_response(scene_data)
scene = bpy.context.scene
is_fp = view == "fp"
agent_prefix = "FP_" if is_fp else "TP_"
agent = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith(agent_prefix)), None)
gun_step = next((s for s in scene_data["Data"]["Steps"] if (s.get("Settings") or {}).get("SceneRole") == "gun"), None)
gun_part = (gun_step.get("Data", {}).get("Parts") or [{}])[0].get("MeshName") if gun_step else None
gun_prefix = (gun_part or "GN_").split("_Skelmesh")[0].split("_Staticmesh")[0]
gun = next((o for o in bpy.data.objects if o.type == "ARMATURE" and (o.name == gun_part or o.name.startswith(gun_prefix))), None)
if agent is None or gun is None:
    print("MATRIX_MISSING", agent_prefix, gun_prefix, [o.name for o in bpy.data.objects if o.type == "ARMATURE"])
    raise SystemExit(2)

def hide_model(armature, hidden):
    armature.hide_viewport = hidden
    armature.hide_render = hidden
    for child in armature.children:
        child.hide_viewport = hidden
        child.hide_render = hidden


# the scene exports FP+TP (and sometimes CS); hide the models this view does not use so their hands don't overlap
for armature in bpy.data.objects:
    if armature.type != "ARMATURE" or armature in (agent, gun):
        continue
    if armature.name.startswith("GN_"):
        continue
    if is_fp and (armature.name.startswith("TP_") or armature.name.startswith("CS_")):
        hide_model(armature, True)
    elif not is_fp and (armature.name.startswith("FP_") or armature.name.startswith("CS_")):
        hide_model(armature, True)

scene.frame_set(5); scene.frame_set(0)
bpy.context.view_layer.update()
report = vp.weapon_contact_report(gun, agent, view.upper())
materials = []
for obj in bpy.data.objects:
    if obj.type == "MESH" and obj.find_armature() == gun:
        for slot in obj.material_slots:
            if slot.material:
                materials.append(slot.material.name)
result = {
    "scene": os.path.basename(scene_path),
    "view": view,
    "agent": agent.name,
    "gun": gun.name,
    "gun_socket": next((c.subtarget for c in gun.constraints if c.type == "CHILD_OF"), None),
    "materials": sorted(set(materials)),
    "report": report,
}
print("MATRIX_RESULT", json.dumps(result, default=str))
if out_path:
    with open(out_path, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, default=str)

if render_path:
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
    floor = bpy.context.object
    floor.name = "Matrix Floor"
    material = bpy.data.materials.new("Matrix Floor")
    material.diffuse_color = (0.035, 0.04, 0.05, 1)
    floor.data.materials.append(material)
    if is_fp:
        camera = bpy.data.objects.get("1st person camera")
    else:
        bpy.ops.object.camera_add(location=(2.7, -3.4, 1.55))
        camera = bpy.context.object
        camera.data.lens = 55
        target = bpy.data.objects.new("Matrix Target", None)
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
