# Better Firmware

Making music and audio gear better.

This repo will become the website for **betterfirmware.com**. For now it also
holds the research that is shaping what the project actually does, and the
offline tools that came out of it.

## What this is about

A lot of hardware is capable of more than its stock behavior allows. There are
two ways to unlock that:

1. **Replace the firmware** on open devices (the mVave FM-1 is the clear
   example, and already has a modding community).
2. **Give closed or "dumb" devices a brain from the outside** over whatever
   control protocol they expose (OSC, MIDI), with no reflashing at all.

The survey turned up a third case: a **closed commercial device that looks
reflashable anyway**. The Akai APC64's firmware is a public download, is not
encrypted, and is protected only by CRCs.

The working thesis is still that most gear falls into the second group. "Better
Firmware" is the brand; the work is often a control or automation layer, not
literally a new firmware image.

## Findings

| Device | Verdict | Path |
|---|---|---|
| Akai APC64 | Firmware unencrypted, CRC-only. Best reflash candidate; the one open question is whether the bootloader enforces secure boot, which needs hardware to answer | Reflash, or Custom Mode + MIDI/CV |
| Akai MPX8 | Update image is a data ROM (samples, strings, fonts, tables), not CPU code | Data mods only (e.g. swap the factory sample bank) |
| mVave FM-1 | Open firmware with an active mod scene | Custom firmware |
| Behringer XR18 | Firmware encrypted and signed | External brain over OSC |
| Akai APC Key 25, APC mini, MIDIMIX (mk1) | Class-compliant USB-MIDI, nothing worth flashing | External brain over MIDI |

Per-device detail and evidence: [`research/README.md`](research/README.md)
(MPX8: [`research/devices/akai-mpx8.md`](research/devices/akai-mpx8.md)).

## Layout

- [`research/`](research/) - device-by-device investigation: what each device
  is, whether its firmware can be modified, and the best path to improve it.
- [`tools/apc64/`](tools/apc64/) - APC64 firmware tools: unpack, repack and
  verify the `.rbin` container, encode the SysEx update protocol, dump the
  scale table, and helpers for static analysis.
- [`tools/mpx8/`](tools/mpx8/) - MPX8 update-image tool: inspect the container,
  verify its checksum, dump the flash payload, and extract the factory samples
  to WAV.
- [`site/`](site/) - placeholder for the betterfirmware.com website.

## Quick start

The core tools are standard-library Python 3, with no install step. (Two
extras are optional: `analyze.py` uses `capstone`, and the APC64 device probe
uses `python-rtmidi`.)

```sh
# MPX8: show header fields and verify the payload checksum
python3 tools/mpx8/mpx8.py info MPX8_UPD.DAT

# MPX8: extract the factory sample bank as WAV files
python3 tools/mpx8/mpx8.py samples MPX8_UPD.DAT out/

# APC64: list blocks and regions, and check every region CRC
python3 tools/apc64/rbin.py info UpdateImage.rbin

# APC64: dump the scale table (16 scale types x 12 root keys)
python3 tools/apc64/scales.py UpdateImage.rbin

# APC64: print the exact SysEx update handshake (no firmware or device needed)
python3 tools/apc64/apc64_update.py messages --idx 1 --size 342944
```

Each tool's README has the full command list:
[`tools/apc64/README.md`](tools/apc64/README.md),
[`tools/mpx8/README.md`](tools/mpx8/README.md).

### Firmware

No vendor firmware is committed here. Download it yourself from the vendor; the
tool READMEs say where to get each file (`UpdateImage.rbin` from Akai's APC64
updater, `MPX8_UPD.DAT` from Akai's MPX8 update zip).

## Status

- Research survey of 7 devices: done.
- Offline tools: working and checked against real firmware images. APC64:
  container pack/unpack (byte-identical round trip), SysEx update codec, scale
  table dumper. MPX8: container and checksum verifier, sample extractor.
- Nothing has been flashed to real hardware yet. The APC64 tool deliberately
  stops at the handshake and does not write firmware.

## Domains

- `betterfirmware.com` (primary)
- `betterfirmware.dev`

## License

[MIT](LICENSE). This covers the code and docs in this repo, not any vendor
firmware you run the tools on.
