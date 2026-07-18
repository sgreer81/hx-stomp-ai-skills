#!/usr/bin/env python3
"""Look up HX Stomp blocks in the bundled catalog (references/master_blocks.json).

The catalog is ~2.3 MB — use this script instead of reading the file.

Usage:
  python3 blocks.py categories
  python3 blocks.py list <category-or-substring>     # e.g. "reverb", "dynamics", "amp"
  python3 blocks.py find <name-substring>            # search all blocks by display name or symbolicID
  python3 blocks.py show <symbolicID-or-name>        # full parameter details for one block

`show` prints each parameter's hlx_key (the JSON key to use in the .hlx file), its display
range/unit, default, and the STORED-VALUE convention hint (see references/hlx-format.md §3).
"""
import json
import os
import sys

CATALOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "master_blocks.json")


def load():
    data = json.load(open(CATALOG))
    blocks = data["blocks"] if isinstance(data, dict) and "blocks" in data else data
    # de-dup by symbolicID, keep first
    seen, out = set(), []
    for b in blocks:
        sid = b.get("symbolicID")
        if sid and sid not in seen:
            seen.add(sid)
            out.append(b)
    return out


def stored_hint(p):
    unit, lo, hi = p.get("unit"), p.get("min"), p.get("max")
    t = p.get("type")
    if t == "toggle":
        return "store as boolean (false=first option, true=second)"
    if t == "enum":
        return "store as integer (see options; verify against a real preset if critical)"
    if unit == "%":
        return "store as fraction 0-1 (display% / 100)"
    if unit == "dB":
        return "store in real dB (e.g. -2.5, 0.0, 4.5)"
    name = (p.get("name") or "").lower()
    if isinstance(hi, (int, float)):
        if lo == 0 and hi == 10:
            return "0-10 knob: store display value / 10"
        if hi >= 400:
            return "frequency: store real Hz"
        if any(w in name for w in ("time", "predelay", "delay")) and hi <= 8:
            return "time: store real seconds"
    if "q" == name.strip()[-1:] or "q" in name.split():
        return "store real Q value (e.g. 0.707)"
    return "store display value as-is (verify in references/hlx-format.md §3)"


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    blocks = load()
    cmd = args[0]
    if cmd == "categories":
        cats = {}
        for b in blocks:
            cats[b.get("category", "?")] = cats.get(b.get("category", "?"), 0) + 1
        for c, n in sorted(cats.items()):
            print(f"{c}  ({n} blocks)")
    elif cmd == "list" and len(args) > 1:
        q = args[1].lower()
        for b in blocks:
            if q in (b.get("category", "") + " " + b.get("subcategory", "")).lower():
                d = b.get("dsp", {})
                print(f"{b['symbolicID']:42s} {b.get('name',''):24s} "
                      f"dsp mono={d.get('mono')} stereo={d.get('stereo')}")
    elif cmd == "find" and len(args) > 1:
        q = args[1].lower()
        for b in blocks:
            if q in b.get("name", "").lower() or q in b.get("symbolicID", "").lower() \
               or q in (b.get("based_on") or "").lower():
                print(f"{b['symbolicID']:42s} {b.get('name',''):24s} [{b.get('category','')}]"
                      + (f"  based on: {b['based_on']}" if b.get("based_on") else ""))
    elif cmd == "show" and len(args) > 1:
        q = args[1].lower()
        hits = [b for b in blocks if q == b.get("symbolicID", "").lower()
                or q == b.get("name", "").lower()]
        if not hits:
            hits = [b for b in blocks if q in b.get("symbolicID", "").lower()
                    or q in b.get("name", "").lower()][:3]
        for b in hits:
            d = b.get("dsp", {})
            io = b.get("io", {})
            print(f"== {b['symbolicID']}  ({b.get('name')})  [{b.get('category')}]")
            print(f"   dsp: mono={d.get('mono')}% stereo={d.get('stereo')}%  routing={io.get('routing')}"
                  + (f"  based on: {b['based_on']}" if b.get("based_on") else ""))
            for p in b.get("parameters", []):
                rng = f"{p.get('min')}..{p.get('max')}" if p.get("min") is not None else \
                      "/".join(p.get("options", [])) if p.get("options") else ""
                print(f"   {p.get('hlx_key', '?'):20s} display '{p.get('name')}' "
                      f"default={p.get('default')} range={rng} unit={p.get('unit') or '-'}")
                print(f"   {'':20s} -> {stored_hint(p)}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
