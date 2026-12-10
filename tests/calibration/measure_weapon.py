"""Measure weapon/agent alignment in a Blender scene (Phase 0 calibration).

Usage:
  blender --background <file.blend> --python tests/calibration/measure_weapon.py -- \
      --agent-prefix FP_Cashew --gun-prefix GN_AK_Hellfire \
      --agent-action "tejo-fp :: FP_Core_Rifle_Idle_Pose" --fp
"""

import argparse
import json
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent-prefix", required=True)
    parser.add_argument("--gun-prefix", required=True)
    parser.add_argument("--agent-action", default=None)
    parser.add_argument("--gun-action", default=None)
    parser.add_argument("--fp", action="store_true", help="use the 1st person camera and FP hand bones")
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


def main():
    args = parse_args()
    agent = find_rig(args.agent_prefix)
    gun = find_rig(args.gun_prefix)
    if not agent or not gun:
        print("MISSING_RIG", args.agent_prefix, args.gun_prefix)
        return 2

    set_action(agent, args.agent_action)
    set_action(gun, args.gun_action)
    bpy.context.view_layer.update()

    camera = bpy.context.scene.camera
    if args.fp:
        camera = bpy.data.objects.get("1st person camera") or camera
    forward = (camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized() if camera else Vector((1, 0, 0))

    root = bone_head(gun, "Root") or bone_head(gun, "Skeleton")
    muzzle = bone_head(gun, "Muzzle") or bone_head(gun, "Barrel")
    left_target = bone_head(gun, "Left_Hand_Target") or bone_head(gun, "Left_Hand_TargetSocket")
    hand_r = bone_head(agent, "R_Hand")
    hand_l = bone_head(agent, "L_Hand")

    barrel = (muzzle - root).normalized() if muzzle and root else None
    result = {
        "agent": agent.name,
        "gun": gun.name,
        "camera": camera.name if camera else None,
        "agent_action": agent.animation_data.action.name if agent.animation_data and agent.animation_data.action else None,
        "gun_action": gun.animation_data.action.name if gun.animation_data and gun.animation_data.action else None,
        "barrel": list(round(v, 4) for v in barrel) if barrel else None,
        "camera_forward": list(round(v, 4) for v in forward),
        "barrel_dot_forward": round(barrel.dot(forward), 4) if barrel else None,
        "right_hand": list(round(v, 4) for v in hand_r) if hand_r else None,
        "left_hand": list(round(v, 4) for v in hand_l) if hand_l else None,
        "gun_left_target": list(round(v, 4) for v in left_target) if left_target else None,
        "right_hand_to_grip_m": round((hand_r - root).length, 4) if hand_r and root else None,
        "left_hand_to_target_m": round((hand_l - left_target).length, 4) if hand_l and left_target else None,
        "gun_scale": [round(v, 4) for v in gun.matrix_world.to_scale()],
    }
    print("CALIBRATION", json.dumps(result, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
