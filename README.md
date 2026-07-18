# HX Stomp AI Skills

AI skills that teach Claude to build and modify **Line 6 HX Stomp** presets as ready-to-import `.hlx` files.

Ask for a tone in plain English — *"build me an Edge-style dotted-eighth delay preset"*, *"add a boost footswitch to my acoustic patch"*, *"swap the hall reverb for a plate"* — and get back a `.hlx` file you import via HX Edit (right-click a preset slot → Import).

## What's inside

**`hx-stomp-presets`** — the preset builder skill:

- **Validated .hlx format reference** — the JSON structure, snapshots, footswitch assignments, and (critically) the parameter unit conventions, verified against real presets that load in HX Edit. Values are stored in native units (Hz as Hz, dB as dB, percentages as 0–1 fractions, 0–10 knobs ÷10) — not the uniformly-normalized floats some docs claim.
- **Full block catalog** (~600 blocks) with Line 6's internal symbolic IDs, per-parameter keys and ranges, and measured DSP cost — plus a lookup script so the model never guesses a block ID (hallucinated IDs are the #1 way generated presets silently break).
- **Validator script** — checks structure against a JSON schema, verifies every block and parameter against the catalog, catches unit mistakes, and enforces HX Stomp limits (16-char names, 3 snapshots, 8 blocks, single DSP, ~95% DSP budget).
- **Known-good template** with the exact HX Stomp input/output/routing blocks.

In benchmark testing, Claude with this skill passed 24/24 format checks; without it, generated presets contained invented block IDs, wrong device IDs, and unit errors that break import.

## Install

### Claude Code

Add the marketplace and install the plugin:

```
/plugin marketplace add sgreer81/hx-stomp-ai-skills
/plugin install hx-stomp-presets@hx-stomp-ai-skills
```

Or copy the skill directly (no plugin system needed):

```bash
git clone https://github.com/sgreer81/hx-stomp-ai-skills.git
cp -r hx-stomp-ai-skills/plugins/hx-stomp-presets/skills/hx-stomp-presets ~/.claude/skills/
```

### Cowork (Claude desktop app)

Either install the plugin from this marketplace (Settings → Plugins → add marketplace `sgreer81/hx-stomp-ai-skills`), or download [`dist/hx-stomp-presets.skill`](dist/hx-stomp-presets.skill) and attach it to a Cowork chat — the file card shows a **Save skill** button.

## Usage examples

- "Create an HX Stomp preset for a worship acoustic rhythm tone with reverb and delay, and a boost on a footswitch for choruses"
- "Build me an ambient swell patch — shimmer reverb, long delay, auto-swell, mono rig"
- "Here's my preset file — drop the delay mix to 15% and change the boost to +3 dB"
- "What's the closest HX Stomp block to a Klon Centaur, and how much DSP does it cost?"

The skill asks about your rig (instrument, output destination, mono/stereo, firmware) when it matters, validates every file before handing it over, and includes a human-readable preset map with suggested first tweaks.

## Compatibility

Built and tested against HX Stomp firmware 3.80 preset format (`version: 6`, HX Edit 3.x). Presets import on any 3.x firmware when the blocks used exist in that version. HX Stomp XL works too (the skill sets the right device ID).

## Credits

- Block catalog and JSON schema derived from [Xjwmx/hx_stomp_claude_skill](https://github.com/Xjwmx/hx_stomp_claude_skill) (public domain), with the schema extended for 8-block chains and the parameter-storage conventions corrected against real-world preset files.
- Format cross-validated against presets from [EmmanuelBeziat/helix-presets](https://github.com/EmmanuelBeziat/helix-presets).

Not affiliated with Line 6 or Yamaha Guitar Group. HX Stomp, Helix, and HX Edit are trademarks of their respective owners.

## License

MIT — see [LICENSE](LICENSE).
