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

## Testing

`test_rbin.py` runs the round-trip and patch checks. Point it at a real image:

```
APC64_RBIN=/path/to/UpdateImage.rbin python3 test_rbin.py
```

It skips (does not fail) if no firmware file is provided.

## Status / caveats

- Reading and rebuilding the image works and is verified.
- A rebuilt image has valid per-region CRC32s, but whether the **device** will
  boot a modified image depends on whether its bootloader enforces secure boot
  (i.MX RT HAB). That is unknown until tested on hardware you can recover.
- The multi-region summary CRC formula is a known gap, to be closed by
  reverse-engineering the updater (`FirmwareUpdater` binary).
