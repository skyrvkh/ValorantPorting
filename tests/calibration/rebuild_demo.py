"""Rebuild the Tejo + Primordium demo with the calibrated 1P/3P weapon hold (Phase 5).

Writes a new package under Rebuild_20261210/ instead of overwriting the original fixtures.
"""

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
OUT = os.path.join(PACKAGE, "Rebuild_20261210")
PREVIEWS = os.path.join(OUT, "previews")
os.makedirs(PREVIEWS, exist_ok=True)
with open(os.path.join(PACKAGE, "scene.json"), encoding="utf-8") as file:
    scene_data = json.load(file)
with open(os.path.join(PACKAGE, "fixture-animations.json"), encoding="utf-8") as file:
    fixture = json.load(file)
for step in scene_data["Data"]["Steps"]:
    settings = step.get("Settings") or {}
    if settings.get("SceneRole") == "agent":
        settings["FirstPersonCamera"] = True

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
vp.import_response(scene_data)
scene = bpy.context.scene
fp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("FP_Cashew"))
tp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("TP_Cashew"))
cs = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("CS_Cashew"))
gun = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("GN_AK_Hellfire"))
fp_camera = bpy.data.objects.get("1st person camera")


def record(name):
    return next(r for r in fixture if r.get("Name") == name and r.get("Status") == "ok")


def apply(name, armature):
    item = record(name)
    data = {"Name": item["Name"], "Type": "Animation", "AnimationPath": item["AnimationPath"],
            "UpperAnimationPath": item.get("UpperAnimationPath"), "Repeat": 1, "Mode": "Replace"}
    if item.get("SequencePaths"):
        data["SequencePaths"] = item["SequencePaths"]
    ok = vp.import_animation(data, armature=armature, update_timeline=False)
    if armature.animation_data and armature.animation_data.action:
        armature.animation_data.action.use_fake_user = True
    print("APPLIED", name, ok)
    return ok


def hide(armature, hidden):
    armature.hide_viewport = hidden
    armature.hide_render = hidden
    for child in armature.children:
        child.hide_viewport = hidden
        child.hide_render = hidden


def add_rig():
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


camera_3p = add_rig()
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.image_settings.file_format = "PNG"

# 3P: idle body + calibrated two-hand hold
hide(fp, True)
hide(cs, True)
hide(tp, False)
apply("TP_Core_Idle", tp)
scene.frame_set(5); scene.frame_set(0)
vp.calibrate_attached_weapon(gun, tp)
bpy.context.view_layer.update()
print("3P", vp.weapon_contact_report(gun, tp, "TP"))
scene.camera = camera_3p
scene.render.filepath = os.path.join(PREVIEWS, "01_3p_idle.png")
bpy.ops.render.render(write_still=True)
demo_path = os.path.join(OUT, "Tejo_Primordium_Vandal_Demo_Fixed.blend")
bpy.ops.wm.save_as_mainfile(filepath=demo_path, compress=True)
print("SAVED_3P", demo_path)

# 1P: FP arms, calibrated hand socket; reload arms + gun clip together
hide(tp, True)
hide(cs, True)
hide(fp, False)
vp.attach_to_bone(gun, fp, vp.WEAPON_SOCKET_BONE, vp.WEAPON_SOCKET_ROTATION, "hand")
apply("FP_Core_Rifle_Idle_Pose", fp)
scene.frame_set(5); scene.frame_set(0)
vp.calibrate_first_person_weapon(gun, fp)
print("1P_IDLE", vp.weapon_contact_report(gun, fp, "FP"))
if fp_camera:
    scene.camera = fp_camera
scene.render.filepath = os.path.join(PREVIEWS, "02_1p_idle.png")
bpy.ops.render.render(write_still=True)

apply("FP_Core_AK_Hellfire_Reload_Montage_Lv3", fp)
apply("GN_Core_AK_S0_Reload", gun)
scene.frame_set(30)
bpy.context.view_layer.update()
print("1P_RELOAD", vp.weapon_contact_report(gun, fp, "FP"))
scene.render.filepath = os.path.join(PREVIEWS, "03_1p_reload.png")
bpy.ops.render.render(write_still=True)

# save the 1P state (the validated 3P demo was saved before switching to the FP previews)
path = os.path.join(OUT, "Tejo_Primordium_Vandal_1P_Fixed.blend")
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
print("SAVED_1P", path)
