#!/usr/bin/env python3
"""Validate a .hlx preset before delivering it.

Usage: python3 validate_preset.py <preset.hlx>

Checks: JSON parses, structure matches the bundled JSON schema, every @model exists in the
block catalog, parameter keys match the catalog, value styles look like native units
(catches the "normalized 0-1 by mistake" bug), HX Stomp limits (16-char name, 3 snapshots,
8 blocks, single DSP), and estimated DSP budget.

Exit code 0 = OK (warnings allowed), 1 = hard errors. Fix all ERRORs; read WARNs critically.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, "..", "references", "hlx.schema.json")
CATALOG = os.path.join(HERE, "..", "references", "master_blocks.json")

STOMP_DEVICES = {2162694: "HX Stomp", 2162695: "HX Stomp XL"}
ALL_DEVICES = {2162689, 2162690, 2162692, 2162693, 2162694, 2162695}

errors, warns = [], []
err = errors.append
warn = warns.append


def check_value_style(bkey, model, pk, val, pdef):
    """Catch display-vs-stored unit mistakes (see references/hlx-format.md §3)."""
    if pdef is None or not isinstance(val, (int, float)) or isinstance(val, bool):
        return
    unit, lo, hi = pdef.get("unit"), pdef.get("min"), pdef.get("max")
    t = pdef.get("type")
    name = f"{bkey}.{pk} ({model})"
    if t in ("toggle",):
        warn(f"{name}: toggle stored as number {val}; expected boolean")
    elif t == "enum":
        if isinstance(val, float) and not float(val).is_integer():
            warn(f"{name}: enum stored as non-integer {val}")
    elif unit == "%":
        if val > 1.0:
            err(f"{name}: percent param stored as {val}; must be a 0-1 fraction ({val}% -> {val/100})")
    elif unit == "dB":
        if not -120 <= val <= 20:
            warn(f"{name}: dB value {val} outside plausible range")
    elif isinstance(hi, (int, float)):
        if lo == 0 and hi == 10 and val > 1.0:
            err(f"{name}: 0-10 knob stored as {val}; store display/10 (e.g. knob 4.2 -> 0.42)")
        elif hi >= 400 and 0 < val <= 1.5:
            warn(f"{name}: frequency param stored as {val}; expected real Hz (did you normalize?)")


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]

    try:
        preset = json.load(open(path))
    except Exception as e:
        print(f"ERROR: not valid JSON: {e}")
        sys.exit(1)

    # Schema validation (structural)
    try:
        import jsonschema
        try:
            jsonschema.validate(preset, json.load(open(SCHEMA)))
        except jsonschema.ValidationError as e:
            err(f"schema: {e.message} at {'/'.join(str(p) for p in e.absolute_path)}")
    except ImportError:
        warn("jsonschema not installed (pip install jsonschema --break-system-packages); structural check skipped")

    data = preset.get("data", {})
    tone = data.get("tone", {})
    dev = data.get("device")
    if dev not in ALL_DEVICES:
        err(f"unknown device id {dev}")
    is_stomp = dev in STOMP_DEVICES

    name = data.get("meta", {}).get("name", "")
    if len(name) > 16:
        err(f"preset name '{name}' is {len(name)} chars; max 16")

    # Catalog checks
    cat = json.load(open(CATALOG))
    blocks = cat["blocks"] if isinstance(cat, dict) and "blocks" in cat else cat
    byid = {}
    for b in blocks:
        byid.setdefault(b.get("symbolicID"), b)

    dsp_cost = 0.0
    n_blocks = 0
    block_keys = {"dsp0": set(), "dsp1": set()}
    for dsp in ("dsp0", "dsp1"):
        for k, v in tone.get(dsp, {}).items():
            if not k.startswith("block"):
                continue
            n_blocks += 1
            block_keys[dsp].add(k)
            model = v.get("@model")
            entry = byid.get(model)
            if entry is None:
                err(f"{dsp}.{k}: @model '{model}' not in catalog — likely a typo/hallucinated ID")
                continue
            params = {p.get("hlx_key"): p for p in entry.get("parameters", [])}
            for pk, val in v.items():
                if pk.startswith("@"):
                    continue
                if pk not in params:
                    warn(f"{dsp}.{k} ({model}): param '{pk}' not in catalog (catalog may be incomplete)")
                else:
                    check_value_style(f"{dsp}.{k}", model, pk, val, params[pk])
            d = entry.get("dsp", {})
            stereo = bool(v.get("@stereo"))
            cost = d.get("stereo") if stereo and d.get("stereo") else d.get("mono") or d.get("stereo") or 0
            dsp_cost += cost or 0

    if is_stomp:
        if tone.get("dsp1"):
            err("HX Stomp is single-DSP: dsp1 must be {}")
        if n_blocks > 8:
            err(f"{n_blocks} blocks; HX Stomp max is 8 (fw 3.0+)")
        for sn in ("snapshot3", "snapshot4", "snapshot5", "snapshot6", "snapshot7"):
            if sn in tone:
                err(f"{sn} present; HX Stomp supports only snapshot0-snapshot2")
    if dsp_cost > 95:
        warn(f"estimated DSP load ~{dsp_cost:.0f}% (>95%) — preset may refuse to load blocks")

    # Cross-reference snapshots and footswitches against actual blocks
    for sn in ("snapshot0", "snapshot1", "snapshot2"):
        for dsp, states in tone.get(sn, {}).get("blocks", {}).items():
            for bk in states:
                if bk.startswith("block") and bk not in block_keys.get(dsp, set()):
                    warn(f"{sn} references {dsp}.{bk} which doesn't exist")
    for dsp, fss in tone.get("footswitch", {}).items():
        for bk, fs in fss.items():
            if bk.startswith("block") and bk not in block_keys.get(dsp, set()):
                warn(f"footswitch references {dsp}.{bk} which doesn't exist")
            idx = fs.get("@fs_index")
            if is_stomp and isinstance(idx, int) and idx > 3:
                warn(f"footswitch {dsp}.{bk}: @fs_index {idx} — HX Stomp has FS1-FS3")

    # Positions unique per dsp/path
    for dsp in ("dsp0", "dsp1"):
        seen = {}
        for k, v in tone.get(dsp, {}).items():
            if k.startswith("block"):
                key = (v.get("@path", 0), v.get("@position"))
                if key in seen:
                    err(f"{dsp}: {k} and {seen[key]} share @path/@position {key}")
                seen[key] = k

    for e in errors:
        print("ERROR:", e)
    for w in warns:
        print("WARN: ", w)
    if not errors and not warns:
        print("OK: preset passed all checks")
    elif not errors:
        print(f"OK with {len(warns)} warning(s)")
    print(f"(estimated DSP load: ~{dsp_cost:.0f}%, blocks: {n_blocks}, name: '{name}')")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
