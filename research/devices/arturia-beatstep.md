# Arturia BeatStep (original)

**Type:** 16-pad / 16-encoder controller with a 16-step mono sequencer, USB-MIDI,
MIDI out (TRS on later units), CV/Gate out. Last firmware 1.2.0.3.
**Reflash target:** **Likely.** Plaintext STM32F1 firmware in the same MIDIPLUS
`.led` container as the BeatStep Pro and KeyStep; record checksums verify. The
whole-image check differs from its siblings and is not identified yet.
**Best path:** Host-side reprogramming over the documented SysEx protocol
(untergeek) covers most needs today; firmware patching is possible but this
older variant of the format needs one more step decoded first.

## Firmware: obtained and analyzed

- Downloads page lists 1.0.1.0, 1.0.1.4, 1.1.0.0 (as Mac/Win updater zips) and
  1.2.0.3 as both a raw `.led` and zips. Fetched
  `BeatStep_Firmware_Update_1_2_0_3.led` (89,876 bytes hex text) from
  `dl.arturia.net`. MCC 1.11.1 bundles `beatstep_Firmware_Update_1.2.0.3.led`.
- **Container:** ASCII hex, decoded 44,938 bytes, 84 length-prefixed records
  with product tag `6A 04 DA 31`. Older layout than the BSP/KeyStep: each
  1 KB data record (`0A`) is followed by a separate small record carrying the
  program command (`0B page 0004`). All 84 record checksums verify
  (`(0x10000 - sum) & 0xFFFF`, LE).
- **Image:** app slot **0x08002000-0x0800D7FF** (47,104 bytes; first 8 KB is the
  bootloader, never written). SP `0x20001DB8`, Reset `0x0800220D`.
- **Not encrypted:** entropy 6.65, 0 windows above 7.9; UTF-16 USB strings
  `Arturia`, `Arturia BeatStep`.
- **Whole-image check: not identified.** The final record writes a 2-byte value
  (`58 49`) at buffer offset 0x3FE of the last page, then issues
  `0D EF 00 00 60 32` and `0E 00 54 22 15 A1`. Neither the KeyStep-style byte
  sum, a u16-word sum, nor standard CRC-32 / STM32 hardware CRC over the slot
  reproduces these. Likely a different algorithm or range (for example
  including the bootloader region); next step is the MCC disassembly.
- **MCU:** STM32F1 (RCC `0x40021000`, FLASH `0x40022000`, USB FS device
  `0x40005C00` + PMA, ADC1/2, TIM1-4, UART5, DMA1/2). Exact part unverified.
- **Delivery:** MCC `BeatStep.json`: `"midiplus"`, VID `0x1C75`, bootloader PID
  `0x0206` (518), `productKey` `ZWn(<N<` (code 60), USB-MIDI. Bootloader entry
  per Arturia's FAQ as cited in a VCV forum thread: hold Stop + Play/Pause at
  power-on (unverified directly; Arturia's page blocks automated fetches).

## Community work

- SysEx protocol fully reverse-engineered (set
  `F0 00 20 6B 7F 42 02 00 pp cc vv F7`, get `... 01 00 pp cc F7`, controller
  ids 0x20-0x2F encoders, 0x70-0x7F pads): untergeek.de, 2014.
- `lain808/beatstep` on GitHub: a command-line tool to use the BeatStep
  differently than the firmware intends (host-side; not inspected).
- A user's BeatStep stuck in bootloader mode after a failed update (VCV
  community, 2024), no resolution reported: a reminder that host detection of
  the bootloader is the usual failure point.

## Verdict

Firmware is open (plaintext, checksummed only). For a controller this simple
the host-side SysEx route already gives full remapping; firmware work is
worth it only for sequencer behavior, and needs the final-record check decoded.

## Provenance

- https://www.arturia.com/support/downloads-manuals/product/beatstep
- https://dl.arturia.net/products/beatstep/firmware/BeatStep_Firmware_Update_1_2_0_3.led
- https://www.untergeek.de/2014/11/taming-arturias-beatstep-sysex-codes-for-programming-via-ipad/
- https://github.com/lain808/beatstep
- https://community.vcvrack.com/t/brickstep/21684
- Analysis: `tools/arturia/arturia_led.py`, `tools/arturia/stm32_periph_scan.py` (December 2026).
