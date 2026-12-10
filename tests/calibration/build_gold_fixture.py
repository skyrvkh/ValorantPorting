"""Build Gold v3 Tejo + Primordium reference blends from the headless app export."""

import copy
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
PACKAGE = r"F:\tests\Tejo_Primordium_Vandal"
GOLD_JSON = r"C:\Users\WH04M1\AppData\Local\Temp\opencode\gold-export\gold-gun.json"
OUT = os.path.join(PACKAGE, "Gold_v3")
PREVIEWS = os.path.join(OUT, "previews")
os.makedirs(PREVIEWS, exist_ok=True)
view = (sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "3p").lower()

with open(os.path.join(PACKAGE, "scene.json"), encoding="utf-8") as file:
    base_scene = json.load(file)
with open(GOLD_JSON, encoding="utf-8") as file:
    gold = json.load(file)
with open(os.path.join(PACKAGE, "fixture-animations.json"), encoding="utf-8") as file:
    fixture = json.load(file)

scene_data = copy.deepcopy(base_scene)
agent_step, gun_step = scene_data["Data"]["Steps"][0], scene_data["Data"]["Steps"][1]
agent_step["Settings"]["FirstPersonCamera"] = view == "1p"
gun_step["Data"] = gold["Data"]
gun_step["Settings"] = gold["Settings"]
gun_step["Settings"]["SceneRole"] = "gun"
gun_step["Settings"]["SceneTarget"] = "agent:TP" if view == "3p" else "agent:FP"
gun_step["AssetsRoot"] = gold["AssetsRoot"]


def apply(name, armature):
    record = next(r for r in fixture if r.get("Name") == name and r.get("Status") == "ok")
    data = {"Name": record["Name"], "Type": "Animation", "AnimationPath": record["AnimationPath"],
            "UpperAnimationPath": record.get("UpperAnimationPath"), "Repeat": 1, "Mode": "Replace"}
    ok = vp.import_animation(data, armature=armature, update_timeline=False)
    if armature.animation_data and armature.animation_data.action:
        armature.animation_data.action.use_fake_user = True
    print("APPLIED", name, ok)


def hide(armature, hidden):
    armature.hide_viewport = hidden
    armature.hide_render = hidden
    for child in armature.children:
        child.hide_viewport = hidden
        child.hide_render = hidden


def add_rig(scene):
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
    floor = bpy.context.object
    floor.name = "Preview Floor"
    material = bpy.data.materials.new("Preview Floor")
    material.diffuse_color = (0.035, 0.04, 0.05, 1)
    floor.data.materials.append(material)
    bpy.ops.object.camera_add(location=(2.7, -3.4, 1.55))
    camera = bpy.context.object
    camera.data.lens = 55
    target = bpy.data.objects.new("Camera Target", None)
    scene.collection.objects.link(target)
    target.location = (0, 0, 0.95)
    constraint = camera.constraints.new("TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"
    scene.camera = camera
    for location, energy, size, color in [
        ((3.5, -3.0, 4.0), 900, 4.0, (1.0, 0.92, 0.82)),
        ((-3.0, -1.5, 2.5), 400, 3.0, (0.65, 0.8, 1.0)),
        ((0.0, 3.5, 3.0), 600, 3.0, (1.0, 0.7, 0.55)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = color
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background:
        background.inputs[0].default_value = (0.02, 0.025, 0.04, 1)
        background.inputs[1].default_value = 0.35
    return camera


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
vp.import_response(scene_data)
scene = bpy.context.scene
fp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("FP_Cashew"))
tp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("TP_Cashew"))
cs = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("CS_Cashew"))
gun = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("GN_AK_Hellfire"))
camera = add_rig(scene)
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.image_settings.file_format = "PNG"

if view == "3p":
    hide(fp, True)
    hide(cs, True)
    hide(tp, False)
    apply("TP_Core_Idle", tp)
    scene.frame_set(5); scene.frame_set(0)
    bpy.context.view_layer.update()
    print("3P", vp.weapon_contact_report(gun, tp, "TP"))
    scene.camera = camera
    path = os.path.join(OUT, "Tejo_Primordium_Gold_3P.blend")
    scene.render.filepath = os.path.join(PREVIEWS, "01_gold_3p_idle.png")
else:
    hide(tp, True)
    hide(cs, True)
    hide(fp, False)
    apply("FP_Core_Rifle_Idle_Pose", fp)
    scene.frame_set(5); scene.frame_set(0)
    bpy.context.view_layer.update()
    print("1P", vp.weapon_contact_report(gun, fp, "FP"))
    scene.camera = bpy.data.objects.get("1st person camera") or camera
    path = os.path.join(OUT, "Tejo_Primordium_Gold_1P.blend")
    scene.render.filepath = os.path.join(PREVIEWS, "02_gold_1p_idle.png")

for obj in bpy.data.objects:
    if obj.type == "MESH" and obj.name.startswith("GN_"):
        print("MATERIALS", obj.name, [slot.material.name if slot.material else None for slot in obj.material_slots])

bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
print("SAVED", path)
