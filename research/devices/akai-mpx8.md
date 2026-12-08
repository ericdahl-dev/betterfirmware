# Akai MPX8

**Type:** 8-pad standalone SD-card WAV sample player (16-bit PCM, ~30 MB RAM
pool, MIDI + USB-MIDI).
**Reflash target:** **Likely** - firmware is unencrypted, whole-chip, and
checksum-only. Two hardware unknowns gate custom firmware (see below).
**Best path near-term:** patch the on-flash sample bank / strings (and fix the
checksum); custom firmware is blocked on identifying the CPU.

> This is a **Medeli** OEM design, not an inMusic in-house board (unlike the
> APC64). The firmware header names `Medeli Electronics Co., Ltd` and a Medeli
> "A2" sound/MCU chip. That puts it in a different family from the rest of the
> survey: external NOR flash + a vendor sound chip, rather than an NXP MCU.

## Firmware investigated

- **File:** `MPX8_UPD.DAT`, 1,050,297 bytes, version **V1.1.01**, dated
  `20130609`. (The release adds stereo-sample support and a better Data Dial
  response. It was shipped in a folder mislabeled "FW v1.0.01".)
- **Not encrypted, not compressed.** Plain external-flash image.
- **Container:** 256-byte header, then a 1 MB payload, then a 1,465-byte
  `1MB.ini` text trailer.
  - Header (ASCII): `Medeli Electronics Co., Ltd`, `AKAI MPX8`, `V1.1.01`,
    `20130609`, target `A2_ISP.BIN`, `1MB.ini`.
  - At header offset `0xF0`, four u32 LE: payload offset `0x100`, payload size
    `0x100000`, **checksum `0x0548FA63`** (a plain 32-bit byte-sum of the
    payload, independently verified), and `0x091A` (meaning unknown).
  - `1MB.ini` is the flash-programming script: target NOR chip
    `S29AL008D` / `M29W800DB` / `MX29LV800B` (8 Mbit, bottom-boot), AMD-style
    command/unlock addresses, a sector list covering the **whole chip**, and
    **no reserved sector**.
- **Delivery:** put the image on the root of a FAT16/FAT32 SD card, hold
  `Select +` and `Volume +` at power-on, confirm with `Volume +`.

### Hardware

- External **8 Mbit NOR flash** (bottom-boot) holds this image.
- The sound/MCU is Medeli's **"A2"** chip. The factory-test menu lists `A2 ROM`
  and `DATA ROM` separately, so the A2 likely has an **internal boot ROM** that
  is *not* in this file.
- **CPU instruction set: unidentified.** The image start is zeros and does not
  disassemble as ARM; other architectures remain untried.

## Flash map (payload offsets)

| range | contents |
|---|---|
| `0x0`–`0x1000` | data |
| `0x2000`–`0x9000` | data, incl. FAT16/32 boot-sector templates (`0x39EF`, `0x6E23`) and a 154-byte WAV header template |
| `0x20000`–`0x3C000` | code + data; ends with UI strings, factory-test menu, fonts (`A2:V1.1.01` at `0x3B62C`) |
| `0x70000`–`0xFFFFF` | factory sample bank |

### Sample bank format (decoded)

- `0x70000`: u32 `0x158`, then name `MPX-1_130427.lst`, then a 128-entry u16
  table (`0x8095`–`0x8114`, possibly a MIDI key map), then pointers.
- Pointers are u32 in 16-bit-word units (flash byte = value x 2). The list at
  `0x7022C` has 22 unique entries; the list at `0x7028C` has 8.
- Each pointer leads to a 98-byte record. u16 LE words 5-6, 7-8, 9-10 hold
  start / loop / end as `(sample index << 4)` (flash byte = address >> 3).
  Bit 15 of word 3 = looped.
- Audio is raw **16-bit signed LE mono PCM**, `0x70E2C`–`0xFF70A`, packed back
  to back (sample rate assumed 44.1 kHz from the WAV template, not confirmed).
- Factory sound names (8-byte slots ~`0x3A860`, in record order): 808 Kick,
  808 SNR, Hat, Clap, Pluck8Bt, Bass1 C2, UH, Yea, 909 Kick, S-Ressy, 808 HH O,
  808 HH C, 808 Tom, SynthStb, Trans FX, Gunshot, K-Harder, Rimshot, Airhorn,
  Crash, ABass C2.

## Verdict

On format alone the MPX8 is an **easy reflash target**: no signature, no
encryption, only a byte-sum checksum, the image covers the whole flash, and the
`1MB.ini` script drives the update step by step. Low-risk mods are possible
today - patch strings or swap the factory sample bank, then fix the checksum and
re-flash from SD.

Two blockers stand between here and *custom* firmware:

1. **The CPU instruction set is unknown.** Nobody has disassembled the code yet
   (not ARM). Identifying the A2's core is prerequisite to any code changes.
2. **Brick recovery is unconfirmed.** It is not known whether the SD updater
   runs from the A2's boot ROM (recoverable) or from flash (a bad flash would be
   fatal). The `1MB.ini` reserves no sector, which *suggests* the updater does
   not live in flash, but that is unproven. Resolve this before writing anything
   custom - ideally on a sacrificial unit.

## Tools

[`tools/mpx8/mpx8.py`](../../tools/mpx8/mpx8.py) verifies the container/checksum
and extracts the flash payload and the factory sample bank (31 WAVs). It needs
only the Python standard library.

## Provenance

- **Official download:**
  `https://cdn.inmusicbrands.com/akai/attachments/mpx8/mpx8_fw_v1.0.01.zip`
  (the archive is labeled v1.0.01 but its `MPX8_UPD.DAT` is firmware **V1.1.01**,
  dated `20130613`, 1,050,297 bytes).
- Sample-bank format and the WAV extractor were reverse-engineered by a separate
  session. The **container layout and byte-sum checksum (`0x0548FA63`) were
  independently re-verified here** against the official download: the computed
  payload byte-sum matches the stored checksum exactly, and `mpx8.py samples`
  reproduces the 30 factory samples (+ full bank).
- No vendor firmware binary is committed; the tools operate on the file you
  download.
