"""Headless Blender 5.2 regression tests for agent + gun scene animation fixes.

Run:
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup \
      --python tests/blender/test_scene_animation.py
"""

import sys
import bpy
from mathutils import Matrix

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
import ValorantPortingBlender as vp


def make_armature(name, length):
    bpy.ops.object.armature_add()
    armature = bpy.context.object
    armature.name = name
    armature.animation_data_create()
    action = bpy.data.actions.new(name + "Action")
    armature.animation_data.action = action
    curve = vp._fcurve_new_on(action, armature, 'pose.bones["Bone"].rotation_quaternion', 0)
    curve.keyframe_points.insert(0, 1.0)
    curve.keyframe_points.insert(length, 1.0)
    curve.update()
    return armature


# 1. The scene timeline covers the longest action, not the last one (a gun reload after a long run).
agent = make_armature("Agent", 100)
gun = make_armature("Gun", 20)
bpy.context.scene.frame_end = 20
vp._fit_scene_timeline([agent, gun])
assert bpy.context.scene.frame_end == 100, bpy.context.scene.frame_end
print("PASS scene timeline union")

# 2. A refused animation is not applied, does not reuse the old action, and is not recorded in presets.
vp.psaimport = lambda *args, **kwargs: False
recorded = []
vp.record_preset_step = lambda *args, **kwargs: recorded.append((args, kwargs))
assert vp._apply_animation({"Name": "bad", "AnimationPath": "bad.psa"}, agent) is False
assert vp.import_animation({"Name": "bad", "AnimationPath": "bad.psa"}, armature=agent) is False
assert not recorded, recorded
print("PASS refused animation is not applied")

# 3. A scene target that doesn't exist skips the step instead of importing an unattached gun.
messages = []
imports = []
vp.show_message = lambda *args, **kwargs: messages.append(args)
vp.import_response = lambda *args, **kwargs: imports.append((args, kwargs))
vp.import_scene({
    "Name": "missing gun target",
    "Steps": [{
        "Data": {"Type": "Weapon"},
        "Settings": {"SceneRole": "gun"},
        "SceneTarget": "agent:FP",
    }],
})
assert not imports, imports
assert messages, "no user-facing message for the missing target"
print("PASS missing scene target is skipped")

# 4. An animation without a target uses and keeps the user's selection instead of deselecting everything.
bpy.ops.object.armature_add()
selected = bpy.context.object
selected.name = "SelectedAgent"
vp.find_selected_armature = lambda: selected
events = []
vp.select_only = lambda obj: events.append(("select", obj))
vp.import_animation = lambda data, armature=None, update_timeline=True: events.append(
    ("anim", armature, update_timeline))
vp.import_scene({
    "Name": "selection animation",
    "Steps": [{"Data": {"Type": "Animation", "Name": "Run"}, "Settings": {"SceneRole": "agent"}}],
})
assert events, events
assert events[0] == ("anim", None, False), events
assert not any(event[0] == "select" and event[1] is None for event in events[:-1]), events
print("PASS targetless animation keeps the selection")

# 5. A missing hand socket is a visible error, not a silently unattached gun.
bpy.ops.mesh.primitive_cube_add()
cube = bpy.context.object
messages.clear()
assert vp.attach_to_bone(cube, selected, "R_WeaponPoint", Matrix(), "hand") is False
assert messages, "no user-facing message for the missing hand socket"
print("PASS missing hand socket is reported")

print("ALL BLENDER SCENE TESTS PASSED")
