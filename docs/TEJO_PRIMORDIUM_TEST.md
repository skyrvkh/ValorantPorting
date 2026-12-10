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
- 1P weapon placement uses a fixed `R_WeaponPoint` transform; it needs the generic camera-space/landmark calibration
  described in `plan.md` before the result is in-game accurate.
- The fixture uses the Standard chroma; the generic pipeline must carry the selected chroma/level (Gold v3 for the
  reference image).
- Ability-prop rigs (35 clips) are not part of this scene; the PSAs are available for a separate ability test.
- PSK/PSA are Unreal-native. For Unity, import the Blender scene/FBX route; the CSV preserves clip names and
  grouping.
- Game assets are Riot Games property and are not committed to the repository; this was a local test fixture.
