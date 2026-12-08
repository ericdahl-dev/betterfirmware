# APC64 firmware tools

Tools for the Akai APC64's firmware. Built by reverse-engineering the official
updater (see [`../../research/devices/akai-apc64.md`](../../research/devices/akai-apc64.md)).

The APC64 firmware is **unencrypted** and runs on an NXP i.MX RT MCU. The image
is an inMusic `!Rbn` container with per-region CRC32 integrity (no signature in
the file format). These tools let you inspect and rebuild it.

> You supply the firmware. These tools do not include Akai's copyrighted
> firmware. Get `UpdateImage.rbin` from the official updater you download from
> Akai: it lives at
> `Akai Professional APC64 Firmware Updater.app/Contents/Resources/UpdateImage.rbin`
> (on the Mac `.dmg`), or the equivalent inside the Windows installer.

## `rbin.py` — unpack / repack / verify the `.rbin` container

```
python3 rbin.py info   UpdateImage.rbin          # list blocks/regions, verify CRCs
python3 rbin.py verify UpdateImage.rbin          # exit non-zero on any bad CRC
python3 rbin.py unpack UpdateImage.rbin out/     # extract regions + manifest.json
python3 rbin.py pack   out/ new.rbin             # rebuild (recomputes region CRC32)
```

- **Round-trip is byte-identical**: `unpack` then `pack` reproduces the input
  exactly (verified against firmware 1.2.1.6).
- Editing a region's `.bin` then `pack` recomputes that region's CRC32, so the
  device's per-region CRC check passes.

### `!Rbn` format (reverse-engineered, little-endian)

A file is a sequence of blocks laid end to end. Each block:

| offset | size | field |
|---|---|---|
| 0 | 4 | magic `!Rbn` |
| 4 | 32 | banner (`Copyright 2024 inMusic Brands\0...`) |
| 36 | 4 | format_id (const `0x09e80053`) |
| 40 | 4 | block_index |
| 44 | 4 | block_type (`0x0102xxxx`) |
| 48 | 16 | summary `{load_addr, mem_size, summary_crc, block_total}` |
| 64 | 4 | region_count N |
| 68 | 16·N | region descriptors `{load_addr, mem_size, crc32, data_off}` |
| 68+16N | … | region data (concatenated) |

Next block = block_start + `block_total`.

- Region CRC is a standard zlib **CRC32** over the region's stored bytes
  (`file[block_start+data_off : block_start+next_data_off]`; the last region
  runs to `block_total`). This is what the device bootloader checks
  ("Invalid CRC in Region %u" in the updater).
- `mem_size` is the size in device memory; it can exceed the stored length for
  the final region. The CRC always covers the stored bytes.
- The block **summary** CRC (byte 56) equals the region CRC for single-region
  blocks. For multi-region blocks its exact coverage is host-side metadata and
  is not yet reversed; `pack` preserves the original summary bytes unless the
  block is single-region (use `--strict` to refuse a changed multi-region block).

Firmware 1.2.1.6 layout:

| block | region | load addr | stored | notes |
|---|---|---|---|---|
| 0 | 0 | `0x6007d000` | 68896 B | i.MX RT (QSPI XIP) |
| 1 | 0 | `0x60095000` | 38036 B | i.MX RT |
| 1 | 1 | `0x6009e4a0` | 342944 B | i.MX RT (main app) |

## `sbmc.py` + `apc64_update.py` — the SysEx update protocol

The device is updated over USB-MIDI SysEx. Both files are reverse-engineered
from the official macOS updater (`LRaneMidiFirmwareUpdaterUtils`, x86_64 slice).

### `sbmc.py` — the 7-in-8 payload codec

MIDI data bytes are 7-bit. To carry 8-bit firmware, every 7 payload bytes get a
leading "high-bits" byte: `group = [hi, d0&0x7f, ... d6&0x7f]`, where bit `k` of
`hi` is the top bit of data byte `dk`. The flag byte is **first** in each group.

```
python3 sbmc.py          # self-test: roundtrip 0..512, sizes vs vendor formula
```

- `encode(bytes) -> bytes`, `decode(bytes) -> bytes`
- `encode_size(n) = (8n+6)//7`  (vendor `sbmc8To7Size`, exact)
- `decode_size(n) = (7n+7)//8`  (vendor `sbmc7To8Size`, upper bound)

`decode` is a faithful transcription of the device-side routine; `encode` is
proven to be its exact inverse (`decode(encode(x)) == x` for every length
0..512, and encoded length matches the vendor size formula throughout). That
makes the encoder wire-correct **offline** — no device needed to trust it.

### `apc64_update.py` — handshake messages + device probe

```
python3 apc64_update.py messages --idx 1 --size 342944   # print exact SysEx
python3 apc64_update.py probe --port APC64                # needs python-rtmidi + device
```

Recovered protocol (manufacturer prefix `F0 00 00 17 … F7`):

| cmd | meaning | bytes |
|---|---|---|
| `0x70` | get ID info | `F0 00 00 17 70 F7` |
| `0x72` | enter update mode | `F0 00 00 17 72 F7` |
| `0x73` | start update | `F0 00 00 17 73 <enc> F7`, `enc = sbmc.encode(idx:u32le + size:u32le + 0xC0)` (9 -> 11 bytes) |

Responses: the ID-info reply parses to a 4-field firmware version; `0.0.0.0`
means the device is in bootloader/update mode. The "ready to start" reply
decodes to 9 bytes ending in `0x80`.

> **Not a flasher (by design).** The bulk firmware-write framing (the
> per-section/offset header built by `SetArrayWithSysexProtoBootloaderMessage`)
> is not fully reversed, and nothing here is verifiable without an APC64 that
> can be recovered if a bad write bricks it. So `apc64_update.py` builds and
> sends only the handshake, and **refuses to emit guessed write bytes**.
> Finishing the flasher needs either one more RE pass on the write path plus a
> real MIDI capture to confirm the wire bytes, or a device to test against.

## `analyze.py` + `ghidra_load.py` — device-code reverse engineering

Bootstrap static analysis of the on-device firmware (ARMv7-M Cortex-M7, i.MX RT,
little-endian Thumb-2). Findings write-up:
[`../../research/devices/apc64-firmware-internals.md`](../../research/devices/apc64-firmware-internals.md).

```
python3 analyze.py UpdateImage.rbin --strings     # region map, vector table, strings
```

`analyze.py` unpacks the `.rbin` and, per region, guesses the Cortex-M vector
table, disassembles the reset handler (needs `capstone`), and lists notable
strings. The app vector table lives at the start of the `0x60095000` region and
points into the `0x6009e4a0` code region; `0x6007d000` is the separate FlexSPI
bootloader.

`ghidra_load.py` is a Ghidra (Jython) script: unpack with
`rbin.py unpack UpdateImage.rbin regions/`, make a new `ARM:LE:32:Cortex`
program, and run it to build all three regions as blocks at their load
addresses (so cross-region vectors resolve) and mark the app reset vector as an
entry point.

`wordscan.py` and `perimap.py` inventory the peripheral base addresses the
image references, which fingerprints the chip (i.MX RT1062) and the subsystems
(SPI TFT LCD, ADC faders, FlexPWM CV outputs, etc.):

```
python3 wordscan.py regions/block0/*.bin regions/block1/*.bin   # robust word scan
python3 perimap.py  regions/block1/region1_0x6009e4a0.bin 0x6009e4a0   # disasm-based
```

`scales.py` auto-locates and dumps the firmware's scale table — 192 precomputed
note-maps (16 scale types × 12 root keys). Point it at the `.rbin`:

```
python3 scales.py UpdateImage.rbin          # list all scales + keys
python3 scales.py UpdateImage.rbin --raw    # also print each note-map's bytes
```

To patch a scale, edit its note-map bytes (keep the same length) and
`rbin.py pack` — the region CRC32 is recomputed so the device's integrity check
still passes. (Whether the device's secure boot accepts a modified image is a
separate, hardware-only question.)

## Testing

`test_rbin.py` runs the `.rbin` round-trip and patch checks. Point it at a real
image:

```
APC64_RBIN=/path/to/UpdateImage.rbin python3 test_rbin.py
```

It skips (does not fail) if no firmware file is provided.

`test_sbmc.py` tests the codec and handshake builder and needs no firmware or
hardware:

```
python3 test_sbmc.py
```

## Status / caveats

- Reading and rebuilding the image works and is verified.
- A rebuilt image has valid per-region CRC32s, but whether the **device** will
  boot a modified image depends on whether its bootloader enforces secure boot
  (i.MX RT HAB). That is unknown until tested on hardware you can recover.
- The multi-region summary CRC formula is a known gap, to be closed by
  reverse-engineering the updater (`FirmwareUpdater` binary).
