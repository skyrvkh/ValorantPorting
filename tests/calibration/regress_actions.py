"""Per-action regression over the rebuilt 710-action library.

For every action: assign its slot, sample start/middle/end frames, check finite pose matrices, and for Tejo 3P
locomotion/hold clips check the gun's trigger/foregrip contacts. Writes a JSON summary.
"""

import importlib.util
import json
import math
import os
import sys

import bpy

package = r"F:\ValorantPorting\ValorantPortingBlender"
spec = importlib.util.spec_from_file_location("vp_repo", package + r"\__init__.py",
                                              submodule_search_locations=[package])
vp = importlib.util.module_from_spec(spec)
sys.modules["vp_repo"] = vp
spec.loader.exec_module(vp)

BLEND = r"F:\tests\Tejo_Primordium_Vandal\Rebuild_20261210\Tejo_Primordium_Vandal_AllAnimations_Fixed.blend"
PACKAGE = r"F:\tests\Tejo_Primordium_Vandal"
OUT = r"F:\ValorantPorting\tests\calibration\action-regression.json"

with open(os.path.join(PACKAGE, "fixture-animations.json"), encoding="utf-8") as file:
    fixture = json.load(file)
extra_path = os.path.join(PACKAGE, "extra-animations.json")
extra = []
if os.path.exists(extra_path):
    with open(extra_path, encoding="utf-8") as file:
        extra = json.load(file)
records = [r for r in fixture + extra if r.get("Status") == "ok" and r.get("Target") != "ability"]
record_by_name = {}
for record in records:
    base = f"{record.get('Group')} :: {record.get('Name')}"
    record_by_name[base] = record
    record_by_name[f"{base} (clip)"] = record

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene


def rig(prefix):
    return next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith(prefix)), None)


rigs = {"agent:TP": rig("TP_Cashew"), "agent:FP": rig("FP_Cashew"), "agent:CS": rig("CS_Cashew"),
        "gun": rig("GN_AK_Hellfire")}
tp, fp, gun = rigs["agent:TP"], rigs["agent:FP"], rigs["gun"]


def target_for(action):
    name = action.name
    if name.startswith("tejo-tp"):
        return tp, record_by_name.get(name)
    if name.startswith("tejo-fp") or name.startswith("vandal-fp"):
        return fp, record_by_name.get(name)
    if name.startswith("tejo-cs"):
        return rigs["agent:CS"], record_by_name.get(name)
    if name.startswith("vandal"):
        return gun, record_by_name.get(name)
    return None, record_by_name.get(name)


def bone_head(obj, name):
    bone = obj.pose.bones.get(name) if obj else None
    return (obj.matrix_world @ bone.head) if bone else None


def nearest(point, names):
    best = (float("inf"), None)
    for name in names:
        pos = bone_head(tp, name)
        if pos is not None:
            distance = (point - pos).length
            if distance < best[0]:
                best = (distance, name)
    return best


def contacts():
    trigger = bone_head(gun, "Trigger")
    foregrip = bone_head(gun, "Left_Hand_Target") or bone_head(gun, "Left_Hand_TargetSocket")
    right = nearest(trigger, ["R_Middle1", "R_Index1", "R_Hand", "R_Palm_Fold"]) if trigger else (float("inf"), None)
    left = nearest(foregrip, ["L_Middle1", "L_Index1", "L_Hand", "L_Palm_Fold"]) if foregrip else (float("inf"), None)
    return right[0], left[0]


actions = sorted(bpy.data.actions, key=lambda a: a.name)
failures = []
contact_failures = []
frames_checked = 0
contact_checks = 0
full_body = 0
additive = 0
sequences = 0

for action in actions:
    target, record = target_for(action)
    if target is None:
        continue
    if record and record.get("Kind") == "FullBody":
        full_body += 1
    if record and record.get("IsAdditive"):
        additive += 1
    if record and record.get("SequencePaths"):
        sequences += 1
    target.animation_data_create()
    target.animation_data.action = action
    if hasattr(target.animation_data, "action_slot") and action.slots:
        target.animation_data.action_slot = action.slots[0]
    start, end = action.frame_range
    frames = sorted({int(round(start)), int(round((start + end) / 2)), int(round(end))})
    hold = not vp._is_transition_action(action)
    if target is tp and hold:
        # The pipeline re-solves the two-hand hold when a hold action is applied; test that calibrated pose.
        scene.frame_set(frames[0])
        bpy.context.view_layer.update()
        vp.calibrate_third_person_weapon(gun, tp)
    for frame in frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        frames_checked += 1
        for pose_bone in target.pose.bones:
            for row in pose_bone.matrix:
                for value in row:
                    if not math.isfinite(value):
                        failures.append({"action": action.name, "frame": frame, "bone": pose_bone.name,
                                         "error": "non-finite pose matrix"})
                        break
        name_lower = action.name.lower()
        relative_or_non_hold = ("aim" in name_lower or "death" in name_lower or "splat" in name_lower or
                                "add" in name_lower or "stop" in name_lower)
        if target is tp and hold and frame == frames[0] and not relative_or_non_hold:
            right, left = contacts()
            contact_checks += 1
            if right > 0.05 or left > 0.05:
                contact_failures.append({"action": action.name, "frame": frame,
                                         "right": round(right, 4), "left": round(left, 4)})

result = {
    "blend": BLEND,
    "actions": len(actions),
    "frames_checked": frames_checked,
    "full_body_actions": full_body,
    "additive_actions": additive,
    "sequence_actions": sequences,
    "hold_contact_checks": contact_checks,
    "pose_failures": failures[:50],
    "contact_failures": contact_failures[:50],
    "passed": not failures and not contact_failures,
}
print("REGRESSION", json.dumps(result, indent=2))
with open(OUT, "w", encoding="utf-8") as file:
    json.dump(result, file, indent=2)
