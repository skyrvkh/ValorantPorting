# Tejo + Primordium Vandal animation test

> **Scope:** Tejo + Primordium Vandal is the first **example/reference fixture**, not a special case. The socket,
> orientation, FP/GN composition and chroma lessons apply to every agent and gun in the pak files. The generic
> remediation plan is `plan.md`; the reusable prompts are in `prompts/`.

Date: 2026-12-10  
Game: VALORANT 13.11, local PC install  
Parser: CUE4Parse `6d8799ac` used read-only (no CUE4Parse changes, branches or commits)  
Mappings: local UsmapGen mapping for the installed 13.11 executable

## Assets

| Item | Internal asset |
|---|---|
| Tejo | `ShooterGame/Content/Characters/Cashew/Cashew_PrimaryAsset` |
| Primordium Vandal | `ShooterGame/Content/Equippables/Guns/Rifles/AK/Hellfire/AK_Hellfire_PrimaryAsset` |

## Coverage

| Group | Target | Total | Exported |
|---|---|---:|---:|
| Tejo 3P + shared core | `agent:TP` | 364 | 364 |
| Tejo 1P arms + shared core | `agent:FP` | 34 | 33 |
| Tejo character select | `agent:CS` | 5 | 5 |
| Tejo abilities | agent/ability | 340 | 333 |
| Primordium/base Vandal (visible) | `gun` | 7 | 7 |
| Hellfire FP-arm montages (non-Lv3) | `agent:FP` | 3 | 3 |
| **Total** | | **753** | **745** |

The 8 export failures are additive animations measured against their own first pose: the game files do not
keep the base pose, so the app correctly refuses to write a broken PSA.

## Blender validation (5.2.2)

- **710/710 applicable clips applied successfully**.
- **613/613 intended combinations passed**:
  - 610 Tejo TP clips with the Vandal reload active on the attached gun.
  - 3 Hellfire 1P-arm clips re-tested with the gun attached to the 1P arms (the initial 3 “failures” were
    a test-target error: `FP_` montages are 1P arm animations, not gun-skeleton animations).
- Rig checks:
  - Gun constrained to `R_WeaponPoint`.
  - Tejo FP/TP/CS rigs all imported.
  - Full-body `_UB`/`_LB` pairs merged into one action.
  - Agent + gun timeline union covers the longer action.
- 35 `AB_`/`ABTP_` ability-prop clips were exported but need their ability prop rigs; they were not applied in
  this scene.
- The full validation scene was saved; the PSAs and CSV are the complete animation library.

## Weapon attachment calibration (2026-12-10)

The first hold diagnosis was wrong because it compared **wrists** and measured a stale reload pose. The rig's wrist
is ~10 cm behind the trigger; the fingers are the contact points. Re-measured with the new add-on:

| Metric | 1P | 3P |
|---|---:|---:|
| barrel dot forward | **1.0000** | **1.0000** |
| trigger → nearest right finger | **0.0171 m** (`R_Index1`) | **0.0001 m** (`R_Middle1`) |
| foregrip → nearest left finger | **0.0313 m** (`L_Middle1`) | **0.0001 m** (`L_Middle1`) |
| gun scale | 1.0 | 1.0 |

- **1P:** `R_WeaponPoint` is the correct hand socket. The gun's barrel is aligned to the camera and its grip is moved
  into the right hand; the baked FP arm pose then puts the index/middle fingers on it.
- **3P:** Tejo's `TP_Core_Idle` is an unarmed body pose, so the gun floated ~30 cm in front of the hands. The new
  calibration keeps it on the torso-relative `MasterWeapon` socket and solves both arms with chain-3 IK; the middle
  fingers land on the trigger and foregrip, and the IK targets are parented to the gun so they follow its animations.
- Validated blends:
  `F:\tests\Tejo_Primordium_Vandal\Calibration\Tejo_Primordium_1P_Fixed.blend` and
  `..._3P_Fixed.blend`. A small rebuilt demo/1P pair with fresh previews is in
  `F:\tests\Tejo_Primordium_Vandal\Rebuild_20261210\`. The earlier demo/1P/all-animations blends predate this
  calibration and are stale.
- Calibration harness: `tests/calibration/measure_weapon.py`; builders: `tests/calibration/build_fixture.py` and
  `tests/calibration/rebuild_demo.py`.
- The table is the idle hold. Reload/equip/inspect intentionally move the hands/gun; validate them as transitions.

## Local artifacts (this machine)

`%TEMP%\opencode\tejo-fixture`:

- `Assets/ShooterGame/Content/...` — PSK/PSKX/PSA files.
- `scene.json` — Tejo (FP/TP/CS) + Primordium Vandal scene.
- `fixture-animations.json` / `.csv` — all clips, targets, paths and status.
- `extra-animations.json` — three non-Lv3 Hellfire FP-arm montages.
- `tejo-primordium-full.blend` — validation scene.
- `blender-validation.json`, `blender-fp-validation.json`, `blender-validation-final.json`.
- `README.md` — fixture usage notes.

The installed Blender 5.2 add-on was replaced with the fixed local build
(`%APPDATA%\Blender Foundation\Blender\5.2\scripts\addons\ValorantPortingBlender`); the previous copy is backed
up in `%TEMP%\opencode\blender-addon-backup-20261210`.

## Known gaps

These are properties of the current generic pipeline, not Tejo/Primordium-only cases:

- Additive clips cannot be exported standalone by design; use them as layers over a base animation.
- The old `Tejo_Primordium_Vandal_Demo/1P/AllAnimations` blends predate the 1P/3P hold calibration; use the
  `Calibration\*_Fixed.blend` files or rebuild the package (Phase 5).
- The fixture uses the Standard chroma; the generic pipeline already carries the selected chroma/level, but the
  fixture must be re-exported with Gold v3 selected for the reference image.
- Tejo's scene fixture contains FP/TP/CS models together; a 1P/3P scene should export only the model it animates, or
  the unused models overlap in renders (the `Calibration` builder hides them explicitly).
- Ability-prop rigs (35 clips) are not part of this scene; the PSAs are available for a separate ability test.
- PSK/PSA are Unreal-native. For Unity, import the Blender scene/FBX route; the CSV preserves clip names and
  grouping.
- Game assets are Riot Games property and are not committed to the repository; this was a local test fixture.
