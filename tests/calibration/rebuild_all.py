"""Rebuild the full Tejo + Primordium animation library with the calibrated hold (Phase 5)."""

import importlib.util
import json
import os
import sys

import bpy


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
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(PACKAGE, "scene.json"), encoding="utf-8") as file:
    scene = json.load(file)
with open(os.path.join(PACKAGE, "fixture-animations.json"), encoding="utf-8") as file:
    fixture = json.load(file)
extra_path = os.path.join(PACKAGE, "extra-animations.json")
extra = []
if os.path.exists(extra_path):
    with open(extra_path, encoding="utf-8") as file:
        extra = json.load(file)
records = [r for r in fixture + extra if r.get("Status") == "ok" and r.get("Target") != "ability"]

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
vp.import_response(scene)
scene_ = bpy.context.scene
fp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("FP_Cashew"))
tp = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("TP_Cashew"))
cs = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("CS_Cashew"))
gun = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("GN_AK_Hellfire"))
targets = {"agent:TP": tp, "agent:FP": fp, "agent:CS": cs, "gun": gun}


def apply_record(record):
    target = targets.get(record.get("Target"))
    if target is None:
        return False
    data = {
        "Name": record["Name"], "Type": "Animation", "AnimationPath": record["AnimationPath"],
        "UpperAnimationPath": record.get("UpperAnimationPath"), "Repeat": 1,
        "LowerLoops": bool(record.get("IsLoop")) and not record.get("UpperAnimationPath"),
        "UpperLoops": bool(record.get("IsLoop")) and bool(record.get("UpperAnimationPath")),
        "Mode": "Layer" if record.get("IsAdditive") else "Replace",
    }
    if record.get("SequencePaths"):
        data["SequencePaths"] = record["SequencePaths"]
    before = set(bpy.data.actions)
    ok = vp.import_animation(data, armature=target, update_timeline=False)
    if not ok:
        print("SKIP", record.get("Group"), record.get("Name"))
        return False
    action = target.animation_data.action if target.animation_data else None
    newly_made = [a for a in bpy.data.actions if a not in before] or ([action] if action else [])
    for made in newly_made:
        made.use_fake_user = True
        base = f"{record.get('Group')} :: {record.get('Name')}"
        made.name = base if made.name == action.name else f"{base} (clip)"
    return True


print("APPLYING", len(records))
ok_count = 0
for index, record in enumerate(records, 1):
    if apply_record(record):
        ok_count += 1
    if index % 50 == 0:
        print("APPLIED", index, "/", len(records), "ok", ok_count)

# default scene: TP idle + the calibrated two-hand hold on the gun
idle = next((a for a in bpy.data.actions if a.name.endswith("TP_Core_Idle")), None)
if idle is not None:
    tp.animation_data.action = idle
    if hasattr(tp.animation_data, "action_slot") and idle.slots:
        tp.animation_data.action_slot = idle.slots[0]
scene_.frame_set(5); scene_.frame_set(0)
vp.calibrate_attached_weapon(gun, tp)
bpy.context.view_layer.update()
print("FINAL", vp.weapon_contact_report(gun, tp, "TP"))
print("ACTIONS", len(bpy.data.actions), "FAKE", sum(1 for a in bpy.data.actions if a.use_fake_user))
path = os.path.join(OUT, "Tejo_Primordium_Vandal_AllAnimations_Fixed.blend")
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
print("SAVED", path)
