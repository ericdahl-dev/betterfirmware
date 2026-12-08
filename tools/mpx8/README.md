# Akai MPX8 firmware tools

Tools for the Akai MPX8's firmware update (`MPX8_UPD.DAT`). See the research
write-up: [`../../research/devices/akai-mpx8.md`](../../research/devices/akai-mpx8.md).

The MPX8 (Medeli OEM, "A2" sound chip, external 8 Mbit NOR flash) ships an
**unencrypted** update: a 256-byte header, a 1 MB flash payload, and a `1MB.ini`
flash-programming trailer. Integrity is a plain 32-bit byte-sum of the payload
(no signature).

> You supply the firmware. Download the updater from Akai:
> `https://cdn.inmusicbrands.com/akai/attachments/mpx8/mpx8_fw_v1.0.01.zip`
> (the archive's `MPX8_UPD.DAT` is actually firmware **V1.1.01**; the folder is
> mislabeled). No vendor firmware is committed here.

## `mpx8.py`

```
python3 mpx8.py info    MPX8_UPD.DAT            # header, container fields, verify byte-sum
python3 mpx8.py flash   MPX8_UPD.DAT flash.bin  # write the raw 1 MB flash payload
python3 mpx8.py samples MPX8_UPD.DAT out/       # extract the factory sample bank to WAVs
```

- `info` verifies the payload byte-sum against the stored checksum
  (`0x0548FA63` for V1.1.01) - the same check the device's updater does.
- `samples` decodes the factory sample bank: 30 one-shot/loop samples plus the
  full bank, written as 16-bit mono WAVs. **Sample rate (44.1 kHz) is assumed**
  from the firmware's embedded WAV template and is unconfirmed.

Standard library only; no dependencies. Verified against the real V1.1.01 image
(checksum matches; 31 WAVs extracted).

Sample-bank decoding is from reverse-engineering by a separate session; the
container parsing and checksum were independently re-verified here.

## Patching (low-risk mod path)

Because integrity is only a byte-sum, you can patch the flash payload (e.g. swap
the factory sample bank or edit strings), recompute the byte-sum, write it back
into the header at offset `0xF4`, and re-flash from SD.

Note this is a **data** patch, not a firmware patch: the image is a data ROM
(samples, strings, fonts, parameter tables), not CPU code - the program runs
from the A2 chip's internal ROM, which this file does not contain. So there is
no custom-code path through the SD update, only data/resource mods. Brick
recovery is still unconfirmed (see the research doc); test on a sacrificial unit.
