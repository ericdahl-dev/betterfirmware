# Arturia KeyStep, KeyStep 37 and KeyStep Pro

**Type:** Keyboard controllers with a step sequencer and arpeggiator, USB-MIDI,
MIDI DIN, CV/Gate/Mod out. KeyStep (32 keys) and KeyStep 37 are single-MCU;
KeyStep Pro has two MCUs (main + UI).
**Reflash target:** **KeyStep / KeyStep 37: yes, proven** (a community patched
firmware has been installed on a real KeyStep). **KeyStep Pro: likely** (plaintext
STM32F4 images in a zip, USB DFU delivery, only a header checksum found).
**Best path:** Binary patches repacked with `tools/arturia/arturia_led.py` (KeyStep,
KeyStep 37); for the KeyStep Pro, decode the DFU path and patch the plaintext
image.

## Firmware: obtained and analyzed

All files are public on the Arturia downloads pages, served from
`dl.arturia.net`:

| Device | Latest | File | Size |
|---|---|---|---|
| KeyStep | 1.1.0.28 (2019-07-22) | `keystep_Firmware_Update__1_0_28.led` | 195,356 (hex text) |
| KeyStep 37 | 1.1.6.579 (2021-08-12) | `keystep37_Firmware_Update_1_1_6_579.led` | 234,280 |
| KeyStep Pro (+ Chroma) | 2.5.20 (2024-03-04) | `KeystepPro_Firmware_Update_2_5_20.kspf` | 1,085,800 |

MCC 1.11.1 also bundles `keystep_Firmware_Update_1.1.0.28.led`.

### KeyStep and KeyStep 37 (`.led`, MIDIPLUS platform)

Same container as the BeatStep Pro (full description and the checksum
verification are in `arturia-beatstep-pro.md`):

- ASCII hex; length-prefixed records `[u16 BE len][4-byte product tag][09/0A/0B
  commands + data][u16 LE checksum]`, checksum = `(0x10000 - sum) & 0xFFFF`.
- Product tags: KeyStep `68 74 DA 3F`, KeyStep 37 `68 74 DA 51`.
- KeyStep: 47 records x 2 KB pages, app slot **0x08004000-0x0801B7FF** (bootloader
  is the first 16 KB, never written). Vector table SP `0x20009A50`, Reset
  `0x08004149`.
- KeyStep 37: 176 records x 1 KB pages (110 with data), app slot
  **0x08004000-0x0802FFFF**. SP `0x2000C000`, Reset `0x0801D311`.
- **Not encrypted:** entropy 6.66 (KeyStep) and 5.25 (KeyStep 37) bits/byte;
  0 windows above 7.9; ASCII USB strings `Arturia KeyStep 32`,
  `Arturia KeyStep 37`, `AUDIO Interface`.
- **Integrity:** all record checksums verify (0 bad); whole-image u16 at the
  end of the slot verifies (KeyStep 0x4832, KeyStep 37 0xC495). The repack
  round trip is byte-identical for both.
- **MCU:** STM32F1 (RCC `0x40021000`, FLASH `0x40022000`, F1 GPIO, USB FS
  device, I2C1/2 for what is likely an EEPROM, DAC). The KeyStep board is
  marked **STM32F103VCT6** per dsgruss's photo; KeyStep 37 needs at least
  192 KB of flash for its slot (F103xC or larger; unverified).
- **Delivery:** MCC `KeyStep.json`: `"midiplus"` updater, VID `0x1C75`, app PID
  `0x0288` (648), bootloader PID `0x0208` (520), `productKey` `ZWn(<N?` (code 63).
  USB-MIDI, same path as the BeatStep Pro. KeyStep 37 postdates MCC 1.11.1,
  so its updater entry was not checked; the identical `.led` format implies
  the same path (inferred). Forced bootloader: hold
  Play/Stop/Record at power-on (original KeyStep and KeyStep 37, per Arturia's
  FAQ as quoted in search results).

### KeyStep Pro (`.kspf` = zip, STM32 DFU)

- `.kspf` is a plain **zip** with `info.json` and four `.bin` images:
  `{"vendorid": "0x1C75", "method": "dfu", "images": [...]}`, main + UI
  images for the KeyStep Pro (PID 536 = `0x0218`) and the Chroma edition (PID
  8728 = `0x2218`).
- Each `.bin` = **64-byte header** + raw image. Header (LE): VID, PID, image
  index, payload size (matches the file), an unknown u16 at offset 9, load
  address, end address, then zeros, and **byte 63 = two's-complement 8-bit sum
  of bytes 0-62** (verified on all four images). No payload CRC was found in
  the header or the payload (CRC-32 of several ranges searched for, not
  present).
- **Main MCU: STM32F4** (HAL source paths
  `..\src\Drivers\STM32F4xx_HAL_Driver\Src\stm32f4xx_hal_*.c`, `stm32f4xx_ll_fmc.c`,
  RCC `0x40023800`, DMA `0x40026000`). Load `0x08008000`, end `0x0807FFF7`
  (512 KB part, 32 KB bootloader below), SP `0x20020000` (128 KB SRAM): consistent
  with an STM32F446-class part (inferred). Entropy 7.14, 0 windows above 7.9,
  readable strings (`Reset factory`, `Clock rate`, `Wait Load Project`).
- **UI MCU:** image loads at **`0x08000000`** (whole flash, vectors included),
  SP `0x20008000`, 256 KB. GPIO at `0x48000000` and RCC at `0x40021000`
  point to an **STM32F0/F3-class** part (Cortex-M0 likely from the near
  absence of IT instructions; inferred). Because it is written from address 0,
  it is probably reflashed through the main MCU or the ST ROM bootloader
  (unverified).
- **Delivery:** MCC `KeyStepPro.json` uses the `"mfreak"` updater (shared with
  MicroFreak), PID 536, files `*.kspf`; MCC contains libusb and a
  `DFUUpdater` class. So: USB DFU to an STM32F4, which (unlike the F103) can
  also fall back to the ST ROM DFU bootloader (`0483:df11`) via BOOT0, an
  important recovery advantage. Whether the Arturia DFU bootloader is ST's
  ROM loader or custom is unverified.

## Community work

- **dsgruss, "Reverse Engineering the Arturia KeyStep Firmware" (2020):**
  decoded `.led`, the checksums (also from MCC disassembly), the STM32F103VCT6,
  base `0x08004000`; patched `LightControl_SetOctaveLights` (8 immediates at
  `0x0801798E`-`0x08017A4E`) to stop the octave LED flashing; reports the patched
  firmware **installed and works**. Parser `ledtobin.py` on the blog.
  https://dsgruss.com/notes/2020/10/02/keystep1.html
- KeyStep Pro feature-request thread (forum): https://forum.arturia.com/t/feature-request-urgent-firmware-update-needed-for-arturia-keystep-pro-keyboard/1104
- No full custom firmware found for any KeyStep.

## Verdict

KeyStep and KeyStep 37 are proven reflash targets with a working community
patch and a tool here that rebuilds stock byte-identically. The KeyStep Pro is
the more interesting long-term target (bigger STM32F4, active product, ST ROM
DFU as a safety net) but its update path needs one more pass: confirm what the
DFU bootloader checks beyond the header byte.

## Provenance

- https://www.arturia.com/support/downloads-manuals/product/keystep
- https://www.arturia.com/support/downloads-manuals/product/keystep-37
- https://www.arturia.com/support/downloads-manuals/product/keystep-pro
- Files: https://dl.arturia.net/products/keystep/firmware/keystep_Firmware_Update__1_0_28.led,
  https://dl.arturia.net/products/keystep-37/firmware/keystep37_Firmware_Update_1_1_6_579.led,
  https://dl.arturia.net/products/keystep-pro/firmware/KeystepPro_Firmware_Update_2_5_20.kspf
- MCC 1.11.1 resources (`KeyStep.json`, `KeyStepPro.json`): see `arturia-beatstep-pro.md`
- Arturia firmware FAQ: https://support.arturia.com/hc/en-us/articles/4405748009362-MIDI-Control-Center-MCC-Firmware-Update
- dsgruss: https://dsgruss.com/notes/2020/10/02/keystep1.html
- Analysis: `tools/arturia/arturia_led.py`, `tools/arturia/stm32_periph_scan.py` (December 2026).
