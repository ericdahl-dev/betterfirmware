# Novation Launchpad Pro (original 2015 model) and Launchpad Pro mk3

**Type:** 8x8 RGB velocity-sensitive grid controller with USB-MIDI and 5-pin MIDI (via TRS). The original model has an official open firmware framework; the mk3 does not.
**Reflash target:** **Yes for the original Launchpad Pro; No for the mk3.**
**Best path:** Original: build on `dvhdr/launchpad-pro` (or on `mat1jaczyyy/lpp-performance-cfw`, which keeps stock features). mk3: improve from the outside (Programmer mode + host software, Components custom modes).

Note on naming: the open firmware is for the first Launchpad Pro (2015), sometimes called "mk1". There is no "Launchpad Pro mk2"; the separate "Launchpad MK2" is a different, non-Pro product without this API.

## What it runs (original)

- STM32F103RBT6, Cortex-M3. App area at flash 0x08006400, 128K length in the linker script; 20K RAM (`Makefile`, `stm32_flash.ld`).
- Bootloader sits in protected flash; the README says you cannot brick it.

## Openness and license (original)

- Repo `dvhdr/launchpad-pro` is BSD-3-Clause, but it is an **app framework, not the factory source**. Low-level code (LED multiplexing, ADC/pad scanning, USB, CMSIS) ships as a prebuilt `lib/launchpad_pro.a`. The open build removes Ableton integration, setup menus and the "Live" USB port, and uses a different USB PID (README "Philosophy").
- API (`include/app.h`): callbacks for pad/button events, MIDI in, timer tick, cable connect; calls `hal_plot_led`, `hal_read_led`, `hal_send_midi`, `hal_send_sysex`, `hal_read_flash`/`hal_write_flash` (1024-byte user area, `USER_AREA_SIZE`).
- Stock firmware image included as `resources/Launchpad Pro-1.0.154.syx` for restoring.

## Build and flash (original)

- Build with `arm-none-eabi-gcc` and `make` (Docker, Vagrant, or Homebrew on macOS). Output `build/launchpad_pro.syx`.
- Flash: hold Setup while plugging in (bootloader mode), send the `.syx` with any SysEx tool (SysEx Librarian, MIDI-OX). mat1jaczyyy also hosts a web flasher (fw.mat1jaczyyy.com).
- No hardware debugger support (opening the unit risks damaging the FSR sheet). A desktop simulator (`tools/simulator.c`, macOS Xcode project) lets apps run without hardware.

## Community and activity

- `dvhdr/launchpad-pro`: about 476 stars, 102 forks, last push 2022-09-21 (effectively dormant).
- `mat1jaczyyy/lpp-performance-cfw` (BSD-3): about 121 stars, last push 2024-03. Re-implements all stock modes including Ableton Live mode on the open framework and adds a Performance mode, palettes, aftertouch options; the most complete "better firmware" for this unit.
- Notable forks: `faqteur/ThirtyTwo` (32-track 32-step sequencer, 36 stars, 2024-02), `fenixsong/launchpad-pro-multimidi` "OpenLaunch" (standalone MIDI, 33 stars, 2023-03), `allanpichardo/polypad` (polymetric arpeggiator), `k-a-r-g/MidiboxBLM` (MIDIbox SEQ BLM), `perkowitz/issho-launchpad-step`.
- `midilof/launchpad-pro-fixed-lib` documents two hangs inside the closed `launchpad_pro.a` (large outgoing MIDI, large incoming DIN MIDI) and ships a binary-patched library found with Ghidra.

## Launchpad Pro mk3

- No open firmware or app API was found. Supported customization is Custom Modes via the Novation Components editor (stored on the device) and Programmer mode with a published programmer's reference; community work is host-side (e.g. `weskoop/Launchpad-Pro-Mk3-for-Bitwig`). No firmware dump or reverse-engineering project was found (searched 2026-12-07; absence unverified).
- Best path for mk3: host-side software or a small companion microcontroller driving it in Programmer mode, consistent with the project methodology for control surfaces.

## Gaps and improvement ideas (original model)

1. **Merge the best of the forks.** lpp-performance-cfw keeps stock behavior; ThirtyTwo and OpenLaunch add standalone sequencing. A firmware that keeps Live/Programmer modes and adds a standalone step sequencer/chord mode is an obvious combination nobody appears to ship.
2. **Fold in the fixed-lib patch** so every app avoids the MIDI-flood hang.
3. **Standalone tools for DIN MIDI rigs:** Euclidean/generative sequencer, MIDI LFO (MidiLOF did one), arpeggiator with scale lock, clock divider.
4. **Cross-platform simulator** (the existing one is macOS/Xcode) or a web-based simulator so apps can be developed and demoed without hardware.

## Effort estimate

Low for small apps (single `app.c`, simple API, 20K RAM). Moderate to merge features into lpp-performance-cfw. Testing without hardware is limited to the simulator; pad feel and MIDI timing need a device.

## Verdict

Original Launchpad Pro: a real reflash target with a safe bootloader and a simple API, but a dormant upstream and a closed low-level library. Worth a small, focused app or a merged "best of" firmware. mk3: not a reflash target; improve from the host.

## Provenance

- Repo and README (shallow clone 2026-12-07): https://github.com/dvhdr/launchpad-pro
- Forks list: GitHub API `repos/dvhdr/launchpad-pro/forks`, queried 2026-12-07
- lpp-performance-cfw: https://github.com/mat1jaczyyy/lpp-performance-cfw ; web flasher https://fw.mat1jaczyyy.com
- Fixed lib: https://github.com/midilof/launchpad-pro-fixed-lib
- ThirtyTwo: https://github.com/faqteur/ThirtyTwo ; OpenLaunch: https://github.com/fenixsong/launchpad-pro-multimidi
- Open API coverage: https://cdm.link/2015/07/hack-grid-novation-releasing-launchpad-pro-firmware-open-source/ ; https://hackaday.com/2015/09/30/novation-launchpad-midi-controller-moves-toward-open-source
- mk3: https://eu.novationmusic.com/articles/the-brand-new-launchpad-pro/ ; https://www.github.com/weskoop/Launchpad-Pro-Mk3-for-Bitwig
