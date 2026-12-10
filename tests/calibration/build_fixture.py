"""Build calibrated 1P/3P reference blends from a scene export (Phase 0/5 harness)."""

import importlib.util
import json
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
package = r"F:\tests\Tejo_Primordium_Vandal"
out_dir = package + r"\Calibration"
import os
os.makedirs(out_dir, exist_ok=True)

with open(package + r"\scene.json", encoding="utf-8") as file:
    scene_data = json.load(file)
with open(package + r"\fixture-animations.json", encoding="utf-8") as file:
    records = json.load(file)


def apply(armature, name):
    record = next((r for r in records if r.get("Name") == name and r.get("Status") == "ok"), None)
    if record is None:
        print("MISSING_RECORD", name)
        return False
    return vp.import_animation({
        "Name": record["Name"], "Type": "Animation", "AnimationPath": record["AnimationPath"],
        "UpperAnimationPath": record.get("UpperAnimationPath"), "Repeat": 1, "Mode": "Replace",
    }, armature=armature, update_timeline=False)


def hide(armature):
    armature.hide_viewport = True
    armature.hide_render = True
    for child in armature.children:
        child.hide_viewport = True
        child.hide_render = True


def add_light(scene):
    data = bpy.data.lights.new("Calibration key", 'SUN')
    data.energy = 3.0
    light = bpy.data.objects.new("Calibration key", data)
    scene.collection.objects.link(light)
    light.rotation_euler = (0.7, 0.2, 0.5)
    scene.world.color = (0.05, 0.05, 0.05)


view = (sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "fp").lower()
data = json.loads(json.dumps(scene_data))
for step in data["Data"]["Steps"]:
    settings = step.get("Settings") or {}
    if settings.get("SceneRole") == "agent":
        settings["FirstPersonCamera"] = view == "fp"
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
vp.import_response(data)
scene = bpy.context.scene
fp = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("FP_Cashew")), None)
tp = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("TP_Cashew")), None)
cs = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("CS_Cashew")), None)
gun = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("GN_AK_Hellfire")), None)
if view == "fp":
    hide(tp)
    hide(cs)
    vp.attach_to_bone(gun, fp, vp.WEAPON_SOCKET_BONE, vp.WEAPON_SOCKET_ROTATION, "hand")
    apply(fp, "FP_Core_Rifle_Idle_Pose")
    agent = fp
else:
    hide(fp)
    hide(cs)
    apply(tp, "TP_Core_Idle")
    agent = tp
add_light(scene)
scene.frame_set(5); scene.frame_set(0)
bpy.context.view_layer.update()
report = vp.weapon_contact_report(gun, agent, view.upper())
path = out_dir + ("\\Tejo_Primordium_1P_Fixed.blend" if view == "fp" else "\\Tejo_Primordium_3P_Fixed.blend")
bpy.ops.wm.save_as_mainfile(filepath=path)
print("SAVED", path, "report", {k: round(v, 4) if isinstance(v, float) else v for k, v in report.items()})
