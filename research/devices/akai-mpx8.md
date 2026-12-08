# Akai MPX8

**Type:** 8-pad standalone SD-card WAV sample player (16-bit PCM, ~30 MB RAM
pool, MIDI + USB-MIDI).
**Reflash target:** **Data only.** The update image is unencrypted, whole-chip,
and checksum-only, so it reflashes cleanly - but it is a **DATA ROM**, not CPU
code (see "What the image actually is" below). You can replace samples, strings,
fonts, and parameter tables; you cannot change the program, because the program
is not in this file.
**Best path near-term:** patch the on-flash sample bank / strings (and fix the
checksum). Custom *code* firmware is not possible from this update path - the
executable lives in the A2 chip's internal ROM, which this download does not
contain.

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
  and `DATA ROM` as **two separate memories** (`1.VERSION / 2.A2 ROM /
  3.DATA ROM / ... 7.Auto Test`, strings at `0x3B70C`). `A2 ROM` is the A2's
  internal program ROM; `DATA ROM` is this external NOR flash. The device tests
  them independently, which is the clearest sign the CPU code is internal.
- **The executable firmware is not in this image.** See below - the external
  flash holds data, not code.

## What the image actually is (DATA ROM)

The external flash is a **data ROM**: sample bank, UI strings, fonts, and
parameter tables. It contains no CPU program. Evidence:

- **No code signature anywhere.** An 8 KB-window profile of the whole payload
  shows entropy never above ~6.3 outside the text/font blobs (and those peak at
  ~7.1 only because they are 50% printable ASCII). Compiled code has a
  distinct middle-entropy, low-ASCII, densely-packed signature; nothing in the
  image has it. Roughly **256 KB is zero-filled** (`0x08000`-`0x20000` and
  `0x48000`-`0x70000`) - headroom, not program.
- **Nothing disassembles as code.** Earlier passes ruled out ARM and every
  Capstone-supported architecture. This pass went further and tested the
  Sunplus / GeneralPlus **u'nSP** 16-bit ISA (the common core in budget
  Chinese audio SoCs, and a plausible fit for a Medeli sound chip) with a
  faithful port of Segher Boessenkool's canonical u'nSP disassembler. Every
  candidate region (`0x20800`, `0x22000`, `0x28000`) decodes as noise: no
  function prologues (`push ... to [sp]`), no call/return structure, high
  invalid-instruction rates, and obvious repeating fixed-stride records - i.e.
  **data tables**, not instructions.
- **The region map is all data.** `0x20000`-`0x38000` is fixed-size parameter
  records (0x80-byte stride); `0x38000`-`0x48000` is strings and fonts;
  `0x70000`-`0xFFFFF` is the PCM sample bank.

So the earlier open question "which CPU ISA?" is moot for this file: there is
no code in it to disassemble. The A2's program is in internal mask/boot ROM
(`A2 ROM`), which the SD update does not touch and cannot dump.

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
`1MB.ini` script drives the update step by step. Low-risk data mods are possible
today - patch strings or swap the factory sample bank, then fix the checksum and
re-flash from SD.

But this is a **data-ROM reflash, not a firmware reflash.** The image holds no
CPU program (see "What the image actually is"), so there is nothing to patch at
the code level and no custom code to write into it. The practical ceiling is:

- **Replace the factory sample bank** with your own 16-bit mono PCM, keeping the
  pointer/record layout, then fix the byte-sum. This is the real win here.
- **Edit UI strings and the factory-test menu text.**
- **Tweak parameter tables** in `0x20000`-`0x38000` (meanings mostly undecoded;
  change blind at your own risk).

One hardware unknown still gates even data mods:

- **Brick recovery is unconfirmed.** It is not known whether the SD updater runs
  from the A2's internal ROM (recoverable) or depends on this flash (a bad write
  could be fatal). The `1MB.ini` reserves no sector, and the A2 clearly boots
  its own internal `A2 ROM`, which *suggests* the updater survives a bad data
  flash - but that is unproven. Confirm on a sacrificial unit before relying on
  it.

Custom *code* firmware would require dumping and patching the A2's internal
ROM, which is out of reach through the SD update path entirely.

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
