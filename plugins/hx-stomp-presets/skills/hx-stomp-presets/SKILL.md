---
name: hx-stomp-presets
description: >
  Create and modify Line 6 HX Stomp presets as importable .hlx files. Use this skill
  whenever the user mentions the HX Stomp, HX Stomp XL, Helix, HX Edit, a .hlx file, or
  asks for a guitar/bass tone, patch, or preset for Line 6 hardware — including "make me
  a preset", "build me a tone like this artist/song", "add a delay to my preset", "change the
  reverb", "set up snapshots", or "assign a footswitch". Trigger even if they only describe
  the sound they want ("warm ambient pad tone for my Stomp") without saying "preset" or
  ".hlx". Handles new presets from scratch, edits to uploaded presets, block selection,
  DSP budgeting, snapshots, and footswitch assignments.
---

# HX Stomp Preset Builder

Produce ready-to-import Line 6 `.hlx` preset files. The format is fussy — model IDs must
match Line 6's internal names exactly and parameter values use per-type unit conventions —
so this skill routes everything through the bundled catalog and validator instead of memory.

## Bundled resources

- `references/hlx-format.md` — the .hlx JSON format: structure, validated parameter unit
  conventions, snapshots, footswitches. **Read this before writing or editing any preset.**
- `references/master_blocks.json` — catalog of ~600 blocks (symbolic IDs, parameters, DSP
  cost). 2.3 MB — never read it directly; query it with `scripts/blocks.py`.
- `references/hlx.schema.json` — JSON Schema used by the validator.
- `scripts/blocks.py` — look up blocks and parameters (`categories` / `list` / `find` / `show`).
- `scripts/validate_preset.py` — run on every finished file before delivering.
- `assets/template.hlx` — validated HX Stomp skeleton (correct input/output/split/join
  blocks, empty chain). Always start new presets from this file.

## Workflow

### 1. Understand the request

For a **new preset**, make sure you know: the instrument and pickup type, where the output
goes (PA/FRFR/interface → use amp+cab or no amp for acoustic; into a real amp → preamp
only, no cab), mono or stereo, firmware version if the user knows it, and how they want to
control it (stomp footswitches vs snapshots). Ask only for what's missing and genuinely
affects the build — one short round of questions, not an interview. If the user is absent
or says "just build it", choose sensible defaults and state them.

For a **modification**, get the .hlx file, read it, and follow §9 of
`references/hlx-format.md`: minimal edits, preserve everything you don't understand.

If the tone references an artist or song, research the real rig first (web search:
"<artist> rig rundown", helixhelp.com for model equivalents), then map gear to blocks via
`scripts/blocks.py find <gear name>` — the catalog's `based_on` field names the real
hardware each model copies.

### 2. Design the signal chain

Sketch the chain before touching JSON: which blocks, in what order, which are on by
default, what each footswitch/snapshot should do. Keep it to what the tone needs — every
block costs DSP (catalog lists measured percentages; stay under ~95%, and remember stereo
roughly doubles cost). Order conventions and HX Stomp limits (8 blocks, 3 snapshots,
3 footswitches, single DSP) are in `references/hlx-format.md`.

### 3. Look up every block — never guess IDs

For each block in the design:

```bash
python3 scripts/blocks.py find "tape delay"     # find candidates
python3 scripts/blocks.py show HD2_DelayTransistorTape   # exact params + unit hints
```

`show` prints each parameter's `hlx_key` (the exact JSON key), display range, and how the
value must be stored. A hallucinated `@model` or parameter key is the number-one way these
files break, and it fails silently — HX Edit just drops the block.

### 4. Write the file

Copy `assets/template.hlx`, set the preset name (**max 16 chars**), then add `block0`…`blockN`
to `dsp0` per the format reference. The critical part is §3 of `references/hlx-format.md`:
values are stored in native units (Hz as Hz, dB as dB, % as 0–1 fraction, 0–10 knobs ÷10,
seconds as seconds) — *not* uniformly normalized, whatever other docs claim. Add snapshots
and footswitch assignments if the user wants them (§6–7).

### 5. Validate, then deliver

```bash
python3 scripts/validate_preset.py "My Preset.hlx"
```

Fix every ERROR (they mean the import will break or lie); judge WARNs on their merits.
Then deliver the file with a short human-readable preset map: the chain in order, what
each footswitch/snapshot does, and 2–3 suggested first tweaks (the user will always adjust
by ear — tell them where to start). Import instructions: HX Edit → right-click a preset
slot → Import.

## Judgment notes

- Delay/reverb mix conventions: 15–25% subtle/live, 30–50% ambient. Boosts: a Gain block
  at +3 to +6 dB, `@enabled: false`, on a footswitch — this is the standard "louder for
  lead/chorus" pattern.
- Acoustic instruments direct to PA: no amp/cab blocks; compressor + parametric EQ
  (low cut ~80 Hz, notch boxiness ~300–400 Hz, tame piezo quack ~3 kHz) + effects.
- For blocks the catalog lacks or odd firmware questions, helixhelp.com is the reliable
  community reference.
- If the user asks for more than 8 blocks or >95% DSP, say what doesn't fit and propose
  what to cut rather than silently dropping things.
