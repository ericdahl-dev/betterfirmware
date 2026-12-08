# Teenage Engineering OP-1 (original), OP-1 Field, OP-Z

**Type:** Portable synthesizer / sampler / 4-track tape workstations with
USB disk mode and USB-MIDI.
**Reflash target:**
- **OP-1 (original): Yes.** The update file is a CRC-32-prefixed LZMA tar of
  plaintext Blackfin boot streams and assets, with no signature (verified
  here). Several community custom firmwares exist.
- **OP-1 Field: Yes, via a side door.** The `.tfw` update file is encrypted,
  but after an official update the plaintext `os.ldr` sits on the unit's own
  disk and the bootloader's hidden dev menu will write a modified `os.ldr`
  (open-field, 2026).
- **OP-Z: Partly.** Its `.zfw` firmware has been decrypted by the community;
  no custom firmware is known.
**Best path:** OP-1: build on **op1r** / the hundekraft workshop (plugin SDK,
loaded at boot). OP-1 Field: build **open-field packs** on its loader. Neither
needs a new firmware project.

> Like the Zoom scene, the OP-1 scene exploded in late 2026: op1r was created
> 2026-10-09 and open-field 2026-11-18. Star counts and dates are as of
> 2026-12-07.

## Platform

- **OP-1 (original): Analog Devices Blackfin ADSP-BF524** (verified here: the
  boot loader and OS images contain `ADSP-BF524` / `ADSP-BF524C2`). OS =
  ADI **VisualDSP++ Kernel (VDK)** (`OP1_vdk.ldr`), with an SQLite build
  (`sqlite3-bf`), the `smxUSBD-Blackfin` USB device stack and a **YAFFS2**
  flash file system (`/yaffs2/te-boot.ldr`). Boot loader **TE-BOOT v2.30**.
- **OP-1 Field: Analog Devices ADSP-BF707 (Blackfin+)** (per the
  [op1emu](https://github.com/atticusmas/op1emu) emulator, which runs the
  Field's own firmware; not verified by us). Boot loader "te-boot" versions
  1000.1.1 / 1000.2.0 (per [open-field guide](https://github.com/LaP0573/open-field/blob/main/docs/guide.md)).
- **OP-Z:** not investigated (platform unverified).

## Firmware investigated: OP-1 R246

- **File:** `op1_246.op1`, 13,039,128 bytes, sha256
  `c5315218f825f143b415ca554516541898abee843d3a236df0b54c04e1fb13a9`
  (matches the input hash op1r pins for "original R246"). R246 is the final
  OP-1 release; TE's last OP-1 update was 2022-12-13 per
  [Synth Anatomy](https://synthanatomy.com/2026/10/hundekraft-op1-mod-other-custom-firmwares-supercharge-the-teenage-engineering-op-1.html).
- **Container (verified here):**
  - bytes 0-3: **CRC-32 (zlib/IEEE), little-endian, over the rest of the file**
    - stored `0xCC08445C`, computed `0xCC08445C`, match.
  - bytes 4-end: **LZMA "alone" stream** (props `0x5D`, dictionary 8 MiB),
    decompressing to a 26,368,000-byte **tar**.
  - Tar: **117 members**: `te-boot.ldr` (261,604 B, the boot loader),
    `OP1_vdk.ldr` (2,171,624 B, the OS) and `content/` (115 files: factory
    drum/synth samples as `.raw`, presets, graphics).
- **Not encrypted, not signed.** Both `.ldr` files are standard ADI Blackfin
  boot streams (first block header `0xAD5F5006` / `0xAD7F5006`, `0xAD` magic
  byte, first block to L1 `0xFFA00000`) with readable strings. The only
  integrity check is the CRC-32 prefix, which op1repacker recomputes.
- **Delivery:** enter the bootloader's update mode, copy the `.op1` to the
  unit's disk, it installs (procedure per op1repacker / op1r READMEs). The OS
  contains a "Updating te-boot..." routine, so an official update can rewrite
  the boot loader; op1r states its builds leave te-boot unmodified.
- Archive of every OP-1 release:
  [op1hacks/op1-fw-archive](https://github.com/op1hacks/op1-fw-archive).

## OP-1 Field and OP-Z formats (not downloaded)

- Field updates are `.tfw` files of about 59 MB
  ([op1-field-fw-archive](https://github.com/op1hacks/op1-field-fw-archive)).
  They are **AES-256 encrypted**: a "built-in" key, derivable from TE's own
  TX-6 firmware file, decrypts **OP-Z `.zfw`** and **OP-1 Field <= 1.1.5**;
  newer images use a per-unit OTP key read over the unit's USB console
  ([ferret README](https://github.com/bagofwaffles/ferret), not verified by
  us). The OP-Z firmware was first decrypted in 2021 via a flaw in how the
  OP-Z reports upgrade status ([rez](https://github.com/billymeter/rez)).
- On the Field, the installed OS lives as a plaintext
  `upgrade/firmware/blackfin/bin/os.ldr` on the unit's disk after an
  official update, and the boot loader's hidden **dev menu** (enabled by a
  challenge-response SysEx command, `0xAC` answered from OTP field `0x13`)
  offers "write os to boot partition", which flashes whatever `/os.ldr` is
  on the disk ([ferret op-1f writeup](https://github.com/bagofwaffles/ferret/blob/main/op-1f/README.md),
  [open-field guide](https://github.com/LaP0573/open-field/blob/main/docs/guide.md)).
  No signature check stops a patched `os.ldr` on boot loaders 1000.1.1 and
  1000.2.0. Boot loader 1000.2.0 (shipped with OS 1.7.3+1) blocks downgrades.

## What the community has done

### OP-1 (original): firmware patching, now with a plugin system

- **op1repacker** (op1hacks, 329 stars, Python, 2016-2026) - unpack/repack
  (CRC-32 -> LZMA -> tar) and ready-made mods for R235: enable the **hidden
  iter synth** and **hidden filter FX** (both already in TE's firmware, just
  not exposed), community iter presets, "subtle FX" defaults, graphics swaps.
  These are data/config edits inside the tar, which is why its README says
  "new features can't be added - only changes to what's already in the
  firmware". <https://github.com/op1hacks/op1repacker>, research thread at
  <https://op-forums.com/t/custom-firmware-on-the-op-1/4283/680>.
- **op1r** (pcppcp, 131 stars, created 2026-10-09, pushed 2026-12-07) - a
  real custom firmware for R246: patched Blackfin code plus a **plugin
  loader** (`plugins/*.op1p` loaded at boot). Adds new synth engines
  (supersaw, FM bell, granular), FX (tape echo, Mutable Instruments Clouds
  and Elements-reverb ports, a Dattorro plate), multi-LFOs, a Euclidean
  sequencer, sample/tape-clip editors, punch in/out, count-in, keyboard
  velocity, a second tape machine with independent tracks, **6-channel USB
  audio** (master + 4 tape tracks), full MIDI CC control and a resource
  monitor. Distributed as a differential patcher (CLI and
  [web](https://pcppcp.github.io/op1r/web/)) that refuses any input but the
  exact R246 hash and verifies the output hash; later versions take plugin
  and file updates over USB-MIDI SysEx without a firmware update.
  <https://github.com/pcppcp/op1r>
- **hundekraft OP1-Workshop** (41 stars) - browser-based R246 firmware builder
  combining op1r with hundekraft's own synths/FX/presets
  (<https://github.com/hundekraft/op1-workshop>,
  <https://hundekraft.github.io/op1-workshop/>). Other forks/variants named by
  [Synth Anatomy](https://synthanatomy.com/2026/10/hundekraft-op1-mod-other-custom-firmwares-supercharge-the-teenage-engineering-op-1.html)
  (not reviewed): **OP1-mod** (Justin Joe), **Opus**, Maiko Pruett's work,
  ultralazr's op1-musica-obscura, and a Braids port. Third-party plugins
  already ship for three of these runtimes (op1r `.op1p`, hundekraft `.knl`,
  Opus `.opmod`), e.g. [nvmsocool/op1-plugins](https://github.com/nvmsocool/op1-plugins) (GPL-3.0).
- A reader comment on that article reports CPU overload with many hundekraft
  engines and no bricks (anecdotal).

### OP-1 Field: open-field

- **open-field** (LaP0573, MIT, 58 stars / 26 forks, created 2026-11-18,
  active) - a small **loader** patched into the user's own OS 1.7.3 `os.ldr`
  (in the browser; no TE bytes distributed) that loads `.pack` files of
  native Blackfin code from the unit's disk at boot. Packs so far include
  8 tape tracks, an FX chain of up to four effects, and sidechain ducking.
  Packs that patch stock code carry CRC-32 checks of each patch site, so a
  pack built for another OS version is skipped rather than misapplied.
  <https://github.com/LaP0573/open-field>
- **ferret** (bagofwaffles) - browser tool that enables the te-boot dev menu
  on the OP-1 Field and OP-XY over USB-MIDI (OP-XY only up to 1.2.1; TE closed
  it in 1.2.5). <https://github.com/bagofwaffles/ferret>
- **op1emu** (atticusmas, GPL-3.0) - emulator of the Field's BF707 running the
  user's own firmware, used to debug packs (including a freeze bug fixed in
  open-field PR #127, per its README). <https://github.com/atticusmas/op1emu>

### OP-Z

- Firmware decrypted (rez, 2021; ferret's key derivation). **No custom OP-Z
  firmware found** in searches (2026-12-07).

## Risk / brick recovery

- **OP-1:** good. The boot loader's update mode is independent of the OS, and
  op1r and op1repacker builds do not modify te-boot, so the stock `.op1` can
  be reflashed (op1r README "Recovery"; op1r warns not to go back to builds
  below 54). An OS-bundled te-boot update is the dangerous case.
- **OP-1 Field:** moderate. Holding **help** at boot skips all packs; restoring
  means writing the backed-up stock `os.ldr` from the dev menu. Real hazards
  named by open-field: an interrupted write, the dev menu's key `1` (instant
  factory reset) and `3` (calibration reset), and a write that aborts
  erasing the backup firmware slot. Boot loader 1000.2.0 prevents downgrade.
- **Packs and plugins are native code with full device access** (both
  projects warn about this); a malicious plugin is a real risk.

## Verdict

The OP-1 family is a **solved reflash target**, solved by others. The
original OP-1's update format is a CRC-32 + LZMA + tar of plaintext Blackfin
images with no signature, and op1r turned that into a plugin platform. The
Field's encrypted updates were sidestepped through the plaintext `os.ldr` on
disk and the boot loader's dev-mode write, and open-field built a loader
plus pack format on it.

The "make it better" path for Better Firmware is therefore **contribution,
not a new firmware**:

- Write plugins (OP-1) or packs (Field) against the existing SDKs; the
  emulator makes this possible without hardware.
- Unify the three OP-1 plugin runtimes (op1r, hundekraft, Opus), which are
  already fragmenting (three file formats for the same plugin).
- Track newer Field OS releases: open-field supports only 1.7.3/1.7.3+1, and
  TE has already closed the dev-mode door on the OP-XY.
- The OP-Z is the open gap: decrypted firmware but no loader. An OP-Z
  equivalent of open-field is the most novel project left in this family
  (needs the OP-Z's update and boot path researched; not done here).

## Tools

Read-only script (stdlib only, not committed):
`op1_check.py <file.op1>` - verifies the CRC-32 prefix,
decompresses the LZMA stream in memory and lists the tar (no extraction).

## Provenance

- **Download:** `op1_246.op1` from
  <https://github.com/op1hacks/op1-fw-archive> (a community archive of TE's
  official files; its hash matches the "original R246" hash pinned by op1r).
- **Verified here:** CRC-32 prefix, LZMA parameters, tar member list and
  sizes, Blackfin LDR headers, ADSP-BF524 / TE-BOOT 2.30 / VDK / YAFFS2 /
  smxUSBD strings.
- **From community sources, not re-verified:** everything about the OP-1
  Field and OP-Z (BF707, `.tfw`/`.zfw` encryption and keys, dev-menu
  mechanics, boot loader versions), op1r/hundekraft/open-field feature lists
  and recovery claims.
- No TE firmware is committed.
