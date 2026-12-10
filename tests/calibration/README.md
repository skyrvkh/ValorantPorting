# Weapon/agent calibration harness

Phase 0 of `plan.md`: measure whether a gun is actually placed like the game before changing code.

## Run

`measure_weapon.py` measures an existing `.blend` (it does not re-parent anything):

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  "F:\tests\Tejo_Primordium_Vandal\Calibration\Tejo_Primordium_1P_Fixed.blend" `
  --python "F:\ValorantPorting\tests\calibration\measure_weapon.py" -- `
  --agent-prefix FP_Cashew --gun-prefix GN_AK_Hellfire --view fp
```

`build_fixture.py` makes the calibrated reference blends from a scene export:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup `
  --python "F:\ValorantPorting\tests\calibration\build_fixture.py" -- fp
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup `
  --python "F:\ValorantPorting\tests\calibration\build_fixture.py" -- tp
```

## Metrics

- `barrel_dot_forward`: should be > `0.98` for the barrel to point at the crosshair.
- `right_grip_m`: trigger to the nearest **right finger/palm** bone; should be < `0.03` m.
- `left_grip_m`: foregrip (`Left_Hand_Target`) to the nearest **left finger/palm** bone; should be < `0.05` m.
- `gun_scale`: catches 1P/3P scale drift.

Do **not** measure the wrist: on this rig the wrist is ~10 cm behind the trigger, so wrist-only numbers report a
correct hold as a failure. The script discovers the fingers (`*_Middle1`, `*_Index1`, ...), then the palm/wrist.

The script discovers `Muzzle`/`Barrel`, `Root`/`Skeleton`, `Trigger`, `Left_Hand_Target`, and the hand bones. It is
parameterized by agent/gun prefixes, so the same harness works for any pair; Tejo/Primordium is the first fixture.

## Baseline (before the fix)

`baseline-tejo-primordium.json`, measured on the old 1P blend with the Hellfire reload arm clip:

| Metric | Result | Acceptance |
|---|---:|---:|
| `barrel_dot_forward` | 0.9434 | > 0.98 |
| `right_hand_to_grip_m` (wrist) | 0.0891 | < 0.03 |
| `left_hand_to_target_m` (wrist) | 0.2599 | < 0.05 |

The old wrist metrics were the wrong contact points; they made a hand-parented socket look broken when the gun was
actually in the palm.

## Verified result (2026-12-10)

`phase1-tejo-primordium.json` and the two `Calibration/*_Fixed.blend` files:

| View | `barrel_dot_forward` | `right_grip_m` | bone | `left_grip_m` | bone |
|---|---:|---:|---|---:|---|
| 1P (FP arms) | 1.0000 | 0.0171 | `R_Index1` | 0.0313 | `L_Middle1` |
| 3P (TP body) | 1.0000 | 0.0001 | `R_Middle1` | 0.0001 | `L_Middle1` |

Both pass the finger-contact acceptance. The 3P result is produced by the add-on's procedural two-hand IK; the 1P
result is the real FP arm pose with the gun's barrel aligned to the camera and its grip in the right hand.

These are **hold** measurements (idle/ADS). Reload, equip and inspect intentionally move the hands and tilt the gun;
validate those as animation transitions (barrel direction and hand travel over time), not against the idle grip
tolerance. On the Tejo reload clip the right index stays ~1–1.4 cm from the trigger, while the left hand leaves the
foregrip to perform the reload.
