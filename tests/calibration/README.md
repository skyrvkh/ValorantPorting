# Weapon/agent calibration harness

Phase 0 of `plan.md`: measure whether a gun is actually placed like the game before changing code.

## Run

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  "F:\tests\Tejo_Primordium_Vandal\Tejo_Primordium_Vandal_Demo.blend" `
  --python "F:\ValorantPorting\tests\calibration\measure_weapon.py" -- `
  --agent-prefix FP_Cashew --gun-prefix GN_AK_Hellfire `
  --agent-action "tejo-fp :: FP_Core_Rifle_Idle_Pose" --fp
```

## Metrics

- `barrel_dot_forward`: should be > `0.98` for the barrel to point at the crosshair.
- `right_hand_to_grip_m`: should be < `0.03` m.
- `left_hand_to_target_m`: should be < `0.05` m, or a deliberate IK tolerance.
- `gun_scale`: catches 1P/3P scale drift.

The script discovers `Muzzle`/`Barrel`, `Root`/`Skeleton`, `R_Hand`/`L_Hand`, `Left_Hand_Target`/`Left_Hand_TargetSocket`.
It is parameterized by agent/gun prefixes, so the same harness works for any pair; Tejo/Primordium is just the first
reference fixture.

## Baseline (before the Phase 1 fix)

`baseline-tejo-primordium.json`, measured on the 1P blend with the Hellfire reload arm clip:

| Metric | Result | Acceptance |
|---|---:|---:|
| `barrel_dot_forward` | 0.9434 | > 0.98 |
| `right_hand_to_grip_m` | 0.0891 | < 0.03 |
| `left_hand_to_target_m` | 0.2599 | < 0.05 |
| `gun_scale` | 1.0 | reference |

So the old fixture **fails all three alignment checks**, not just the visual framing.
