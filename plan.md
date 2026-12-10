# Plan — generic in-game-accurate agent + weapon views

Status: proposed  
Scope: **all agents, guns, skins, chromas, upgrade levels and attachments** in the pak files. Tejo + Primordium
Vandal is the first acceptance fixture, not a special case.  
Constraints: CUE4Parse stays **read-only** (no parser changes, no branch/commit). Changes belong in the app export
data and the Blender add-on. Blender 5.2, local VALORANT 13.11.

Prompts for executing this plan: `prompts/GOAL_PROMPT.md` (full run) and `prompts/PHASE_PROMPT.md` (one phase at a
time).

---

## 1. Goal

Build one reusable pipeline that makes imported Valorant agents and weapons look like they do in game:

- **1P**: any FP-arm model holding any gun, with the gun in the in-game lower-right framing, barrel toward the
  crosshair, right hand on the grip and left hand on the foregrip/magazine.
- **3P**: any agent holding any gun in the right hand, with correct orientation/scale and no floating parts.
- Correct **chroma/upgrade-level** materials, including skins with attachments (scopes, silencers, magazines).
- Preserve every applicable animation and combination: 1P/3P/character-select, upper/lower body, sequences,
  reload/equip/fire/inspect, melee, abilities and gun buddies.

Tejo + Primordium Vandal is the first reference pair because the mismatch is visible and reproducible. The same
socket/orientation/chroma logic must work for the rest of the pak contents.

---

## 2. What the example fixture proved

These measurements come from Tejo + Primordium but describe **generic assumptions** in the current pipeline.

### 2.1 1P weapon attachment is hand-centric

`ValorantPortingBlender/__init__.py`:

- `WEAPON_SOCKET_BONE = "R_WeaponPoint"` (line 1035)
- `WEAPON_SOCKET_ROTATION = Rotation(-π/2, Y) @ Rotation(-π/2, X)` (line 1037)
- `attach_to_bone` uses one fixed bone/rotation for every weapon and view (line 1060)

Measured on Tejo’s FP arms with the rifle idle pose:

| Bone | Rest head | Idle pose |
|---|---|---:|
| `R_WeaponPoint` | `(0.172, 0.000, 1.323)` | `(0.478, -0.115, 1.540)` |
| `R_Hand` | `(0.078, -0.415, 1.149)` | `(0.434, -0.203, 1.509)` |
| `L_Hand` | `(0.078, 0.415, 1.149)` | `(0.494, -0.053, 1.383)` |
| `Camera` | `(0.000, 0.000, 1.674)` | `(0.000, 0.000, 1.674)` |

The gun barrel points roughly `+Y` while the FP camera forward is `+X`; the gun’s `Left_Hand_Target` is ~21 cm from
the posed left hand. The current fixed rotation cannot produce the reference framing.

### 2.2 No hand sockets; use bones/landmarks

CUE4Parse probe:

- `FP_Cashew_S0_Skelmesh`: **0 mesh sockets, 0 skeleton sockets**
- `TP_Cashew_S0_Skelmesh`: **0 mesh sockets, 0 skeleton sockets**
- `GN_AK_Hellfire_Skelmesh`: **7 gun sockets** (`MuzzlePoint`, `Ejection_Shell`, `Magazine`,
  `Left_Hand_TargetSocket`, `Stat_TrackSocket`, `BarrelSocket`, `Bullet1`)

So “use the WeaponPoint socket” is not an option for FP/TP skeletons. The pipeline must use the bone
(`R_WeaponPoint`) plus landmark-driven correction. Other agents/weapon skeletons may expose different landmarks;
the implementation must discover them rather than assume exact names.

### 2.3 There is not always a dedicated 3P weapon mesh

`ExportHelpers.GetHighestLevel` reads `Weapon 1P` / `Weapon 1P Cosmetic` only (lines 420-421). Hellfire has
`GN_AK_Hellfire_Skelmesh`, magazine and RedDot attachments, but **no** `TP_`/`GNTP_` Hellfire gun mesh. Other skins
may differ; the pipeline must detect a 3P mesh when present and fall back to the 1P mesh when absent.

### 2.4 Chroma/level is part of the visual match

The fixture used the Standard Primordium chroma; the reference is Gold (`AK_Hellfire_v3_PrimaryAsset`). Animations
are shared, but materials/attachments differ. The generic pipeline must carry the selected chroma and upgrade level,
not just the base skin asset.

### 2.5 1P needs both animation streams

Equip/reload/inspect need the FP arm clip and the GN gun clip together; the current demo sometimes applies only one.
The 1P camera must stay on the FP `Camera` bone while the gun is positioned in that camera space.

---

## 3. Generalization model

### 3.1 Inputs

- Agent: 3P body, 1P arms, character-select model; skeleton/proportions.
- Weapon skin: base asset, selected chroma, upgrade level, attachments.
- View: `TP`, `FP`, `CS`, `gun-only`.
- Animation set: single, full-body (`_UB`/`_LB`), sequence/montage, additive.
- Optional per-skin calibration override.

### 3.2 Outputs

- Correct rig/socket transform for the chosen view.
- Gun attached with a deterministic socket profile.
- FP arm + gun animation composition.
- Materials from the selected chroma/level.
- Manifest/validation data reusable by Blender, Unreal, Unity (via FBX).

### 3.3 Category matrix

The solution must be tested across categories, not just one rifle:

| Category | Examples | Extra concerns |
|---|---|---|
| Rifles | Vandal, Phantom | scopes, silencers, mags |
| Sidearms | Sheriff, Ghost | short barrels, recoil poses |
| SMGs / LMGs | Spectre, Ares | large bodies, belts/mags |
| Snipers | Operator, Outlaw | scopes, long barrels |
| Shotguns | Shorty, Judge | break-action parts |
| Melee | Knife, Karambit | `EQ_` animations, no muzzle |
| Abilities | drone, turret, grenade | prop rigs, AB/ABTP clips |
| Buddies | gun charms | attach to `Gun_Buddy` |

Agents must include several skeleton families and at least one new agent (Tejo/Cashew, Jett/Wushu, Raze/Clay,
KAY/O/Grenadier, plus a current agent).

---

## 4. Research and options

Sources checked:

- Unreal FPS convention: right-hand `WeaponPoint`; the community Blender workflow attaches the weapon to a weapon
  bone/root, then constrains the right hand to the weapon and the left hand to the foregrip/magazine.
- Blender FPS rig practice: a **camera-space weapon root** in the lower-right, barrel aligned to the crosshair, hands
  aligned to the weapon; rigid hand-parenting alone does not reproduce the view.
- This repo: one fixed `R_WeaponPoint` rotation for all views; only 1P weapon meshes; no FP/TP hand sockets.
- CUE4Parse probe: FP/TP sockets = 0; gun landmark sockets = 7.

### Options

| Option | Effort | Generality | Risk | Verdict |
|---|---:|---:|---|---|
| A. Add a second hardcoded 1P rotation | Low | Low | Breaks per skin/skeleton | Rejected alone |
| B. Data-driven camera-space socket + muzzle/hand landmarks | Medium | High | Needs fallback for missing landmarks | **Recommended** |
| C. Parent gun to camera only | Low | Medium | Hands detach; equip/reload lose hand motion | Rejected |
| D. Use skeleton sockets named `WeaponPoint` | Low | — | FP/TP have no sockets | Impossible for sampled assets |
| E. Export a 3P mesh for every skin | Medium | Medium | Many skins have no 3P mesh | Fallback only |
| F. Per-skin manual calibration | High | High | Unmaintainable across the pak | Override only |
| G. Keep current fixture | Zero | Low | Not in-game accurate | Rejected |

**Best approach:** B, with E/F as fallbacks. The transform must be derived from the actual gun/agent landmarks and
cached per skin/skeleton, not hardcoded for Tejo/Primordium.

---

## 5. Recommended architecture

### 5.1 View-aware weapon profile

Introduce a view/profile layer shared by the app and add-on:

```csharp
enum WeaponView { ThirdPerson, FirstPerson }
record WeaponSocketProfile(
    WeaponView View,
    string BaseBone,           // R_WeaponPoint for 3P; FP camera/weapon bone for 1P
    Matrix4x4 Calibration,     // computed or per-skin override
    bool UseCameraSpace,       // true for 1P
    float Scale);
```

- **3P**: base bone `R_WeaponPoint`; orientation from gun muzzle/barrel to agent aim/right-hand forward.
- **1P**: camera-space socket under the FP `Camera` bone; orientation from muzzle to camera forward; position from
  the right-hand/grip relationship.
- Explicit `WeaponView` in `BlenderExportSettings`/scene step; infer from `agent:TP`/`agent:FP` when possible.

### 5.2 Data-driven calibration

At import time, for each gun:

1. Find the barrel axis from the gun skeleton:
   - `Muzzle`/`MuzzlePoint` bone or `BarrelSocket`; fallback to the longest axis of the gun mesh.
2. Desired forward:
   - 1P: FP camera forward.
   - 3P: agent weapon/aim forward or right-hand forward.
3. Compute the shortest rotation from barrel axis to desired forward; apply to the socket inverse matrix.
4. Place the gun so its grip (`Magazine_Main`/`Root`/grip landmark) is at `R_Hand`; for 1P, offset into the
   lower-right camera space.
5. Align the left hand to the gun’s `Left_Hand_Target`/foregrip. If the baked FP pose does not reach it, add a
   minimal hand IK/Child Of correction.
6. Cache the resulting profile by gun/skin + agent skeleton + view; use a per-skin override only when auto-alignment
   fails.

### 5.3 Chroma and level

- Carry the selected chroma and upgrade level through the export message.
- Export the selected chroma’s materials (`AK_Hellfire_v3` for the Gold reference) for the gun, magazine, RedDot and
  other attachments.
- Validate that no Standard-chroma material leaks into a Gold scene.

### 5.4 3P fallback

- Detect a dedicated 3P mesh when present; otherwise use the 1P mesh with a calibrated scale/orientation.
- Attach to `R_WeaponPoint`; validate hand fit and no floating parts.

### 5.5 Keep the animation library independent

Do not rebuild all PSAs for every visual iteration. Use:

- a small **parameterized calibration scene** (agent codename + skin asset + chroma/level),
- the existing 710-action library,
- final rebuild only after the socket/pose is accepted.

---

## 6. Test matrix

### Agents

- Tejo (`Cashew`) — initial fixture.
- Jett (`Wushu`) — different FP/TP proportions.
- Raze (`Clay`) — different body/FP arms.
- KAY/O (`Grenadier`) — mechanical/FP differences.
- One current/new agent from 13.11.

### Weapons/skins

- Primordium Vandal (`AK_Hellfire`) — Gold v3, Level 4, RedDot.
- A Phantom skin with a scope/level variant.
- Sheriff/Ghost sidearm.
- Operator/Outlaw sniper (scope).
- Shorty/Judge shotgun.
- Melee (knife).
- One gun buddy.

### Views/animations

For each pair, test at least:

- 1P idle, equip, fire, reload, inspect.
- 3P idle, equip, reload (`GNTP_` when present).
- Full-body `_UB`/`_LB` pair.
- One sequence/montage.
- Additive flagged separately.

Aim for a 10–15 scene matrix, not 745 × 745 combinations.

---

## 7. Phased implementation (small commits)

### Phase 0 — parameterized calibration harness

- CLI/scene takes agent path/codename, gun/skin path, chroma/level, view.
- Prints barrel·forward, right-hand/grip distance, left-hand/foregrip distance, scale.
- Runs first on Tejo + Primordium Gold; then Jett/Raze/KAY-O + a sidearm/rifle.
- Commit: `test: add generic weapon calibration harness`.

### Phase 1 — view-aware attachment

- Add `WeaponView`/profile to export data.
- Implement 1P camera-space socket and 3P `R_WeaponPoint` path.
- No hardcoded per-skin angles.
- Commit: `feat: add view-aware weapon socket profiles`.

### Phase 2 — hand alignment

- Compose FP arm + GN gun clips.
- Align left hand to gun target; add minimal IK/constraint fallback.
- Commit: `feat: align 1P hands to the weapon`.
- Test across the agent/weapon matrix.

### Phase 3 — chroma/level

- Carry and export selected chroma/level.
- Gold v3 reference materials; attachment overrides.
- Commit: `feat: export selected chroma and upgrade level`.

### Phase 4 — 3P calibration/fallback

- Auto-orient 3P weapon; detect optional 3P mesh; fallback to 1P.
- Commit: `feat: calibrate 3P weapon attachment`.

### Phase 5 — rebuild fixtures

- Rebuild Tejo/Primordium demo/1P/all-animations as the reference package.
- Run the 10–15 scene matrix and render previews.
- Commit: `test: rebuild generic weapon fixture matrix`.

### Phase 6 — regression and docs

- 710 actions fake-user check, action slot/NLA, full-body/sequence/additive.
- No missing textures; portable packed blend.
- Update `KNOWN_ISSUES.md`, README, and this plan.
- Commit: `test: validate generic weapon/agent matrix`.

---

## 8. Acceptance criteria

### Numeric

- `dot(barrel_dir, forward) > 0.98` for 1P and 3P.
- Right-hand/grip distance `< 3 cm`; left-hand/foregrip `< 5 cm` (or documented IK tolerance).
- Gun scale within 2–3% of reference.
- No floating magazine/scope/attachment; all attachment constraints valid.
- Gold materials present; no Standard-chroma material in the Gold scene.
- 710 actions present with fake users; matrix scenes pass.

### Visual

- 1P: lower-right receiver, barrel toward crosshair, hands on grip/foregrip.
- 3P: natural right-hand grip, correct orientation/scale.
- Side-by-side reference check for Tejo + Primordium Gold and at least 5 other pairs.

---

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Different agents/skeletons behave differently | Per-skeleton profile + matrix testing; cache |
| Gun landmark names vary | Discover `Muzzle`/`Barrel`/grip/left-hand by name patterns; fallback to mesh axes |
| FP pose doesn’t reach the foregrip | Minimal hand IK/correction; per-agent fallback |
| No 3P mesh | Detect and fall back to 1P mesh; document |
| Chroma/attachment materials vary | Export selected chroma/level; validate material paths |
| Blender 5 action slot/NLA | Always set slots, fake users; tests |
| Rebuilding 710 actions is slow | Calibration scene first, final rebuild only |
| CUE4Parse scope | No parser changes; app/add-on only |

---

## 10. Deliverables

- Generic `WeaponView`/socket profile implementation in app/add-on.
- Parameterized calibration harness.
- 10–15 scene test matrix across agents/weapons.
- Rebuilt Tejo/Primordium reference package + previews (first fixture only).
- Generic test matrix across agents/weapons/categories.
- Numeric/visual validation report.
- Updated docs and prompts (`prompts/GOAL_PROMPT.md`, `prompts/PHASE_PROMPT.md`).

---

## 11. References

- `ValorantPortingBlender/__init__.py`: `WEAPON_SOCKET_BONE` (1035), `WEAPON_SOCKET_ROTATION` (1037),
  `attach_to_bone` (1060), `add_first_person_camera` (776).
- `ValorantPorting/Export/ExportHelpers.cs`: only `Weapon 1P` / `Weapon 1P Cosmetic` (420-421).
- `ValorantPorting/ViewModels/MainViewModel.Scene.cs`: `agent:TP`/`agent:FP`/`gun` targets (379-445).
- CUE4Parse probe: FP/TP skeletons 0 sockets; gun skeleton 7 sockets; no 3P Hellfire mesh.
- Blender measurements: `R_WeaponPoint`/`R_Hand`/`L_Hand`/`Muzzle`/`Left_Hand_Target` above.
- Community FPS rig practice: camera-space weapon root + right hand to weapon + left hand to foregrip.
