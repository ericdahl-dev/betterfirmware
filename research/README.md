# Device research

Investigation of specific gear: what it is, whether its firmware can be
modified, and the most practical way to make it better.

Each device was looked at hands-on where possible (downloading and analyzing the
actual firmware or editor binaries), not just from spec sheets. See
[`methodology.md`](methodology.md) for how.

## Summary

| Device | Reflash target? | Why | Best "improve" path |
|---|---|---|---|
| [mVave FM-1](devices/mvave-fm1.md) | **Yes** | Open firmware, active mod scene | Custom firmware modules |
| [Behringer XR18](devices/behringer-xr18.md) | No | Firmware encrypted + signed on-device | External brain over **OSC** |
| [Akai APC Key 25 (mk1)](devices/akai-apc-key25.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai APC mini (mk1)](devices/akai-apc-mini.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai MIDIMIX](devices/akai-midimix.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai APC64](devices/akai-apc64.md) | **Likely** | Firmware analyzed: unencrypted, CRC-only, NXP i.MX RT. Reflashable unless the bootloader enforces secure boot | Reflash (best non-FM-1 candidate), or Custom Mode + **MIDI/CV** |
| [Akai MPX8](devices/akai-mpx8.md) | **Data only** | Update image analyzed: unencrypted, byte-sum checksum only, whole-flash (Medeli OEM, external NOR) - but it is a **data ROM** (samples, strings, fonts, tables), not CPU code. The program lives in the A2's internal ROM, not in this file | Swap the factory sample bank / edit strings, fix checksum, reflash; custom code firmware not possible via SD update |
| [Denon DJ LC6000 PRIME](devices/denon-lc6000.md) | **Yes - proven on hardware** | Two STM32 chips, DfuSe images with CRC-only integrity, no signing; custom patches and our own display code already flashed to the owner's unit (2026-11-19) | Both paths: DeckBridge as the external brain over MIDI/OSC, plus firmware patches and on-chip drawing where MIDI can't reach |
| [Akai MPC](devices/akai-mpc.md) (One, Live/Live II, X, Key 61/37, X SE, One+; Gen1 RK3288 32-bit + Gen2 AArch64) | No on current firmware; unnecessary | 3.10.1 image is RSA-2048 signed with a dm-verity rootfs (confirmed: az01-signed-fs, akai-1.pub 2048-bit RSA, az01-bootloader-sig). Old mpcimg/autorun/SSH-image mods only reach ~2.9/3.9 | Official 3.10.1 Developer Panel (root SSH + terminal) + MPC Plugin SDK (MIT) for native VST2 plugins; KikGen SSH/IamForce for pre-3.10 units |
| [Akai Force](devices/akai-force.md) (Gen1 RK3288 32-bit; shares MPC AZ01 format) | No on current firmware; unnecessary | Same signed AZ01 + dm-verity chain as Gen1 MPC; last big official firmware was 3.5 | Official 3.10.1 dev mode + Plugin SDK (Force is a listed target); MockbaMod SD-card ecosystem (SSH, add-on manager, VNC, network audio) for ready-made features now |
| [Denon Prime 4 / Prime Go / SC6000](devices/denon-engine-os.md) (Engine OS; 1st-gen RK3288 AZ01) | Yes (1st-gen); harder on 2nd-gen | 1st-gen AZ01 is SHA-1, no hard signature - repackable with mpcimg+binwalk, and a full custom OS (EngineX-OS) already runs on real hardware. 2nd-gen is AZ0x-signed and needs a storage-wiping OEM unlock | Install EngineX-OS (GPL-3, 16 decks: 4-deck, stems, streaming, Pro DJ Link); or roll your own via the deathcamel58 RE toolchain + rkdeveloptool/UART recovery |
| [Arturia BeatStep Pro](devices/arturia-beatstep-pro.md) | **Yes, very likely** | Public `.led` files back to 2015; plaintext STM32F103 (high-density) code; container and both checksums (per-record and whole-image u16 sums) identified and reproduced byte-for-byte; updates never touch the bootloader; same updater family already accepted a patched KeyStep image | Small binary patches repacked with `tools/arturia/arturia_led.py` after the safe-experiment ladder in the doc; external MIDI brain plus the SysEx/MCC parameter map for bigger features |
| [Arturia KeyStep / KeyStep 37 / KeyStep Pro](devices/arturia-keystep.md) | **KeyStep, 37: yes (proven by community patch). Pro: likely** | `.led` same as BSP, round trip byte-identical; KeyStep Pro is a zip of plaintext STM32F4 + STM32F0/F3 images delivered by USB DFU, only an 8-bit header checksum found | Patches via `tools/arturia/arturia_led.py`; KeyStep Pro next pass on its DFU path (ST ROM DFU available as fallback on F4) |
| [Arturia BeatStep (original)](devices/arturia-beatstep.md) | **Likely** | Plaintext STM32F1, record checksums verify; older `.led` variant whose whole-image check is not identified yet | Host-side SysEx remapping (protocol documented by untergeek); firmware only for sequencer behavior |
| [Behringer TD-3, RD-6, Crave](devices/behringer-td3-rd6-crave.md) | **Unknown** | Firmware not public: SynthTribe fetches it from an authenticated cloud API; app config shows Behringer VID `0x1397` with a separate update PID per device and DFU strings, but no file to analyze | Open-source SysEx pattern editors (TD-3-Commander, td3-control); obtain the cached `.syx` from a real SynthTribe update before any firmware work |
| [Zoom MultiStomp MS-50G/60B/70CDR (+ Plus, G-series)](devices/zoom-multistomp.md) | **Yes** (originals); effects-only (Plus/Four) | Updater embeds plaintext TI AIS images (C674x DSP, SYS/BIOS) with no CRC opcodes and no on-device signature; the bootloader keeps USB update mode, so a bad OS is recoverable. MIDISTOMP already ships a patched OS. Plus pedals load custom ZD2 effects but a bad saved effect bricks them with no known recovery. | Contribute to MIDISTOMP (custom OS) and the ZDL/ZD2 effect SDKs (ZoomMultistompZDL, Stomphacks). Research whether the Plus OS image is equally plain. |
| [Boss Katana MkII / Gen 3](devices/boss-katana.md) | **MkII: plausible, unproven**; Gen 3: No | MkII image is a 4 MiB flash dump: two LZSS-compressed ARMv7-M images, each guarded only by a 32-bit byte-sum (verified), no encryption. Nobody has patched it and recovery is unknown. Gen 3 payloads are encrypted (entropy 7.995). | Today: SysEx protocol (28 "sneaky amps", hidden params, external presets). Research: Ghidra on the decompressed MkII app, decode the boot check, prove a byte-exact repack, then test on a sacrificial amp. |
| [Teenage Engineering OP-1 / OP-1 Field / OP-Z](devices/te-op1.md) | **Yes** (OP-1, Field); OP-Z decrypted only | OP-1 `.op1` = CRC-32 + LZMA + tar of plaintext Blackfin BF524 images, unsigned (verified). Field `.tfw` is encrypted, but the plaintext `os.ldr` on disk plus the boot loader's dev-mode write accept a patched OS. | Write plugins/packs for op1r / hundekraft (OP-1) and open-field (Field); an OP-Z loader is the open gap. |
| [Korg logue SDK platform](devices/korg-logue.md) (prologue, minilogue xd, NTS-1, NTS-1 mkII, NTS-3, drumlogue, microKORG2) | No (OS); Yes (units) | Core firmware is closed, but an official BSD-3 SDK loads user oscillators, synths and effects into separate slots; browser simulator for NTS-1 mkII and NTS-3 | Write units for the thin newer catalogs (NTS-3 effects, NTS-1 mkII, microKORG2), e.g. ports of MIT-licensed Mutable Instruments DSP |
| [Korg SQ-1](devices/korg-sq1.md) | No | Korg never published SQ-1 firmware; Fujitsu FM3 Cortex-M3 (teardown), reflash would need the case open and a flash read-out | **MIDI-to-CV output stage** for an external brain: two-voice USB MIDI to CV/Gate A/B (incl. Hz/V), while its own sequencer is stopped; hardware mods for transpose and reset |
| [Synthstrom Deluge](devices/synthstrom-deluge.md) | **Yes** | Full application firmware is GPLv3 since June 2023; installs from the SD card; very active community line (v1.3.0, Nov 2026) | Contribute upstream to SynthstromAudible/DelugeFirmware: bug fixes, emulator/test harness, new DSP |
| [Novation Launchpad Pro](devices/novation-launchpad-pro.md) (2015) / mk3 | **Yes** (2015) / No (mk3) | 2015 model has an official app framework (BSD-3, closed low-level library, unbrickable bootloader); mk3 has no open firmware | 2015: build on lpp-performance-cfw, merge sequencer forks and the fixed-lib patch. mk3: Programmer mode + host software |
| [Mutable Instruments Eurorack](devices/mutable-instruments.md) | **Yes** | Full source (MIT for STM32 modules), flashed as a WAV via the audio bootloader, many alternate firmwares, DSP testable on desktop and in VCV Rack | Alternate firmware for uncovered modules (Elements, Beads), or join the active forks (lylepmills, yarns-loom) |
| [Ableton Push 1](devices/ableton-push1.md) | **Possible, unproven** | Firmware ships inside Live (`Push/Preset.syx`): one Akai SysEx wrapping plaintext Intel HEX, STM32F1-class Cortex-M3 (inferred from peripheral addresses), entropy 6.82, HEX line checksums only, no signature in file. Bootloader (first 18 KB) not in the file, so its checks are unknown. Live also does a challenge-response handshake the firmware must keep for Live use | External brain over **MIDI** (Teensy/ESP32/Pi USB host); hardpush and teensy_and_push1 already make it a standalone controller/step sequencer. Reflash only as a side experiment on a spare unit |
| [Ableton Push 2](devices/ableton-push2.md) | No | Firmware ships with Live (`app_push2_stable_1.0.71.upgrade`, 62 KB): unencrypted (entropy 6.9, 27% byte overlap between versions) but unknown non-ARM ISA, no symbols, flashing commands deliberately undocumented; nothing to gain since Ableton publishes the full MIDI + USB display protocol | External brain over the **official MIDI + display protocol**: Raspberry Pi/desktop sequencer (Shepherd, pysha, push-tethered-app, push2-python, DrivenByMoss) |
| [Ableton Push 3](devices/ableton-push3.md) | No (not needed) | Standalone is an Intel NUC 11 Compute Element running AbletonOS (Yocto Linux, RT kernel 5.15) with A/B SWUpdate slots; SSH incl. root via Ableton's own `push.local/ssh` page; XMOS co-processor handles I/O. Controller mode speaks a Push 2 protocol superset (PID `0x1969`) | **On-device software beside Live**: Max for Live and User Library remote scripts (official), Push Hack modules over SSH (unofficial, takes over display/pads); tethered: push-tethered-app / DrivenByMoss |

## The pattern so far

Devices split into two groups:

- **Open: reflash it.** The FM-1 is the lone example here so far. The firmware
  is open, documented, and has a community (The Firmware Hub, fm1-dock). This is
  the "literal firmware" work.
- **Closed or brainless: give it a brain over its protocol.** Everything else.
  The XR18 is locked (encrypted, on-device signature check) but exposes a deep
  OSC control surface. The Akai controllers have essentially no firmware worth
  touching, but are fully controllable over MIDI, including their LEDs.

The second group is the larger one, and the three mk1 Akai controllers are
nearly identical to program against. A single "brain" framework (read controls,
drive LEDs, load per-device profiles) would cover all of them, and it is the
same shape as an external controller bridge.

The **APC64** is a third case, and the most promising find after the FM-1. Its
firmware was obtained (the updater is a public CDN download) and analyzed:
**unencrypted**, CRC-only integrity, running on an NXP i.MX RT MCU, delivered over
USB-MIDI SysEx. That makes it a realistic reflash target — the one open question
is whether the device bootloader enforces secure boot. Even setting reflashing
aside, it is the richest external-brain target of the Akais: standalone, with MIDI
and CV out.

## Second survey (December 2026)

A wider pass added 18 device docs. What changed:

- **The LC6000 is the worked example of both paths.** DeckBridge drives it over
  MIDI and OSC, and small firmware patches plus our own drawing code on its
  display chip are already flashed to the owner's unit.
- **The best new reflash leads are cheap, owned, or plain.** The **Arturia
  BeatStep Pro** (owned) has public, unencrypted STM32 firmware whose container
  and both checksums are decoded and reproduced byte for byte
  ([`tools/arturia/`](../tools/arturia/)). The **Boss Katana MkII** image is
  unencrypted with byte-sum checks and nobody has patched it yet. First-gen
  **Denon Engine OS** players already run a community OS (EngineX-OS).
- **Some vendors opened the door themselves.** Akai's MPC OS 3.10.1 has an
  official root-SSH developer mode and an MIT plugin SDK; Push 3 ships SSH; Korg
  has the logue SDK; Synthstrom open-sourced the Deluge. There, the work is
  plugins and contributions, not jailbreaks.
- **Some are closed for real.** Current MPC/Force firmware is RSA-signed with a
  verified root file system, and Katana Gen 3 and OP-1 Field updates are
  encrypted.

## Projects

- [Push 2 standalone sequencer: options](push2-sequencer-options.md) - which existing
  Push 2 projects to borrow from and which host hardware can drive the Push 2
  display (December 2026).
