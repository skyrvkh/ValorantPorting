# Plan — make Tejo + Primordium Vandal match the in-game 1P/3P view

Status: proposed  
Scope: Blender add-on + app export data. **CUE4Parse stays read-only** (no parser changes, no fork changes).  
Reference: user-provided in-game 1P screenshots (Prime Vandal and Primordium Gold).

---

## 1. Goal

Make the Blender fixture look like the game:

- **1P**: Vandal in the lower-right of the view, receiver/stock visible, right hand on the grip, left hand on the foregrip, barrel aligned with the camera, and the Gold Primordium materials.
- **3P**: Tejo holds the Vandal in the right hand, with the correct orientation/scale, no floating parts, and the same animation timing.
- Keep the existing animation library (710 actions) and all combination tests working.

The current package is a **data/validation fixture**, not an in-game-accurate view. That is documented in
`F:\tests\Tejo_Primordium_Vandal\KNOWN_ISSUES.md`.

---

## 2. Verified evidence

### 2.1 Current 1P attachment is the hand/aim bone

From `ValorantPortingBlender/__init__.py`:

- `WEAPON_SOCKET_BONE = "R_WeaponPoint"` (line 1035)
- `WEAPON_SOCKET_ROTATION = Rotation(-π/2, Y) @ Rotation(-π/2, X)` (line 1037)
- `attach_to_bone` applies a `CHILD_OF` constraint to the holder and bone (line 1060)

Measured on the imported Tejo FP arms (Blender 5.2):

| Bone | Rest head | With FP rifle idle pose |
|---|---|---:|
| `R_WeaponPoint` | `(0.172, 0.000, 1.323)` | `(0.478, -0.115, 1.540)` |
| `R_Hand` | `(0.078, -0.415, 1.149)` | `(0.434, -0.203, 1.509)` |
| `L_Hand` | `(0.078, 0.415, 1.149)` | `(0.494, -0.053, 1.383)` |
| `Camera` | `(0.000, 0.000, 1.674)` | `(0.000, 0.000, 1.674)` |

`R_WeaponPoint` is an aim/weapon helper, not the right-hand grip. Attaching there puts the gun center/high.

### 2.2 The gun barrel is rotated 90° out of the camera axis

With the gun on `R_WeaponPoint` and the FP rifle idle pose:

- gun object: `(0.239, -0.088, 1.323)`
- `Muzzle` head: `(1.122, -0.085, 1.404)`
- muzzle direction: approximately **`+Y`**
- FP camera forward: **`+X`**
- gun `Left_Hand_Target`: `(0.706, -0.086, 1.372)`
- FP `L_Hand` in idle: `(0.494, -0.053, 1.383)`

This is a concrete, measurable error: the barrel is 90° across the view instead of pointing forward, and the left-hand
target is ~21 cm away from the posed left hand.

### 2.3 There are no hand sockets to use instead

CUE4Parse probe of the actual assets:

- `FP_Cashew_S0_Skelmesh`: **0 mesh sockets, 0 skeleton sockets**
- `TP_Cashew_S0_Skelmesh`: **0 mesh sockets, 0 skeleton sockets**
- `GN_AK_Hellfire_Skelmesh`: **7 skeleton sockets** (`MuzzlePoint`, `Ejection_Shell`, `Magazine`,
  `Left_Hand_TargetSocket`, `Stat_TrackSocket`, `BarrelSocket`, `Bullet1`)

So the fix is **not** “use the missing WeaponPoint socket”; there is no socket on the FP/TP skeletons. The game-side
weapon helper is the `R_WeaponPoint` bone; its orientation/offset and the pose are what need correcting.

### 2.4 Only a 1P gun mesh exists

`ExportHelpers.GetHighestLevel` reads `Weapon 1P` / `Weapon 1P Cosmetic` only (lines 420-421).
The Hellfire asset search found:

- `GN_AK_Hellfire_Skelmesh` (1P gun)
- magazine and RedDot attachments
- **no** `TP_`/`GNTP_` Hellfire gun mesh

The 3P view must reuse the 1P mesh with a calibrated transform; a dedicated 3P mesh does not exist to export.

### 2.5 Wrong chroma

The fixture used the **Standard** chroma. The reference is the **Gold** variant:

- `ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/Chromas/v3/AK_Hellfire_v3_PrimaryAsset`

The animations are the same; the albedo/emissive materials are not.

### 2.6 1P animation composition

Equip/reload/inspect need the FP arm clip and the GN gun clip together. The current demo sometimes plays one without
the other, and its 1P idle uses the chest pivot. The 1P camera must stay on the FP `Camera` bone; the gun must be
positioned in that camera space.

---

## 3. Research: how FPS weapon rigs are normally built

Sources checked:

- Unreal FPS convention: the right hand has a `WeaponPoint` socket/bone; the weapon is attached to it. The community
  Blender tutorials attach the **gun to a weapon bone** and constrain the **right hand to the gun**, then the
  **left hand to the magazine/foregrip**.
- Blender FPS rigging tutorials: use a **camera-space weapon root**, place the weapon lower-right, align its barrel
  with the camera's center diagonal, then animate/IK the hands. The weapon is not simply rigidly hand-parented.
- This project’s app: the add-on currently uses a single `R_WeaponPoint` + fixed rotation for both views, which is why
  the 1P pose is wrong.
- CUE4Parse asset probe confirms no FP/TP hand sockets; the gun mesh has muzzle/mag/left-hand sockets.

**Conclusion:** the correct architecture is a **camera-space 1P weapon socket with a computed orientation**, plus
right/left hand alignment. A hardcoded 3P-style hand attachment cannot reproduce the reference.

---

## 4. Options considered

| Option | Effort | Accuracy | Risk | Verdict |
|---|---:|---:|---|---|
| A. Hardcode a second rotation (`FP_WEAPON_ROTATION`) | Low | Medium | Breaks per skin/pose; left hand still off | Not enough alone |
| B. Data-driven 1P camera-space socket + muzzle alignment | Medium | High | Needs hand IK if FP pose doesn't reach | **Recommended** |
| C. Parent gun to camera only | Low | Medium | Gun follows view, hands detach; no equip/reload hand motion | Rejected |
| D. Use FP/TP skeleton sockets | Low | — | Probed: 0 sockets on FP/TP | Impossible |
| E. Export a dedicated 3P gun mesh | Medium | High | No 3P Hellfire mesh exists | Not available |
| F. Per-skin manual calibration | High | High | Unmaintainable for 100+ skins | Fallback only |
| G. Keep current fixture and document | Zero | Low | User explicitly rejected the look | Not acceptable |

Best path: **B**, with **Gold chroma** and **3P R_WeaponPoint calibration**. Use per-skin overrides only if a skin
breaks the automatic alignment.

---

## 5. Recommended architecture

### 5.1 Add a view-aware weapon attachment

Introduce a view enum in the app/add-on message:

```
enum WeaponView { ThirdPerson, FirstPerson }
```

- The scene/animation target already says `agent:TP` / `agent:FP`; infer the view from that, but make it explicit in
  `BlenderExportSettings` so a standalone gun send can choose too.
- Keep `R_WeaponPoint` for **3P**.
- For **1P**, create a camera-space socket:

```
VP 1P Weapon Socket (Empty)
  parent/constraint: FP rig, Camera bone
  local transform: calibrated camera-space offset + rotation
Gun object
  parent/constraint: VP 1P Weapon Socket
```

The FP gun action (`GN_`) animates the gun inside that socket; the FP arm action animates the arms. This matches the
standard FPS composition and the reference framing.

### 5.2 Data-driven orientation (not a magic angle)

At import time:

1. Get the gun barrel direction from the gun's `Muzzle`/`BarrelSocket` bone or from `Muzzle` head − `Root` head.
2. Desired direction:
   - 1P: camera forward (`Camera` bone / camera object).
   - 3P: agent's weapon/aim direction or the right-hand forward.
3. Compute the shortest rotation from the barrel direction to the desired direction and apply it to the socket
   inverse matrix.
4. Position the gun so its grip (the `Magazine_Main`/grip area) sits at `R_Hand`; for 1P, offset it into the lower-right
   camera space.
5. Verify the **left-hand target** from the gun (`Left_Hand_TargetSocket` / `Left_Hand_Target`) against the FP
   `L_Hand`; if the pose does not reach it, add:
   - a Child Of/IK constraint for the left hand, or
   - a small per-arm corrective transform.
6. Store the computed transform in the scene/settings so applying/reapplying animations is deterministic.

This is superior to a fixed `-90°` correction because the correction is derived from the asset, not guessed, and works
across skins/poses.

### 5.3 Gold chroma

- Export the **v3 Gold** chroma (not Standard).
- Use `chromas[3]` / `AK_Hellfire_v3_PrimaryAsset` in the fixture and test scene.
- Keep the app’s existing chroma selector; default the fixture to Gold for the reference comparison.
- Re-check material overrides for the gun, magazine, RedDot and attachments.

### 5.4 3P

- Keep the gun attached to `R_WeaponPoint`; compute orientation from the gun muzzle to the agent's aim/right-hand
  forward instead of the fixed `WEAPON_SOCKET_ROTATION`.
- Use the only available gun mesh (`GN_AK_Hellfire_Skelmesh`); no dedicated 3P mesh exists.
- Validate scale and hand fit; apply a per-skin offset only if needed.

### 5.5 Keep the animation library independent

Do **not** rebuild all 710 PSAs for each visual tweak. Keep:

- `Assets` cache for meshes/materials.
- A small **calibration blend** with Tejo + one Gold Vandal.
- The existing 710-action library; rebuild only the final demo/all-animations blends after calibration.

---

## 6. Phased implementation

Each phase is a small, buildable commit.

### Phase 0 — calibration harness

- `F:\tests\Tejo_Primordium_Vandal\calibration` scene with Tejo TP/FP, Gold Vandal, FP camera, one idle/reload.
- Script prints:
  - barrel vs camera dot product,
  - `R_Hand` ↔ gun grip distance,
  - `L_Hand` ↔ `Left_Hand_Target` distance.
- Acceptance: numbers are recorded before/after.

### Phase 1 — view-aware socket

- App: add `WeaponView` to `BlenderExportSettings`/scene step.
- Add-on: add `attach_weapon_view(...)`:
  - 3P: `R_WeaponPoint` + correction.
  - 1P: camera-space empty + correction.
- Test with FP idle, TP idle, one reload.

### Phase 2 — 1P hand alignment

- Apply FP arm + GN gun clips together.
- If left hand is off, add a minimal IK/constraint to the gun's `Left_Hand_Target`/foregrip.
- Acceptance: hands on grip/foregrip across idle/equip/reload/inspect.

### Phase 3 — Gold chroma

- Export v3 Gold materials for the Vandal, magazine, RedDot and attachments.
- Rebuild the calibration scene; compare against the reference screenshot.

### Phase 4 — 3P calibration

- Compute 3P weapon orientation from muzzle vs aim; adjust scale/offset.
- Check gun in right hand, no floating magazine/scope.

### Phase 5 — rebuild fixtures

- Rebuild `Tejo_Primordium_Vandal.blend`, `_1P.blend`, `_AllAnimations.blend`.
- Re-render 1P/3P previews.
- Update `KNOWN_ISSUES.md`/README; remove the “not accurate” caveat once verified.

### Phase 6 — regression tests

- 710 actions still import with fake users.
- 1P/3P combination matrix still passes.
- Texture pack/portability check.
- Side-by-side screenshot review.

---

## 7. Acceptance criteria

### Automatic checks

- **1P barrel alignment:** `dot(barrel_dir, camera_forward) > 0.98`.
- **Right hand/grip:** distance `< 3 cm` in Blender units.
- **Left hand/foregrip:** distance `< 5 cm` (or a documented IK tolerance).
- **3P:** gun barrel within a small angle of the agent's aim; no attachment errors; magazine/scope attached.
- **Materials:** gold albedo/emissive present; no Standard-chroma materials on the Gold scene.
- **Actions:** all 710 actions present with fake users; 1P/3P combination matrix passes.

### Visual checks (manual)

- 1P idle/equip/fire/reload/inspect match the reference framing: receiver lower-right, hands on gun, barrel toward the
  crosshair.
- 3P Tejo holds the gun naturally in the right hand.
- Gold Primordium color matches the reference.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| FP arm animation does not reach the gun/foregrip | Add a dedicated IK/Child Of correction for the left hand; keep it additive only when needed |
| Camera-space socket differs per skin | Compute from muzzle/right-hand; per-skin override only as fallback |
| No 3P mesh | Reuse 1P mesh and calibrate; document the approximation |
| Blender 5 action-slot/stale-action issues | Always set `action_slot`; fake users; test switching actions |
| Gold materials/attachments differ | Re-export v3; verify magazine/RedDot overrides |
| Rebuilding 710 actions is slow | Separate calibration scene; only rebuild final files |
| CUE4Parse scope | No CUE4Parse changes; all fixes in app/add-on/export data |

---

## 9. Deliverables

- `docs/`/repo code changes for `WeaponView` and camera-space socket.
- Gold Primordium calibration scene.
- Rebuilt `F:\tests\Tejo_Primordium_Vandal*` blends.
- Updated previews and `KNOWN_ISSUES.md`.
- Validation JSON with the numeric checks above.

---

## 10. References (verified during research)

- `ValorantPortingBlender/__init__.py`: `WEAPON_SOCKET_BONE` (1035), `WEAPON_SOCKET_ROTATION` (1037),
  `attach_to_bone` (1060), `add_first_person_camera` (776).
- `ValorantPorting/Export/ExportHelpers.cs`: only `Weapon 1P` / `Weapon 1P Cosmetic` (420-421).
- `ValorantPorting/ViewModels/MainViewModel.Scene.cs`: scene targets `agent:TP`/`FP` and `gun` (379-445).
- CUE4Parse probe: FP/TP skeletons 0 sockets; gun skeleton 7 sockets; no 3P Hellfire mesh.
- Blender 5.2 measurements: `R_WeaponPoint`/`R_Hand`/`L_Hand`/`Muzzle`/`Left_Hand_Target` above.
- Community FPS rig practice: weapon in camera space, right hand constrained to the weapon, left hand to the
  foregrip/magazine; hard hand-parenting alone does not reproduce the in-game view.
