"""Measure weapon/agent alignment in a Blender scene (Phase 0 calibration).

Usage:
  blender --background <file.blend> --python tests/calibration/measure_weapon.py -- \
      --agent-prefix FP_Cashew --gun-prefix GN_AK_Hellfire --view fp \
      --agent-action "tejo-fp :: FP_Core_Rifle_Idle_Pose" --calibrate
"""

import argparse
import importlib.util
import json
import sys

import bpy
from mathutils import Vector


def load_repo_addon():
    """Load this repository's add-on, not the copy installed in Blender's add-ons folder (which may be older)."""
    package = r"F:\ValorantPorting\ValorantPortingBlender"
    spec = importlib.util.spec_from_file_location("vp_repo", package + r"\__init__.py",
                                                  submodule_search_locations=[package])
    module = importlib.util.module_from_spec(spec)
    sys.modules["vp_repo"] = module
    spec.loader.exec_module(module)
    return module


vp = load_repo_addon()


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent-prefix", required=True)
    parser.add_argument("--gun-prefix", required=True)
    parser.add_argument("--agent-action", default=None)
    parser.add_argument("--gun-action", default=None)
    parser.add_argument("--view", choices=("fp", "tp"), default="fp")
    parser.add_argument("--calibrate", action="store_true", help="run the add-on's view calibration first")
    parser.add_argument("--out", default=None, help="optional JSON output path")
    return parser.parse_args(argv)


def find_rig(prefix):
    return next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith(prefix)), None)


def set_action(rig, name):
    if not rig or not name:
        return
    action = bpy.data.actions.get(name) or next((a for a in bpy.data.actions if name in a.name), None)
    if not action:
        print("MISSING_ACTION", name)
        return
    rig.animation_data_create()
    rig.animation_data.action = action
    if hasattr(rig.animation_data, "action_slot") and action.slots:
        rig.animation_data.action_slot = action.slots[0]


def bone_head(rig, name):
    bone = rig.pose.bones.get(name) if rig else None
    return (rig.matrix_world @ bone.head) if bone else None


def nearest_hand(rig, point, side):
    candidates = [f"{side}_Middle1", f"{side}_Index1", f"{side}_Ring1", f"{side}_Callus_Pad1",
                  f"{side}_Hand", f"{side}_Palm_Fold"]
    best = (float("inf"), None)
    for name in candidates:
        position = bone_head(rig, name)
        if position is not None:
            distance = (point - position).length
            if distance < best[0]:
                best = (distance, name)
    return best


def main():
    args = parse_args()
    agent = find_rig(args.agent_prefix)
    gun = find_rig(args.gun_prefix)
    if not agent or not gun:
        print("MISSING_RIG", args.agent_prefix, args.gun_prefix)
        return 2

    set_action(agent, args.agent_action)
    set_action(gun, args.gun_action)
    # Blender 5 needs a frame change to evaluate an action assigned while the scene is already on its first frame
    bpy.context.scene.frame_set(5)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

    if args.calibrate:
        attached = [c for c in gun.constraints if c.type == 'CHILD_OF' and c.target == agent]
        if not attached:
            print("NOT_ATTACHED", gun.name, agent.name)
            return 3
        if args.view == "fp":
            vp.calibrate_first_person_weapon(gun, agent)
        else:
            vp.calibrate_third_person_weapon(gun, agent)
        bpy.context.view_layer.update()

    camera = bpy.context.scene.camera
    if args.view == "fp":
        camera = bpy.data.objects.get("1st person camera") or camera
        if camera is None:
            camera = vp.add_first_person_camera([agent], agent.users_collection[0])
        forward = (camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized() if camera else Vector((1, 0, 0))
    else:
        forward = agent.matrix_world.to_quaternion() @ Vector((1, 0, 0))

    root = bone_head(gun, "Root") or bone_head(gun, "Skeleton")
    muzzle = bone_head(gun, "Muzzle") or bone_head(gun, "Barrel")
    trigger = bone_head(gun, "Trigger")
    left_target = bone_head(gun, "Left_Hand_Target") or bone_head(gun, "Left_Hand_TargetSocket")
    barrel = (muzzle - root).normalized() if muzzle and root else None
    right = nearest_hand(agent, trigger, "R") if trigger else (float("inf"), None)
    left = nearest_hand(agent, left_target, "L") if left_target else (float("inf"), None)
    result = {
        "agent": agent.name,
        "gun": gun.name,
        "view": args.view,
        "camera": camera.name if camera else None,
        "agent_action": agent.animation_data.action.name if agent.animation_data and agent.animation_data.action else None,
        "gun_action": gun.animation_data.action.name if gun.animation_data and gun.animation_data.action else None,
        "barrel": list(round(v, 4) for v in barrel) if barrel else None,
        "camera_forward": list(round(v, 4) for v in forward),
        "barrel_dot_forward": round(barrel.dot(forward), 4) if barrel else None,
        "trigger": list(round(v, 4) for v in trigger) if trigger else None,
        "left_grip": list(round(v, 4) for v in left_target) if left_target else None,
        "right_grip_m": round(right[0], 4) if trigger else None,
        "right_bone": right[1],
        "left_grip_m": round(left[0], 4) if left_target else None,
        "left_bone": left[1],
        "gun_scale": [round(v, 4) for v in gun.matrix_world.to_scale()],
    }
    print("CALIBRATION", json.dumps(result, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
