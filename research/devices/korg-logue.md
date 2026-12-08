# Korg logue SDK platform (prologue, minilogue xd, NTS-1, NTS-1 mkII, NTS-3, drumlogue, microKORG2)

**Type:** Synths, a drum machine and an effects kit whose stock firmware is closed but which load user DSP "units" built with an official, open-source SDK.
**Reflash target:** **No (for the main firmware); Yes for plugin units.** The OS stays Korg's and closed. What you can replace is the oscillator, synth voice or effect running in a user slot.
**Best path:** Write logue SDK units (BSD-3 SDK, C/C++), aimed at the newer v2 platforms (NTS-1 mkII, NTS-3, microKORG2, drumlogue), where the unit catalog is still thin.

## What it runs

| Product | SDK | CPU (per SDK) | Unit format | How units load |
|---|---|---|---|---|
| prologue | v1.1.0 | Cortex-M4 | custom static ARM exec (`.prlgunit`) | Librarian app or `logue-cli` over USB-MIDI |
| minilogue xd | v1.1.0 | Cortex-M4 | `.mnlgxdunit` | Librarian / `logue-cli` |
| NTS-1 (mkI) | v1.1.0 | Cortex-M4 | `.ntkdigunit` | Librarian / `logue-cli` |
| NTS-1 mkII | v2.0.0 | Cortex-M7 (STM32H725) | dynamic ELF shared object | per SDK README |
| NTS-3 kaoss pad kit | v2.0.0 | Cortex-M7 (STM32H725) | dynamic ELF shared object | per SDK README |
| drumlogue | v2.0.0 | Cortex-A7 (Linux-class) | ELF `.drmlgunit` | USB mass storage, copy into `Units/Synths`, `Units/DelayFXs`, etc. |
| microKORG2 | v2.1.0 | Cortex-A7 | ELF `.mk2unit` | USB mass storage; editor and new loguecli marked "pending release" |

Source: platform table in the SDK README; per-platform READMEs (`platform/*/README.md`). The v1 build files define `STM32F401xC` for oscillators and `STM32F446xE` for effects on prologue/minilogue xd, and `STM32F446xE` on NTS-1 (these are compile-time defines in the Makefiles; they suggest, but do not prove, the actual silicon - unverified).

v1 units are binary compatible across prologue, minilogue xd and NTS-1 mkI if the SDK version matches (SDK README).

## Resource limits (hard evidence from the SDK)

- **prologue v1 linker scripts:** oscillator code+data in 32K SRAM; mod FX 6K SRAM + 128K SDRAM; delay/reverb 12K SRAM + 2432K SDRAM (`platform/prologue/dummy-*/ld/user*.ld`). Korg's prologue SDK FAQ also states the 32KB oscillator limit.
- **Oscillator UI:** up to 6 custom parameters plus the shape knob (prologue README; Korg FAQ calls this deliberate).
- **NTS-1 mkII:** osc 16 slots / ~48KB; modfx 16 / ~16KB (+256KB external); delfx and revfx 8 / ~24KB (+3MB) (`platform/nts-1_mkii/README.md`).
- **NTS-3:** genericfx 50 slots / ~32KB, 3MB external per runtime, 8 params with default mappings to the pad UI (`platform/nts-3_kaoss/README.md`).
- **microKORG2:** 32 slots per module type, osc ~48KB with only 8KB external; delay/reverb 1MB (`platform/microkorg2/README.md`).
- **drumlogue:** up to 24 params per unit, presets supported, fixed 48 kHz (`platform/drumlogue/README.md`).

## License, build, flash

- **License:** SDK is BSD-3-Clause (`LICENSE`, Copyright 2018 KORG INC). Units can be closed or paid; many are.
- **Build:** Makefile per project with GCC ARM (v1 used `gcc-arm-none-eabi-5_4-2016q3`), or the repo's Docker container for any platform. A web-based simulator (`websim/`) now exists for NTS-1 mkII and NTS-3 so DSP can be tested in a browser with no hardware (SDK README "What's New").
- **Flash:** No firmware flashing at all. Units are copied into slots (table above). Developer IDs are registered in `developer_ids.md` (about 50 entries).
- **Bricking risk:** essentially none - units load into a sandbox slot; the OS is untouched.

## Community and activity

- `korginc/logue-sdk`: about 1,065 stars, 368 forks, last push 2026-10-20 (GitHub API, checked 2026-12-07). Official Discord for support; Korg gives no technical support.
- **Unit Index** (korginc.github.io/logue-sdk/unit-index): the oscillator page lists roughly 119 units from 32 developers. Commercial vendors include Sinevibes, Tim Shoebridge, Dirtbox Synth, Platinum Audiolab, Staub Audio; large free sets come from Oleg Burdaev, Peter Allwin (MO2 series), boochow. Almost all oscillators target prologue/minilogue xd/NTS-1 mkI; only a handful target NTS-1 mkII and two developers (Frostmod, Daniel Majid) target microKORG2.
- The synth page (drumlogue) lists 21 units from 11 developers (boochow, cldmnky, Oleg Burdaev, Federico Gennari, FrostMod and others).
- Notable ports: `peterall/eurorack-prologue` (Mutable Instruments Plaits/Braids-derived oscillators for prologue/xd/NTS-1; 336 stars, last push 2020-07); `boochow/eurorack_drumlogue` (MI modules on drumlogue; 8 stars, last push 2024-10). Third-party browser: logue-sdk.vercel.app.

## Gaps and improvement ideas

1. **Thin v2 catalog.** NTS-1 mkII, NTS-3 (50 effect slots) and microKORG2 have far fewer units than the mkI generation, despite 2-3x more RAM and an M7/A7 CPU. Porting proven open DSP (MIT-licensed Mutable Instruments code: Rings, Elements, Clouds/Beads-style granular, Marbles-style random) to the v2 API is the most direct "better" path.
2. **NTS-3 effect library.** 50 generic FX slots with XY pad mapping is a natural home for performance effects (beat-repeat, spectral freeze, granular, tape stop). The official list shows few NTS-3 units (unit-index page did not list any under its NTS-3 heading when checked - unverified as complete).
3. **microKORG2 oscillators** that use the larger 48KB budget: wavetable with user-loaded tables, physical-modeling, vocal/formant.
4. **Tooling:** an open, cross-platform unit manager for the v2 devices (the microKORG2 editor and loguecli are listed as "pending release" in the SDK README).

## Effort estimate

Low to moderate. A first unit from the template is hours to days for someone comfortable with C DSP; the websim removes the hardware dependency for NTS-1 mkII/NTS-3. A quality port of a large MI engine within the size limits is a few weeks. Testing on real hardware is ultimately needed for CPU-load and UI checks, which the owner cannot do.

## Verdict

Not a reflash target (core OS closed), but the most practical "better firmware" platform in this group for someone without hardware: official SDK, permissive license, browser simulator, sandboxed loading, and an under-served newer generation of devices.

## Provenance

- SDK repo and README (cloned shallow 2026-12-07, HEAD dated 2026-10-20): https://github.com/korginc/logue-sdk
- Per-platform READMEs: https://github.com/korginc/logue-sdk/tree/main/platform
- prologue linker scripts: https://github.com/korginc/logue-sdk/tree/main/platform/prologue/dummy-osc/ld
- websim: https://github.com/korginc/logue-sdk/tree/main/websim
- Korg prologue SDK page / FAQ (32KB, 16 slots, 6 params): https://www.korg.com/us/products/synthesizers/prologue/sdk.php and https://korg.com/us/products/synthesizers/minilogue_xd/sdk.php
- Unit Index: https://korginc.github.io/logue-sdk/unit-index/ , oscillators https://korginc.github.io/logue-sdk/unit-index/osc/ , synths https://korginc.github.io/logue-sdk/unit-index/synth/
- logue-SDK-filter: https://logue-sdk.vercel.app/
- eurorack-prologue: https://github.com/peterall/eurorack-prologue
- eurorack_drumlogue: https://github.com/boochow/eurorack_drumlogue
- Repo stats: GitHub REST API, queried 2026-12-07.
