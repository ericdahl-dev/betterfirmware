# Synthstrom Deluge

**Type:** Portable sequencer / synth / sampler whose full application firmware was open-sourced by the manufacturer.
**Reflash target:** **Yes.** GPLv3 source, community firmware is the de facto main line, and installing is an SD-card copy.
**Best path:** Contribute to the existing community firmware (`SynthstromAudible/DelugeFirmware`) rather than start a fork. Pick a scoped feature or bug and land it upstream.

## What it runs

- Renesas RZ/A1L, Arm Cortex-A9 at 400 MHz, 3MB on-chip SRAM, plus 64MB SDRAM; a PIC handles buttons; display is either a 7-segment array or OLED depending on hardware revision. Bare-metal C/C++ with some assembly, no OS (repo README).
- Linker script `linker_script_rz_a1l.ld` in the repo root.

## Openness and license

- Synthstrom announced in May 2023 that the firmware would be released under GPLv3, and published the code in June 2023 (synthstrom.com/open). Repo license field: GPL-3.0.
- Not confirmed whether the bootloader or the PIC firmware are included: the open page does not say, and the update guide only says some 7SEG bootloaders need care. Treat bootloader source as unverified / probably not released.

## Build and flash

- **Build:** `./dbt build release` (Deluge Build Tool, Python + CMake). DBT downloads its own toolchain into the repo (xPack ARM GCC 13.2.1, OpenOCD 0.12.0, CMake, Ninja, Python 3.12); about 1.5GB total. Windows, macOS and Linux supported (delugecommunity.com getting-started page).
- **Flash:** copy one `.bin` to the SD card root, hold SHIFT while powering on; about a minute (update guide on the GitHub wiki). The same community `.bin` works on OLED and 7SEG units. Reverting = installing the official `.bin` the same way. No signature check is mentioned.
- **Risk:** the guide warns that a 0-byte or roughly 3.5MB+ `.bin` can make a 7SEG Deluge with an old bootloader (0003-0005) inoperable; bootloaders 0006-0008 are fine. Songs saved with community firmware cannot be loaded by the official firmware.
- **No-hardware testing:** the repo has `tests/unit`, `tests/integration`, `tests/fuzz` and `tests/qemu` directories. A third-party QEMU-based emulator exists (`gramster/delugemu`, 10 stars, last push 2026-11-26) that boots the community release; maturity not verified.

## Community and activity

- `SynthstromAudible/DelugeFirmware`: about 697 stars, 214 forks, last push 2026-12-08 (GitHub API, checked 2026-12-07 US time).
- 81 contributors (contributors API). 364 PRs merged since 2026-09-01; 57 open issues.
- Releases: v1.3.0 "Derbyshire" stable on 2026-11-04; nightly and beta builds published continuously; previous stable 1.2.1 in May 2025.
- v1.3.0 headline features: LFO 3/4 and envelopes 3/4, new effects (Warbler, Dimension, reworked Grain, digital reverb), Arp 2.0, note probability/iteration/fill, pattern save/load and MIDI-file import, tempo automation, MIDI device definition files, improved clock accuracy (release notes).
- Docs, changelog and downloads moved to delugecommunity.com; governance, contributing guide and UX principles in `docs/`. Discord and Synthstrom forum for discussion. Patreon funds the effort.

## Gaps and improvement ideas

Open issues are mostly small UX and edge-case bugs (top items: modulation menu wrap-around, MIDI menu for hosted device ports, threshold-recording glitch, count-in metronome toggle, MIDI program change skipping values in 1.3). Candidate contributions:

1. **Bug-fix track** - e.g. issue #4294 (MIDI program change skips values in 1.3), #4749 (CC value 0 not sent in automation), #3250 (count-in metronome). Small, testable, welcomed.
2. **Emulator / CI hardening** - make the QEMU path in `tests/qemu` (or delugemu) a first-class, documented no-hardware dev loop. This directly helps contributors without a Deluge, like this project's owner.
3. **New DSP** - the `src/deluge/dsp` tree already hosts MI-derived reverb, granular, timestretch, convolution. Further ports of MIT-licensed MI engines (e.g. a Rings/Elements-style resonator voice) are plausible. Check Discussions first to avoid duplicating work.
4. **Editor tooling** - a desktop/web patch and kit editor (Synthstrom mentions a community project, Delugian; status unverified).

## Effort estimate

Moderate. The codebase is large (493MB checkout with assets) and the maintainers expect review against `docs/dev/guidelines.md` and UX principles. A bug fix is days; a new engine is weeks. Without hardware, unit tests and an emulator are the only check, so audio/UI behavior has to be validated by a maintainer or tester with a device.

## Verdict

Genuine open firmware with a busy upstream. The right move is contributing upstream, not forking. Best "no hardware" contributions: bugs reproducible in unit tests, and the emulator/test harness itself.

## Provenance

- Repo and README (shallow clone 2026-12-07, HEAD dabca29, 2026-12-07): https://github.com/SynthstromAudible/DelugeFirmware
- Open-source announcement and GPLv3: https://synthstrom.com/open/
- Getting started / DBT: https://delugecommunity.com/development/deluge/getting_started/
- Update guide: https://github.com/SynthstromAudible/DelugeFirmware/wiki/Update-guide
- v1.3.0 release notes: https://github.com/SynthstromAudible/DelugeFirmware/releases/tag/v1.3.0
- Changelog and downloads: https://delugecommunity.com/changelogs/changelog/ , https://delugecommunity.com/downloads
- delugemu: https://github.com/gramster/delugemu ; discussion #4631: https://github.com/SynthstromAudible/DelugeFirmware/discussions/4631
- CDM coverage: https://cdm.link/2023/12/deluge-community-firmware-is-here/
- Stats: GitHub REST and search APIs, queried 2026-12-07.
