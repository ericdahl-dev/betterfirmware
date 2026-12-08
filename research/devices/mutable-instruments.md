# Mutable Instruments Eurorack modules (Plaits, Braids, Clouds, Rings, Elements, Marbles, Stages, etc.)

**Type:** Eurorack modules with fully open-source firmware and hardware. The company closed in December 2022, but the code lives on and is used by clones and software ports.
**Reflash target:** **Yes.** MIT-licensed STM32 code, an audio bootloader that takes a WAV file, and a decade of alternate firmwares.
**Best path:** Alternate firmware for a specific module, built on `pichenettes/eurorack`, targeting modules with no existing alt firmware (Elements, Beads, Rings beyond Mini-Elements) or extending active forks.

## What it runs

MCU family per module makefile (`FAMILY` in `*/makefile`):

| Family | Modules |
|---|---|
| STM32F10x (Cortex-M3) | Braids, Peaks, Frames, Streams, Yarns |
| STM32F4xx (Cortex-M4F) | Clouds, Elements, Rings, Warps, Marbles |
| STM32F37x (Cortex-M4F, 72 MHz) | Plaits, Stages, Tides 2 |
| STM32H7xx | Beads |
| AVR (avrlib) | Grids, Branches, and other older modules |

## License

- STM32 projects: MIT. AVR projects: GPL-3.0. Hardware: CC-BY-SA-3.0 (repo README).
- The README notes Beads code is "provided as is, builds on a Desktop platform but not verified to build and run on a module."

## Build and flash

- Toolchain: `pichenettes/mutable-dev-environment` (Vagrant VM with ARM GCC; 302 stars, last push 2024-01). Build with `make -f <module>/makefile`; `stmlib` and bootloaders are submodules.
- **Audio bootloader:** each STM32 module has an audio bootloader (`stm_audio_bootloader/`). Example, Plaits: connect the audio interface to MODEL CV input, power on with button A held; LEDs show level and progress, blink red on bad level (Plaits manual). Firmware is distributed as WAV.
- **SWD/JTAG:** makefiles also define upload commands (Plaits: `upload_combo_jtag_erase_first`) for programming with a debugger.
- **Desktop:** most DSP builds on desktop (tests directories), and the code runs in VCV Rack as Audible Instruments, so DSP changes can be heard without hardware.
- **User data without reflashing:** Plaits accepts audio-encoded data on TIMBRE to load 32 DX7 patches, a custom wave terrain, or 15 custom waveforms (Plaits firmware page).

## Community and activity

- `pichenettes/eurorack`: about 3,392 stars, 919 forks, last push 2026-10-12 (README edits; the original developer is retired from music tech).
- Closure: April 2022 announcement of no new modules; production halted and company closed December 2022, support until June 2023 (Synthtopia, MusicRadar).
- Official third-party firmware list (MI documentation) includes: Bees-in-the-Trees (Braids), Braids Renaissance, Twigs (Branches), Kammerl Beat-Repeat (Clouds), Parasites (Clouds, Frames, Tides, Warps), Resurrection (Marbles), Dead Man's Catch (Peaks), Plaits "frequency locking" and Rings "Mini-Elements" (lylepmills), Stages multi-mode (qiemem), Loom (Yarns).
- Activity of those repos (GitHub API, 2026-12-07): `lylepmills/eurorack` 135 stars, pushed 2026-12-07 (active); `rcrogers/yarns-loom` 28 stars, pushed 2026-12-03 (active); `qiemem/eurorack` 117 stars, pushed 2026-05; `mqtthiqs/parasites` 131 stars, 2023-06; `timchurches/Mutated-Mutables` 171 stars, 2022-04; `ukyzky/eurorack` (Resurrection) 21 stars, 2024-03.
- Ports: `VCVRack/AudibleInstruments` (456 stars), plus logue SDK and drumlogue ports (see korg-logue.md). Many third-party hardware clones run this firmware unchanged.

## Gaps and improvement ideas

1. **Elements** has no alt firmware on the official list, despite being a flagship F4 module (Rings got "Mini-Elements" the other way round). Ideas: exciter/resonator mode extensions, easter-egg reverb variants, CV re-assignment.
2. **Beads** firmware is "not verified to build and run on a module" per the README. A verified, buildable Beads tree with a working audio-bootloader WAV, and then an alt firmware, is open territory (no Beads entry on the third-party list).
3. **Clouds** alt firmwares (Parasites, Beat-Repeat) are dormant since 2023; a Beads-algorithm backport to Clouds hardware is a recurring idea (unverified whether attempted).
4. **Marbles / Plaits** extensions continue in active forks (lylepmills, ukyzky); contributing there is lower effort than a new fork.
5. **Tooling:** a modern containerized build (the Vagrant environment is aging) and a browser tool to turn a `.bin` into the audio-bootloader WAV.

## Effort estimate

Moderate. The code is clean and well-factored (stmlib), but each module has tight CPU/flash budgets and the dev environment is old. DSP work can be done and heard on desktop or in VCV Rack first; final checks need the module (or a clone), which the owner does not have.

## Verdict

The most open target in this group: permissive license, safe audio-bootloader flashing, desktop-testable DSP, and an established alt-firmware tradition. Best contribution is a focused alt firmware for an uncovered module (Elements, Beads) or joining an active fork.

## Provenance

- Repo and README (shallow clone 2026-12-07): https://github.com/pichenettes/eurorack
- stmlib: https://github.com/pichenettes/stmlib ; dev env: https://github.com/pichenettes/mutable-dev-environment
- Third-party firmware list: https://pichenettes.github.io/mutable-instruments-documentation/third_party_firmware/
- Plaits firmware and manual: https://pichenettes.github.io/mutable-instruments-documentation/modules/plaits/firmware/ , https://pichenettes.github.io/mutable-instruments-documentation/modules/plaits/manual/
- Parasites: https://mqtthiqs.github.io/parasites ; Mutated Mutables: https://github.com/timchurches/Mutated-Mutables ; lylepmills alt firmwares: https://github.com/lylepmills/eurorack/blob/master/alt_firmwares/README.md ; Stages: https://github.com/qiemem/eurorack ; Resurrection: https://github.com/ukyzky/eurorack ; Loom: https://github.com/rcrogers/yarns-loom ; Twigs: https://github.com/arirusso/twigs ; Braids Renaissance: https://burns.ca/eurorack.html ; Beat-Repeat: https://www.kammerl.de/audio/clouds/
- Closure: https://www.synthtopia.com/content/2022/04/30/eurorack-losing-one-of-its-most-influential-companies-mutable-instruments/ , https://musicradar.com/news/mutable-instruments-closing
- Audible Instruments: https://github.com/VCVRack/AudibleInstruments
- Stats: GitHub REST API, queried 2026-12-07.
