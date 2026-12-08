# Zoom MultiStomp (MS-50G / MS-60B / MS-70CDR) and G-series

**Type:** Compact multi-effects stompboxes (guitar / bass / chorus-delay-reverb),
USB-MIDI for editing and updates. Family members covered: the original
MultiStomps (MS-50G, MS-60B, MS-70CDR), the "Plus" generation (MS-50G+, MS-60B+,
MS-70CDR+, MS-80IR+, MS-200D+) and the G/B-series multi-effects (G1on/B1on,
G3n/G5n, G1 Four etc.).
**Reflash target:** **Yes, for the original MultiStomps** (no signature, no
encryption, no integrity check beyond a CRC on the USB transfer; a community
custom firmware already ships). **Effects-only for the Plus and G Four
generations** (custom effect modules load, but nobody has published a patched
OS, and a bad effect in a saved patch can brick a Plus pedal with no known
recovery).
**Best path:** For MS-50G/60B/70CDR: build on **MIDISTOMP** (patched Zoom OS)
plus the custom **ZDL effect** SDKs. For the Plus pedals: custom **ZD2 effects**
through Stomphacks / zoom-zt2, never saved into a patch until proven.

> The whole Zoom scene moved fast in 2026: almost every project cited here was
> created or heavily updated between June and December 2026. Star counts and
> dates below are as of 2026-12-07.

## Platform

- **DSP/CPU: Texas Instruments C674x / OMAP-L13x class.** Both the main OS and
  the bootloader in the official updater are **TI AIS** boot images (magic
  `0x41504954`, the boot-script format of the C674x/OMAP-L13x ROM bootloader,
  TI SPRAB41) - verified here. Effect modules (`.ZDL`, and the `DATA` section
  of `.ZD2`) are TI C6000 ELF objects built with TI's `cl6x` toolchain
  (per [Stomphacks zd2-format](https://github.com/thammer/stomphacks/blob/main/docs/zd2-format.md)
  and [matujuice effects pack](https://github.com/matujuice/zoom-ms-zdl-effects-pack),
  which build with `ti-cgt-c6000_8.5.0.LTS`).
- **RTOS: TI DSP/BIOS (SYS/BIOS).** The OS image contains the BIOS kernel
  error strings (`E_stackOverflow: Task 0x%x stack overflow.`,
  `A_badTimeout: Can't sleep FOREVER.`) and task names `UsbTask`,
  `UsbTestMidi_Task` - verified here.
- Stock DSP clock 300 MHz; MIDISTOMP offers an opt-in 360 MHz overclock build
  (per [MIDISTOMP user guide](https://github.com/matujuice/zoom-ms-midistomp/blob/main/docs/user-guide.md), unverified by us).
- The three original MultiStomps share one platform: same updater layout, same
  bootloader image, same `.ZDL` effect format
  ([MIDISTOMP README](https://github.com/matujuice/zoom-ms-midistomp)).

## Firmware investigated

- **File:** `MS-70CDR_v2.10_Win_E.zip` (1,760,026 bytes, sha256
  `c2c49a91...819cac`), containing `ZOOM MS-70CDR v2.10 Updater.exe`
  (4,267,560 bytes, dated 2019-08-29), a version-history PDF and the update
  guide.
- **Container:** the firmware is embedded in a Windows PE updater as `BIN`
  resources (resource ids per MIDISTOMP's `parts.py`; offsets verified here by
  scanning for the magics):

| part | offset in .exe | size | what | verified here |
|---|---|---|---|---|
| BIN/129 main OS | `0x4C228` | 353,716 B AIS stream (11 sections, 353,504 B payload) | TI AIS, entry `0xC00DD800` (DDR) | yes |
| BIN/136 bootloader | `0xFF228` | 148,264 B AIS stream (9 sections) | TI AIS, entry `0xC03C7EC0` | yes |
| BIN/133 | - | 12 KiB | boot logo bitmap (per MIDISTOMP `flashing.md`) | no |
| BIN/137 effects FS | `0x13F228` | 711 x 4 KiB blocks (2,912,256 B) | Zoom flash file system, magic `55 AA 00 01 04 00` | yes |

- **Not encrypted, not compressed.** AIS image entropy ~6.7 bits/byte with
  readable strings; the FS image is 5.4 bits/byte. AIS sections load to DSP L2
  (`0x118xxxxx`) and DDR (`0xC00xxxxx`).
- **No integrity check inside the images.** The AIS streams contain **zero
  `REQUEST_CRC` opcodes** (verified by walking every AIS opcode to the
  jump-and-close). The FS has no per-file checksum (per
  [Zoom-Firmware-Editor](https://github.com/Barsik-Barbosik/Zoom-Firmware-Editor)'s format notes).
  The only check is on the USB link: the updater carries
  `(CRC)Transfer error occurred.`
- **Signing:** only the Windows .exe is Authenticode-signed (security directory
  at `0x410200`, 7,208 bytes, VeriSign/Symantec chain). That protects the
  Windows program, not the pedal. On macOS the updater app checks each `.bin`
  against an **MD5 table** inside its own executable, which is trivially
  updated (per MIDISTOMP `docs/flashing.md`).
- **Effects FS contents (MS-70CDR 2.10):** live file table at block 9,
  **138 files: 137 `.ZDL` effects + 1 `.ZDT`** (the effect order list). Layout
  matches Zoom-Firmware-Editor's notes: four copies of a 2-block file table at
  blocks 3/5/7/9, 32-byte entries, 4 KiB data blocks with a 6-byte
  prev/next/length header.
- **Delivery:** hold the up and down buttons while plugging in USB to enter
  update mode, then run the updater (official guide in the zip). The updater
  runs a fixed erase/write script: OS trailer, bootloader, a 12 KiB block at
  `0x3FD000`, (MS-60B/70CDR only) the effects FS, then the OS (per MIDISTOMP
  `docs/flashing.md`). It refuses a pedal whose model byte (flash `0x3FFC00`)
  is not on its list ("Illegal device connected").

### Newer generations (not downloaded)

- **Plus pedals and G-series** use `.ZD2` effects: a `ZDLF`-magic container
  with a **CRC32** header field, a model-target bitfield, icon, help text, a
  JSON parameter section and the C6000 ELF code blob
  ([Stomphacks zd2-format](https://github.com/thammer/stomphacks/blob/main/docs/zd2-format.md)).
  The pedal trusts the declared DSP load value in the file.
- On the G1 Four, repacking effects into the updater "proved unsuccessful", so
  effects are pushed over SysEx instead
  ([zoom-zt2](https://github.com/mungewell/zoom-zt2)). Whether the Plus/Four OS
  images are signed is **not known** (not investigated).

## What the community has done

Two distinct layers: **protocol + effect modules** (no OS change) and **OS
patching** (custom firmware).

### 1. Effect modules (stock OS)

- **Zoom-Firmware-Editor** (Barsik-Barbosik, MIT, Java, 234 stars, last push
  2022) - edits the updater's embedded FS: add, remove and swap effects across
  same-format pedals (e.g. MS-60B effects onto an MS-50G), replace drum
  samples. Pure repacking of Zoom's own modules.
  <https://github.com/Barsik-Barbosik/Zoom-Firmware-Editor>
- **zoom-zt2** (mungewell, Python, 135 stars, active 2026) - SysEx file
  transfer for the G Four / G3n / G5n and the MS Plus pedals: install/remove
  `.ZD2` effects, edit `FLST_SEQ.ZT2`, back up all files.
  <https://github.com/mungewell/zoom-zt2>
- **ZoomMultistompZDL** (themanro, MIT, 154 stars, created 2026-06) - 35
  **new** custom effects for the original MultiStomps (including a NAM "A2
  Lite" neural amp loader and a cab IR loader) written against a
  reverse-engineered ZDL format and a custom linker, plus a browser Web MIDI
  editor that installs them and backs up the pedal. Covered by
  [The Verge](https://www.theverge.com/gadgets/1013493/vibe-coding-ai-music-gear-hacking-custom-firmware)
  (link from the README, not fetched).
  <https://github.com/themanro/ZoomMultistompZDL>
- **Stomphacks** (Thomas Hammer, 31 stars, created 2026-07) - clean-room C
  pipeline that builds `.ZD2` effects for the **Plus** pedals from scratch (no
  Zoom bytes), with routing effects (split/swap/merge) hardware-tested on two
  MS-70CDR+ units and a strict safety procedure.
  <https://github.com/thammer/stomphacks>
- **nam2zoom** (freelender, MIT, 28 stars) - retrains NAM captures into Zoom-
  ready A2 Lite models and builds/installs NAM effect slots on Plus pedals.
  <https://github.com/freelender/nam-to-zoom>
- **matujuice effects pack** (17-18 free effects with source, built with TI
  cgt) - <https://github.com/matujuice/zoom-ms-zdl-effects-pack>
- Patch editors over SysEx: g200kg **zoom-ms-utility** (266 stars, 2017-2024,
  <https://github.com/g200kg/zoom-ms-utility>), plus many 2026 Web MIDI
  editors (e.g. <https://github.com/Flaco-Segura/stomp-whisperer-web>,
  <https://github.com/suigin10/MS50GPlus-Editor>) - not reviewed.
- Zoom's own **MS-50G Effect Manager** ships all 173 MS-50G effects inside a
  password-protected archive; the password is published in the
  Zoom-Firmware-Editor README.

### 2. Custom OS: MIDISTOMP

**MIDISTOMP 2.0** (matujuice, MIT, 58 stars, created 2026-10-07, active
2026-12) is a patched Zoom OS for the MS-50G, MS-60B and MS-70CDR (one build
for all three, made from the MS-70CDR 2.10 OS).
<https://github.com/matujuice/zoom-ms-midistomp>

- **What it adds:** full MIDI (Program Change, CC for every knob and effect
  on/off, MIDI clock + Start/Stop, patch up/down and tap by CC), parallel
  effect-chain routing (`[ROUTE]`/`[MIX]` nodes, stereo split on the
  MS-70CDR), a bar-synced looper, a "Perform mode" macro system, meters and a
  spectrum/LUFS page, DSP budget raised from 225 to 300, a CPU-load page, and
  quality-of-life fixes.
- **How:** genuine firmware patching. Zoom's updater is the input; the
  builder (`zoomms build`) parses the AIS image, applies YAML patch files
  (hand-written TI C6000 assembly assembled with GNU binutils for tic6x),
  re-emits the AIS stream, rewrites the embedded `BIN/129` resource, widens
  the accepted model-byte list from 2 to 4 entries, **drops Zoom's
  Authenticode signature**, fixes the PE checksum, and sets the
  bootloader/FS steps of the flash script to "skip". The Mac build patches
  `Main.bin` and updates the updater's internal MD5 table.
- **Proof the pedal does not check the OS:** the first test (2026-10-07) on an
  MS-60B flashed a patched OS with the bootloader steps skipped and booted
  normally, showing the modified version string - "the bootloader does not
  reject a modified OS" (`docs/flashing.md`).
- The repo ships only the builder; users supply Zoom's own updater.

## Risk / brick recovery

- **Original MultiStomps: good.** The USB update mode lives in the
  bootloader, which MIDISTOMP's updaters never rewrite, so a failed OS flash
  can be recovered by entering update mode again and running the stock
  updater (`docs/flashing.md`, `docs/safety.md`). A bad custom effect at worst
  freezes the pedal until power-cycle; a few catalogued causes (ZDL over
  ~32 KB, duplicate effect IDs, relocations in `const` data) freeze at boot
  and are recoverable per ZoomMultistompZDL's `docs/LOADER-SAFETY.md`.
- **Plus pedals: bad.** Stomphacks' SAFETY.md: a crashing effect saved into
  the boot patch bricks the pedal "permanently, with no known recovery"; the
  official updater needs a booted, USB-responsive pedal. Its author lost two
  pedals. Brick reports: zoom-zt2 issues
  [#103](https://github.com/mungewell/zoom-zt2/issues/103) (MS-50G+) and
  [#109](https://github.com/mungewell/zoom-zt2/issues/109) (G1X Four).
  Mitigation: autosave off, never save an experimental effect into a patch.

## Verdict

The original MultiStomp is the **strongest custom-firmware target found so
far** in this survey: plaintext TI AIS images, no CRC in the boot stream, no
on-device signature check, a recovery path that survives a bad OS, a
documented embedded FS, a published toolchain (TI cgt + binutils tic6x), and
two active projects (MIDISTOMP for the OS, ZoomMultistompZDL / matujuice for
effects). The work is no longer "can it be done" but "what to add".

Feasible next improvements (none started by us):

- **Contribute to MIDISTOMP rather than fork it**: its roadmap lists more than
  6 effects per patch and per-gesture Perform mappings.
- **Port the patch set to the MS-50G and MS-60B native OS images** (today one
  MS-70CDR-derived build serves all three).
- **Plus/Four generation OS research:** download an MS-70CDR+ updater and
  check whether its OS image is AIS-plain like the originals. If it is, the
  MIDISTOMP approach may port; if signed, stay effects-only. A recovery path
  for Plus bricks (JTAG/UART or a ROM boot mode on the TI part) would be the
  most valuable single finding for that generation.
- Effects work is wide open on both generations (C SDKs exist for both).

## Tools

Read-only scan script (stdlib only, not committed):
`zoom_scan.py <updater.exe>` - reports the Authenticode
directory, walks each embedded AIS stream (sections, CRC opcodes, entry
point, entropy) and lists the live FS file table.

## Provenance

- **Official download:**
  `https://zoomcorp.com/documents/93/MS-70CDR_v2.10_Win_E.zip`, from
  <https://zoomcorp.com/en/us/multi-effects/multistomp-pedals/ms-70cdr/ms-70cdr-support/>
  (Mac version: `/documents/94/MS-70CDR_v2.10_Mac_E.zip`, not downloaded).
- **Verified here** against that file: AIS magic and opcode walk (no CRC
  opcodes, entry points, section load addresses), FS offset, block count,
  table location and file list, SYS/BIOS strings, the USB-transfer CRC
  message, the Authenticode directory.
- **From community sources, not re-verified:** resource-id roles, the flash
  script steps, the model-byte check, the Mac MD5 table, MIDISTOMP's on-device
  test results, clock speeds, Plus-pedal brick behavior. Sources:
  MIDISTOMP (`README.md`, `docs/flashing.md`, `docs/safety.md`, `zoomms/*.py`),
  Zoom-Firmware-Editor README, Stomphacks README/SAFETY.md/zd2-format.md,
  ZoomMultistompZDL README, zoom-zt2 README.
- No Zoom binary is committed; the scan script operates on the file you
  download.
