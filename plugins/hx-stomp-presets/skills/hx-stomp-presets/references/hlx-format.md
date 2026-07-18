# The .hlx Preset Format — Validated Conventions

A `.hlx` file is plain JSON. HX Edit imports it via right-click on a preset slot → Import.
Everything below was validated against real preset files that load in HX Edit — follow it
exactly, because a single wrong value style can make a preset import with silent garbage
settings.

## Table of contents

1. File skeleton and required fields
2. Device IDs and firmware versions
3. Parameter value conventions (CRITICAL — most common source of broken presets)
4. Effect block structure
5. Input / output / split / join blocks
6. Snapshots
7. Footswitch assignments
8. Global parameters and topologies
9. Modifying an existing preset

---

## 1. File skeleton and required fields

Top level:

```json
{
  "version": 6,
  "schema": "L6Preset",
  "meta": { "original": 0, "pbn": 0, "premium": 0 },
  "data": {
    "meta": { "name": "Preset Name", "application": "HX Edit" },
    "device": 2162694,
    "device_version": 43057152,
    "tone": { "global": {...}, "dsp0": {...}, "dsp1": {}, ... }
  }
}
```

- `version` is always `6` for HX Edit 3.x. `schema` is always `"L6Preset"`.
- `data.meta.name` is the preset name — **max 16 characters** or the device truncates/rejects it.
- `dsp1` is `{}` on HX Stomp (single-DSP device). Never place blocks there.
- A ready-made skeleton lives in `assets/template.hlx` — start from it rather than typing
  the boilerplate, because the input/output routing blocks must use exact HX Stomp model names.

## 2. Device IDs and firmware versions

| Device | `data.device` |
|---|---|
| Helix Floor | 2162689 |
| Helix Rack | 2162690 |
| Helix LT | 2162692 |
| HX FX | 2162693 |
| **HX Stomp** | **2162694** |
| HX Stomp XL | 2162695 |

`device_version` encodes firmware: `43057152` = 3.80. Newer firmware imports older presets,
so 43057152 is a safe value for any 3.x target. If the user is on older 3.x firmware, avoid
blocks introduced after their version (check helixhelp.com if unsure when a model shipped).

## 3. Parameter value conventions — CRITICAL

Some documentation floating around claims all values are normalized 0.0–1.0 floats.
**Real preset files show this is wrong.** Values are stored in *native* units, which vary
by parameter type. Use the block catalog (`scripts/blocks.py show <block>`) to see each
parameter's unit and display range, then apply these rules:

| Parameter type (from catalog) | Stored as | Example |
|---|---|---|
| Frequency (Hz — ranges like 20–495, 500–20100) | Real Hz | `"MidFreq": 350.0`, `"HighCut": 6000.0` |
| Gain / level in dB (unit "dB") | Real dB | `"Gain": 4.5`, `"MidGain": -2.5`, `"Level": 0.0` |
| Percent (unit "%", range 0–100) | Fraction 0–1 | `"Mix": 0.2` = 20%, `"Feedback": 0.28` = 28% |
| 0–10 knob (min 0, max 10, no unit) | Value ÷ 10 | `"PeakReduction": 0.42` = 4.2 on the knob |
| Time in seconds (Time, Predelay, Delay) | Real seconds | `"Time": 0.38` = 380 ms |
| Q values | Real Q | `"LowQ": 0.707` |
| Toggle (Off/On) | Boolean | `"TempoSync1": false`, `"Type": false` |
| Enum (list of options) | Integer | `"SyncSelect1": 6` |

Cross-checks from real working presets: an LA Studio Comp with Emphasis knob at 0.9 stores
`"Emphasis": 0.09`; a Gain block boosting 4.5 dB stores `"Gain": 4.5`; a parametric EQ cutting
2.5 dB at 350 Hz stores `"MidGain": -2.5, "MidFreq": 350.0`.

**Note sync enum values** (`SyncSelect1` when `TempoSync1` is true): `6` = 1/4 note,
`8`/`9` ≈ dotted 8th territory, `11` = 1/2 note. When the exact division matters, prefer
`TempoSync1: false` with an explicit `Time` in seconds — it is unambiguous and the user can
still switch to sync on the device.

## 4. Effect block structure

Blocks live in `tone.dsp0` as `block0` … `block7` (max 8 blocks on fw 3.0+, 6 is a safe
conservative count; DSP budget usually runs out before slots do).

```json
"block2": {
  "@model": "HD2_VolPanGain",
  "@enabled": false,
  "@position": 2,
  "@path": 0,
  "@stereo": false,
  "@type": 0,
  "@no_snapshot_bypass": false,
  "Gain": 4.5
}
```

- `@model` — the block's `symbolicID` from the catalog. **Never guess this**; look it up with
  `scripts/blocks.py`. A wrong ID makes HX Edit drop the block or refuse the import.
- `@position` — 0-based slot order in the chain; must be unique and sequential-ish.
- `@path` — 0 for path A (always, on single-path presets).
- `@stereo` — include only for blocks that support both mono and stereo (`routing:
  mono_or_stereo` in the catalog). Omit for stereo-only Legacy blocks (e.g. `HD2_ReverbHall`).
- `@type` — UI hint: `0` for dynamics/EQ/gain, `7` for delay/reverb, `1` for amps, `5` for IRs.
- `@trails` — on delay/reverb blocks, `true` lets tails ring out after bypass.
- `@enabled: false` creates a block that sits in the chain switched off (classic for boosts).
- Include every catalog parameter explicitly rather than trusting device defaults.

DSP budget: each catalog entry lists a measured `dsp` percentage (mono/stereo). Keep the
sum under ~95% of one chip. Stereo roughly doubles cost — use mono variants unless the rig
is actually stereo.

Block-order conventions (worth following unless the user asks otherwise): wah/fuzz first,
compressor early, drive before amp, amp+cab mid-chain, EQ where it does its job (pre-amp
to shape input, post-amp to shape the result), modulation → delay → reverb last.

## 5. Input / output / split / join blocks

Copy these verbatim from `assets/template.hlx`. HX Stomp uses `HelixStomp_AppDSPFlowInput`
/ `HelixStomp_AppDSPFlowOutputMain` — Helix-floor model names will not work. `@input: 1` is
the main guitar input; `@output: 1` is Main L/R. `split`/`join` must be present even for a
single serial path (`@topology0: "A"`), where they are inert.

## 6. Snapshots

HX Stomp supports **exactly 3** snapshots (`snapshot0`–`snapshot2`). Never write
`snapshot3`+ into an HX Stomp preset.

```json
"snapshot1": {
  "@name": "Big Chorus",
  "@custom_name": true,
  "@valid": true,
  "@ledcolor": 0,
  "@tempo": 120,
  "@pedalstate": 0,
  "blocks": { "dsp0": { "block0": true, "block1": true, "block2": true } }
}
```

`blocks.dsp0.blockN` = `true` means the block is ON in that snapshot, `false` = bypassed.
List every block in every snapshot so states are explicit. Set `@valid: true` and
`@custom_name: true` when you name them, otherwise the device shows "SNAPSHOT n".

## 7. Footswitch assignments

Stored in `tone.footswitch`, keyed by DSP then block:

```json
"footswitch": {
  "dsp0": {
    "block2": {
      "@fs_enabled": true,
      "@fs_index": 2,
      "@fs_label": "Gain",
      "@fs_customlabel": "Boost",
      "@fs_ledcolor": 65408,
      "@fs_momentary": false,
      "@fs_primary": true
    }
  }
}
```

- `@fs_index` is 1-based: 1–3 on HX Stomp (FS3 is often tap/tuner in the user's global
  config, so prefer FS1/FS2 for stomps unless told otherwise).
- `@fs_label` should be the block's display name; `@fs_customlabel` is the user-facing label.
- `@fs_ledcolor` is a packed RGB int. Known-good values from real presets: `65408` (yellow),
  `67840` / `458496` / `8716032` (greens), `16723200` (red), `3277055` (blue), `13676288` (orange).
- Multiple blocks can share one `@fs_index` — one press toggles them all (set
  `@fs_primary: true` on only one of them).

## 8. Global parameters and topologies

`tone.global` requires `@model: "@global_params"` and `@topology0`. Topology `"A"` = single
serial path (the normal case). `"AB"`, `"Y"`, `"ABCD"` create split paths — blocks then use
`@path: 0/1` and the `split`/`join` blocks become active. `@tempo` sets preset BPM (matters
when any block has `TempoSync1: true`). `@guitarinputZ: 0` = Auto impedance (set `6` = 230kΩ
if a wah or fuzz is first in chain).

## 9. Modifying an existing preset

When the user provides a .hlx to modify:

1. Parse it and note the device ID — keep it unchanged (don't convert a Stomp XL preset to Stomp).
2. Make the **minimal** edit: change only the blocks/params/switches asked for.
3. Preserve every field you don't understand (`@cursor_*`, `variax`, `irUuidTable`,
   `controller`, `dt0`, `powercab0`, …) — HX Edit wrote them for a reason.
4. When swapping a block model, replace the whole parameter set with the new block's
   parameters (old keys don't carry over) but keep `@position`, `@path`, footswitch and
   snapshot references pointing at the same blockN key.
5. If a snapshot or footswitch section references a block you delete, remove those
   references too.
6. Re-validate before delivering.
