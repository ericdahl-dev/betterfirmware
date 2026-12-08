# Arturia firmware tools

Research tools for Arturia's MIDI Control Center firmware updates (`.led` files)
for the BeatStep Pro, BeatStep, KeyStep and KeyStep 37. See the write-ups:
[BeatStep Pro](../../research/devices/arturia-beatstep-pro.md),
[KeyStep](../../research/devices/arturia-keystep.md),
[BeatStep](../../research/devices/arturia-beatstep.md).

Standard-library Python 3. Run with `python3 -I`. **Nothing here talks to a
device.**

> You supply the firmware. Arturia publishes the `.led` files on its downloads
> pages, and MIDI Control Center bundles the current one. No vendor firmware is
> committed here.

## `arturia_led.py`

```
python3 -I arturia_led.py FILE.led                        # verify every record checksum, describe the image
python3 -I arturia_led.py FILE.led --out image.bin        # also write the flash image
python3 -I arturia_led.py FILE.led --repack image.bin --write NEW.led [--fix-image-sum]
```

- A `.led` is ASCII hex. Decoded, it is a list of records, each with a 16-bit
  additive checksum, carrying load/program commands for flash from `0x08003000`.
  The 12 KB bootloader below that is never written.
- `--repack` refills the template's data from an edited image and recomputes
  every record checksum. `--fix-image-sum` also rewrites the BeatStep Pro's
  whole-image 16-bit sum in the last two bytes of the image.
- Verified on BeatStep Pro 2.0.1.6: 112 records, 0 bad checksums, and repacking
  the unmodified image gives a file byte-identical to Arturia's.

## `stm32_periph_scan.py`

`python3 -I stm32_periph_scan.py image.bin` counts the STM32 peripheral base
addresses an image references, to tell the chip family apart (F1 vs F4, etc.).

## `imgmap.py`

`python3 -I imgmap.py image.bin [base_hex] [window]` maps an image window by
window: entropy, erased and zero fill, ASCII density, and a rough Thumb-2 code
score.

## Before flashing anything

A patched image is untested on hardware. Read the "safe first experiment"
section of the BeatStep Pro write-up first. The stock bootloader survives a bad
application flash, but the STM32F103 has no USB DFU in ROM, so the last resort
is opening the case for SWD.
