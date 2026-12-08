# Ableton Push 1 (Akai-made, 2013)

**Type:** Live controller: 8x8 velocity/pressure pads (multicolor pad LEDs
with a fixed palette, two-color buttons), 11 touch-sensitive encoders, touch strip,
4x68-character LCD, USB full-speed, no audio. Built by Akai for Ableton.
**Reflash target:** **Possible but unproven.** The firmware shipped inside Live is
**plaintext ARM Cortex-M (STM32F1-class) code in Intel HEX** with no signature in
the file. Whether the on-device bootloader checks anything beyond the HEX line
checksums is unknown (needs hardware).
**Best path:** External brain over **MIDI** (USB host MCU or Raspberry Pi). The
community has already done this several times (hardpush, teensy_and_push1).

## Hardware and identity

- USB: VID `0x09E8` (AKAI Professional M.I. Corp.), PID `0x0015`, product "Ableton
  Push", `bcdDevice` 1.16, USB **full speed (12 Mbps)**, bound by the stock Linux
  `snd-usb-audio` driver, so it is **class-compliant USB-MIDI** (linuxhw HWInfo dump).
- Two MIDI ports: "Live Port" and "User Port" (the same model Push 2 later
  documented officially).
- SysEx identity: Live's Push script expects a Universal Identity Reply starting
  `F0 7E 00 06 02 47 15 00 19` - Akai manufacturer ID `0x47`, family `0x15`
  (matches the USB PID) (decompiled `Push/sysex.py`).
- Display: 4 lines x 68 characters, written per line with
  `F0 47 7F 15 <0x18+line> 00 <len> <offset> <68 ASCII bytes> F7` (len usually `0x45` = 68+1, offset 0). Community-documented,
  not official; the length byte (68+1) and padding (0x00 vs 0x20) vary between
  implementations (Cycling '74 forum, zazze/teensy_and_push1, VirtualDJ forum).
- MCU: **not confirmed from a teardown** (none found that names chips). From the
  firmware itself it is almost certainly an **STM32F1-family Cortex-M3** - see below.

## Firmware: obtained and analyzed

Push 1 firmware ships with Live itself, as `MIDI Remote Scripts/Push/Preset.syx`.
Copies of the decompiled Live remote scripts (including this data file) are
mirrored on GitHub (`gluon/AbletonLive10.1_MIDIRemoteScripts`,
`gluon/AbletonLive11_MIDIRemoteScripts`). The Live 10.1 copy (121,030 bytes) is
intact; the Live 11 copy (120,738 bytes) has lost its first bytes and the final
`F7` was re-encoded as UTF-8 (`c3 b7`), so use the Live 10.1 one.

### Container

- The file is **one SysEx message**: `F0 47 00 15 70` + **ASCII Intel HEX text** + `F7`.
  (`0x47` = Akai, `0x15` = Push, `0x70` presumably "firmware upload".)
- Intel HEX: 2,686 data records, all line checksums valid, extended linear address
  `0x0800` (STM32 flash base), start-address record `0x080048ED`.
- Populated ranges: **`0x08004800-0x0800EFC7`** (42,952 bytes, the application)
  and **`0x0800F400-0x0800F40F`** (16 bytes, a version record).
- The version record is `"ADA9 Nicolls"` + `00 01 01 06`, which is exactly what
  Live parses (`Push/firmware_handling.py`, `VERSION_PREFIX =
  b'10F4000041444139204E69636F6C6C73'`) to get **firmware 1.16**. 1.16 matches the
  USB `bcdDevice` and forum reports that 1.16 (Live 9.2) is the last Push 1
  firmware.
- The first 18 KB of flash (`0x08000000-0x080047FF`) is **not in the file** - that is
  where a resident bootloader would live, so it is never rewritten by an update.

### Findings

- **Not encrypted.** Application entropy **6.82 bits/byte**, windows 5.87-6.88,
  0 windows above 7.9.
- **Plain ARM Thumb code.** 490 `bx lr` (`70 47`) and ~220 push/pop
  `{.., lr}`/`{.., pc}` pairs. Vector table at `0x08004800`: initial SP
  `0x20004B88`, reset `0x0800AEF1`, other handlers `0x08005CDx`.
- **MCU: STM32F1-class (inferred).** Literal pool contains the STM32F1 USB
  full-speed device block `0x40005C00` and its packet memory `0x40006000`, F1 RCC
  `0x40021000`, F1 flash controller `0x40022000`, F1 GPIOA `0x40010800` (13 refs),
  F1 ADC1 `0x40012400`; **zero** references to STM32F2/F4 addresses (RCC
  `0x40023800`, flash `0x40023C00`, OTG `0x50000000`). Initial SP fits a 20 KB
  SRAM part. Consistent with an STM32F103-type chip (unverified: no die/teardown photo).
- **Integrity: Intel HEX line checksums only.** No signature, hash or CRC block
  found in the image or version record.
- Readable UI strings for the pad-calibration failure screen
  (`|Pad Calibration|`, `Please power Push off-and-on again`).
- **Bootloader mode exists:** Live's handshake treats an identity reply whose
  bytes are `1..16` as "device in bootloader mode" (`Push/handshake_component.py`).

### Authentication with Live (matters for custom firmware)

Live does a **challenge-response "dongle" handshake** with Push 1: it sends two
random numbers via SysEx (`DONGLE_PREFIX = START + (81,)`) and checks the reply
with `Live.Application.encrypt_challenge(key_index=1)`. So the stock firmware
holds a secret used to prove to Live it is a genuine Push. A custom firmware
would need to preserve that routine (or give up Live compatibility) - irrelevant
for a "beyond Ableton" firmware, important for a "better Push for Live" one.

### Reflash verdict: plausible, needs hardware to confirm

Plaintext Cortex-M3 + Intel HEX + no signature + a delivery channel that is just
a SysEx message is a promising combination. Unknowns:

1. Whether the bootloader (not in the file) verifies a checksum/signature over
   the received image, or checks read-out protection.
2. The exact SysEx flashing handshake (Live's C++ side sends it; it is not in the
   Python scripts). Capturing one update over USB with a real unit would settle it.
3. Brick risk looks bounded: the bootloader region is outside the update range,
   and the bootloader-mode identity suggests a recovery path - **unverified**.

## Updating

Firmware updates are pushed by Live when it detects an older version (forum
reports; Ableton's help page only says Push 1 works with all supported Live
versions). There have been no Push 1 firmware updates since 1.16 per KVR
forum users. No standalone updater exists.

## Existing community work (beyond Live)

- **carlborg/hardpush** (41 stars, 2017): Teensy 3.1 + USB host mini makes Push 1
  a standalone DIN-MIDI scale/keyboard controller with presets in EEPROM.
- **JBrumby/hardpush-esp32s3** (2026): hardpush ported to ESP32-S3 (Wi-Fi/BLE/RTP).
- **zazze/teensy_and_push1** (2026): Teensy 3.6/4.1 as USB host for Push 1 and USB
  device to an iPad: note mode, **8x8 step sequencer**, MIDI clock, LCD output.
- **renaudfv/teensy-push-mlr**: monome MLR on Teensy + Push 1.
- **m3astwood/pushy**, **deeg-deeg-deeg/push_mangl**: monome norns libraries/scripts.
- **fhchl/push4mixxx** (Mixxx mapping), **AceOutlaw/open-push** (Push with
  Reason/Seqtrak), **DrivenByMoss** (Bitwig, `Push1ControllerDefinition.java`,
  `Push1Display.java`), **net147/Push2Qml** (emulates Push 1 on a Push 2).

## Verdict

Push 1 is a dumb-ish controller with a real but small STM32 firmware. The
**external-brain path is proven** (multiple Teensy/ESP32 standalone sequencers
already exist) and needs no risk. The **reflash path is more open than
expected** - plaintext Intel HEX inside a SysEx, no signature - and is worth a
hardware test if someone has a spare unit. A realistic firmware goal would be
small: e.g. persistent standalone "User mode" behaviors or better LED/LCD
handling, since the MCU has little flash/RAM (about 60 KB app, 20 KB RAM).

**Best "improve" path:** a Teensy 4.1 / Raspberry Pi USB host running a
sequencer (start from teensy_and_push1 or hardpush). Reflash only as a research
side project.

## Provenance

- Firmware (Live 10.1 copy, intact):
  `https://github.com/gluon/AbletonLive10.1_MIDIRemoteScripts/blob/master/Push/Preset.syx`
  (121,030 bytes, SHA-256 `ba03ab300e729a1f7c7c59880a797cec134a5db0a8de0e6142daa65fd3aab60c`; Live 11 copy:
  `https://github.com/gluon/AbletonLive11_MIDIRemoteScripts` `Push/Preset.syx`,
  SHA-256 `9976dcfb54d27fa64e70675cba4aa7b87ef5cdc4dbadd0638da958b6c9d3dc04`,
  damaged). These are third-party mirrors of files shipped inside Live; the
  original lives in Live's `MIDI Remote Scripts/Push/` folder.
- Version parsing and handshake: decompiled `Push/firmware_handling.py`,
  `Push/handshake_component.py`, `Push/sysex.py`, `Push/push.py` in
  `https://github.com/gluon/AbletonLive12_MIDIRemoteScripts`
- USB IDs: `https://github.com/linuxhw/HWInfo` (dump under
  `Desktop/Gigabyte Technology/EP45/EP45T-UD3R/848F0197A348/UBUNTU-20.04/...`)
- Firmware 1.16 as last version: `https://www.kvraudio.com/forum/viewtopic.php?p=6285822`
- Ableton help: `https://help.ableton.com/hc/articles/209072569-Using-Push-1-with-the-latest-version-of-Live`
  (not fetched: site returns 403 to automated clients)
- LCD SysEx: `https://cycling74.com/forums/how-to-control-the-push-lcd-with-sysex-messages`,
  `https://github.com/zazze/teensy_and_push1`,
  `https://virtualdj.com/forums/212534/VirtualDJ_Technical_Support/How_does_Sysex_LCD_text_work_.html`
- Community: `https://github.com/carlborg/hardpush`,
  `https://github.com/JBrumby/hardpush-esp32s3`,
  `https://github.com/renaudfv/teensy-push-mlr`, `https://github.com/m3astwood/pushy`,
  `https://github.com/fhchl/push4mixxx`, `https://github.com/AceOutlaw/open-push`,
  `https://github.com/git-moss/DrivenByMoss`, `https://github.com/net147/Push2Qml`
- Analysis scripts: `ihex.py` (local analysis script, not committed), `fwinfo.py`, `isa.py`, `periph.py`
  (entropy, ISA signature counts, peripheral-address literals).
