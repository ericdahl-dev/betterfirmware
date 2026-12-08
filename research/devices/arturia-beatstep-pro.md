# Arturia BeatStep Pro

**Type:** Hardware step sequencer and controller: two 64-step mono/poly
sequencers, a 16-track drum sequencer, 16 velocity/pressure pads, 16 encoders,
touch strip (roller/looper), USB-MIDI, MIDI DIN in/out, 2x CV/Gate/Velocity out,
8 drum gates, clock in/out. Last firmware 2.0.1.6 (May 2018).
**Reflash target:** **Yes, very likely.** The official update file is public,
**unencrypted, plaintext STM32F1 code**, and protected only by **16-bit additive
checksums** that are fully identified and reproduced here (byte-identical
round trip). A community member has already shipped a working patched firmware
for the sibling KeyStep, which uses the **same `.led` format and the same
"midiplus" update path** (see Community work).
**Best path:** Small binary patches to the stock 2.0.1.6 image, repacked with
`tools/arturia/arturia_led.py`. In parallel, an "external brain" (MIDI processor plus the
SysEx settings protocol) for anything too big to patch.

This is the one device in this group the owner owns, so this doc goes deeper
than a first look. Nothing here was sent to a device.

## Firmware versions and where each file comes from

All files are public, no login, served from `dl.arturia.net` via the
downloads page (`https://www.arturia.com/support/downloads-manuals/product/beatstep-pro`,
which redirects `/api/download/products/beatstep-pro/firmware/<file>` to
`https://dl.arturia.net/products/beatstep-pro/firmware/<file>`).

| Version | Date (per Arturia page) | File | Size (hex text) | Fetched here |
|---|---|---|---|---|
| 2.0.1.6 (latest) | 2018-05-08 | `BeatStepPro_Firmware_Update_2_0_1_6.led` | 391,336 | yes |
| 2.0.1.0 | not shown | `BeatStepPro_Firmware_Update_2_0_1_0.led` | 391,336 | yes |
| 2.0.0.2 | 2017-06-23 | `BeatStepPro_Firmware_Update_2_0_0_2.led` | 383,096 | yes |
| 1.4.0.20 | 2016-04-05 | `BeatStepPro_Firmware_Update_1_4_0_20.led` | 346,016 | yes |
| 1.3.0.23 | 2015-11-18 | `BeatStepPro-MP-1.3.0.23-20151117.led` | 333,656 | no |
| 1.2.0.6 | 2015-09-23 | `BeatStepPro-MP-1.2.0.6-20150918.led` | 308,936 | no |
| 1.1.1.6 | 2015-08-03 | `BeatStepPro_Firmware_Update_1_1_1_6.led` | 296,576 | no |
| 1.1.0.3 | not shown | `BeatStepPro_Firmware_Update_1_1_0_3.led` | not shown | no |

**MIDI Control Center bundle.** MCC 1.11.1 (macOS `.pkg`, public at
`https://www.arturia.com/api/download/extra/mcc/MIDI_Control_Center__v1_11_1__2020_04_21_14h15__b1538.pkg`)
ships `/Library/Arturia/MIDI Control Center/Firmware/beatstep-pro_Firmware_Update_2.0.1.6.led`.
It is **byte-identical** to the download (SHA-256
`b144fe0872e0f9ca653078f3a73e8762e812505e9f9b3dfb49afb42171e7328c` for both).
The "MP" in two old file names is consistent with MIDIPLUS (see below).

## Container format (verified against the real file)

Reproduce with `tools/arturia/arturia_led.py <file>.led`.

- The `.led` file is **ASCII hex** (uppercase, one line). Decoded: 195,668
  bytes for 2.0.1.6.
- Decoded data is a stream of **records**: `u16 BE length L`, then `L` bytes:
  - 4-byte **product tag** `65 34 EA 3D` (the same in every BSP version
    checked: 1.4.0.20, 2.0.0.2, 2.0.1.0, 2.0.1.6). Other products use other
    tags (KeyStep `68 74 DA 3F`, KeyStep 37 `68 74 DA 51`, BeatStep `6A 04 DA 31`).
  - a **command stream**, each command = opcode + 5 parameter bytes
    (big-endian; "page" unit is 256 bytes):

    | op | params | meaning (inferred from structure) |
    |---|---|---|
    | `09` | `PPPP NNNN xx` | select page `PPPP` (present in every record; the only command in records for erased pages) |
    | `0A` | `OOOOOO LLLL` | load `LLLL` data bytes, which follow inline, into a RAM buffer at offset `OOOOOO` |
    | `0B` | `PPPP NNNN xx` | program the buffer to flash page `PPPP`, `NNNN` pages (BSP: 8 pages = 2 KB, one STM32F1 high-density flash page) |
    | `0D`, `0E` | `PPPP 0000 00` | final-record "finish" commands (exact semantics unverified) |
    | `00` | | end of commands in this record |

  - a **u16 little-endian checksum**: `(0x10000 - sum(all record bytes after the length field, excluding the checksum)) & 0xFFFF`.
- 2.0.1.6 has **112 records**: 94 carry 2048 data bytes each, 18 are
  page-select only (the erased tail, 0x08031800-0x0803A7FF). The last record
  programs page `0x03A8` and carries the `0D`/`0E` finish commands.
- **Flash layout written:** application slot **0x08003000-0x0803AFFF**
  (229,376 bytes = 112 x 2 KB). Code and data actually used end at
  0x080317B8 (190,392 bytes). **Nothing below 0x08003000 is ever written**, so
  the first 12 KB (Arturia/MIDIPLUS bootloader) is not part of any update file.

## Integrity check (identified and verified)

Two layers, both plain additive checksums, no crypto:

1. **Per record:** the u16 LE two's-complement sum above. All 112 records of
   every BSP file checked pass (0 bad).
2. **Whole image:** the last two bytes of the application slot (0x0803AFFE)
   hold `(0x10000 - sum(bytes 0x08003000..0x0803AFFD)) & 0xFFFF`, stored LE.
   2.0.1.6 stores `D7 5F` = 0x5FD7, which matches the computed value; 2.0.1.0
   (0x76CA), 2.0.0.2 (0x02A9) and 1.4.0.20 (0xDB09) also match. This is the
   same scheme dsgruss found on the KeyStep (see Community work).

**Round trip proven:** `arturia_led.py <stock>.led --repack image.bin --write new.led
--fix-image-sum` rebuilds 2.0.1.6, KeyStep 1.1.0.28 and KeyStep 37 1.1.6.579
**byte-identically** from the extracted images. A test image with one flipped
byte repacked with 0 bad record checksums and a correct new image checksum.

**No signature, no encryption:** whole-image entropy 6.17 bits/byte, 0 of 56
4 KB windows above 7.9; readable strings; a normal Cortex-M vector table at
offset 0.

What is **not** known: whether the bootloader also checks something not in the
file (for example a device-unique value), and whether STM32 read-out protection
(RDP) is set. Neither can be learned from the file.

## MCU and image map

- **MCU: STM32F103, high-density** (Cortex-M3), most likely a 256 KB / 48 KB
  part such as STM32F103VC. Evidence:
  - vector table at 0x08003000: initial SP `0x2000C000` (48 KB SRAM top),
    Reset `0x0800321D`, 48 non-zero IRQ vectors;
  - literal pool references to STM32F1-only peripheral bases (from
    `tools/arturia/stm32_periph_scan.py`): RCC `0x40021000` (x15), FLASH `0x40022000`
    (x8), GPIOA-E `0x40010800`-`0x40011800`, AFIO, EXTI, **USB FS device
    `0x40005C00` + PMA `0x40006000`**, ADC1, TIM1-4/6/7, SPI2/3, USART1,
    **DAC** `0x40007400`, DMA1/2. DAC, SPI3, TIM6/7, DMA2 and GPIOE exist only
    on high-density (or larger) F103 parts, and
    the app slot reaching 0x0803B000 needs at least 256 KB of flash.
  - Exact part number unverified until someone reads the chip marking.
- **Toolchain:** ARM Compiler 5 (Keil). The startup is armcc's `__main` /
  `__scatterload` / `__decompress1`, and the `SIGPVFN: Pure virtual fn called`
  and `SIGRTMEM: Out of heap memory` strings at 0x080035B4 come from the ARM C
  library. An earlier draft of this page said IAR; the
  [internals write-up](arturia-beatstep-pro-internals.md) corrects it. C++ with
  virtual methods.
- An earlier draft also listed **UART5** (x17). That was a false positive: the
  `0x40005000` literals are the USB library's endpoint registers. USART1 (DIN
  MIDI) is the only UART in use.
- **USB strings** (UTF-16 descriptors at 0x080305B2): `Arturia`,
  `Arturia BeatStep Pro`, `Arturia BeatStepPro`, `BeatStepPro OutEditor`.
  Very few other strings: the UI is LEDs and a 3-digit display, so there is
  little text to anchor on.
- **Rough map** (`tools/arturia/imgmap.py`, 8 KB windows):

  | range | content |
  |---|---|
  | 0x08000000-0x08002FFF | bootloader (not in the update file) |
  | 0x08003000-0x0802EFFF | Thumb-2 code (entropy 6.3-6.7) |
  | 0x0802F000-0x080317B7 | data/tables, USB descriptors (entropy 5.9, then sparse) |
  | 0x080317B8-0x0803AFFD | erased (0xFF) |
  | 0x0803AFFE-0x0803AFFF | whole-image checksum |
  | 0x0803B000-0x0803FFFF | not written by updates (20 KB); possibly settings storage, unverified |

  Where the 16 projects live (internal flash vs external SPI flash on SPI2/SPI3)
  is not yet known.
- **Version diffs:** 2.0.1.0 vs 2.0.1.6 differ in 157,845 of 229,376 bytes
  (code shifted, not a small patch), so version diffing will not isolate
  features cheaply; work from 2.0.1.6 directly.

## How MIDI Control Center delivers the update

From MCC 1.11.1's `Resources/BeatStepPro.json` and the MCC Mach-O binary
(strings and a light disassembly with capstone; not run):

- **Device identity:** USB VID `0x1C75` (Arturia, 7285), normal-mode PID
  **`0x0287`** (647), Arturia SysEx manufacturer `00 20 6B`, family `02 00`,
  member `07 00`.
- **Updater:** `"name": "midiplus"`, **bootloader PID `0x0207`** (519), file
  pattern `*.led`, `productCode: 62`, `productKey: [90,87,110,40,60,78,62]`
  (ASCII `ZWn(<N>`; every "midiplus" device uses `ZWn(<N` plus its product code).
  The same updater class serves BeatStep, KeyStep, MiniLab mkII, KeyLab mkII,
  DrumBrute and others, which supports the reading that MIDIPLUS (the
  Taiwanese OEM) builds this hardware platform. What the product key is used
  for (handshake or obfuscation) is **unverified**; the `.led` payload itself is
  not obfuscated.
- **Transport:** USB-MIDI to the separate bootloader device. MCC strings for
  this path: `<-- Sending start update msg to bootloader`, `<-- Sending chunk`,
  `<-- Resend last chunk`, `Page count acknowledge error`,
  `Block burn acknowledge error`, `Full burn acknowledge error`,
  `Firmware file verify error`, `received ack 0x`,
  `Can't open device with normal USB Ids. Maybe the device is already in bootloader mode.`,
  and the bootloader's port name `BeatStep Updater`. So: a start message, one
  chunk per `.led` record (each record is self-checksummed), per-block and
  whole-image acknowledgments from the device, and a final verify.
- **SysEx framing: not yet confirmed.** One updater routine in MCC (around VA
  `0x1002F9643`) builds SysEx `F0 51 54 18 <3 x 7-bit count> 29 F7` and data
  messages `F0 <csum lo> <csum hi> 51 54 18 <3 x 7-bit index> <up to 32 bytes> F7`.
  It is in the updater code block, but it was **not** tied to the MIDIPlus class
  in this pass, and it copies data bytes raw (which only works for 7-bit data),
  so it may belong to another updater. A passive USB-MIDI capture of a stock
  update settles this (see safe experiments).
- **Bootloader entry:** MCC normally switches the unit into update mode itself
  (the display shows `UPD`). To force it: **hold Play + Stop + Record while
  powering on** (Arturia support, quoted in a KVR thread and in Arturia's
  firmware-update FAQ). Since 1.4.0.20 there is also a hard reset
  (PRST/LINK + << + >> + LST STEP at power-on; wipes projects).
- **Recovery reports:** a KVR user's BSP stuck in `UPD` after a failed 2.0.1 to
  2.0.1.6 update was recovered by connecting USB only (no power-isolation Y
  cable), forcing bootloader mode, and re-running MCC.

### Is there a way back if a flash goes wrong?

- **First line: the stock bootloader.** It occupies 0x08000000-0x08002FFF and
  is never in an update file, so a bad application flash leaves it intact.
  Play/Stop/Record at power-on reaches it; MCC can then re-flash stock. This
  is how the KVR "stuck in UPD" BSP was recovered. (A VCV forum user's
  original BeatStep stuck in bootloader mode in 2024 had no reported fix, so
  recovery is not guaranteed, but the cause there was the host not detecting
  the bootloader, not a lost bootloader.)
- **No USB DFU ROM.** The STM32F103's built-in system bootloader supports
  **USART1 only** (ST AN2606); USB DFU (`0483:df11`) exists only on the
  connectivity-line F105/F107 and newer families. So there is no
  plug-in-and-DFU fallback on this chip.
- **Last resort (case open):** SWD, or the ROM USART1 bootloader via the BOOT0
  pin. If RDP level 1 is set, these can mass-erase but not read, and a mass
  erase also destroys the Arturia bootloader, which is not available in any
  public file. So **dumping the bootloader over SWD (if RDP allows) is the most
  valuable hardware step** before risky experiments.
- Risk ranking: an application-only patch that keeps the bootloader untouched
  is recoverable the same way a failed official update is.

## Community work

- **KeyStep firmware patch (same format, same updater):** David Gruss,
  "Reverse Engineering the Arturia KeyStep Firmware" (2020). Decoded the
  `.led` hex, the 2078-byte frames, the per-frame and whole-program checksums
  (found by disassembling MCC), identified an STM32F103VCT6 from the board,
  patched 8 immediates in `LightControl_SetOctaveLights` to stop the octave LED
  flashing, and reports the **patched firmware installed and worked**. This is
  the strongest evidence that MIDIPLUS-platform bootloaders accept modified
  images with correct checksums. https://dsgruss.com/notes/2020/10/02/keystep1.html
- **SysEx for settings:** Arturia publishes no SysEx spec. The original
  BeatStep's protocol was reverse-engineered by untergeek.de (2014):
  set `F0 00 20 6B 7F 42 02 00 pp cc vv F7`, get `F0 00 20 6B 7F 42 01 00 pp cc F7`.
  A commenter there reports encoder-value setting working on a BSP.
  https://www.untergeek.de/2014/11/taming-arturias-beatstep-sysex-codes-for-programming-via-ipad/
- **The full BSP parameter map is in MCC itself:** `BeatStepPro.json`
  (57 KB, `"protocol": "arturia_v2"`) lists every global setting as
  `paramId 65 (0x41)` + item id (for example 12 MCU/HUI, 64-69 per-sequencer
  MIDI channels, 70-77 CV pitch/gate modes and 0 V/1 V notes, 16-22 clock and
  sync, 32-37 metronome, 96-102 transport, 48-63 drum pad notes, 109-124 pad
  channels), plus bulk layouts for projects (`paramIds 100,102,103,109,110,111`
  = swing, random, probability, tempo), sequencer patterns (steps sent "in 2
  bulks as FW does not support larger bulk") and "16 SCENES - 3 SONGS - 16
  patterns". Applying the BeatStep byte layout to these ids is **inferred, not
  tested** on a BSP.
- **Project files:** Arturia forum thread on the `.beatsteppro` schema
  exported by MCC: https://forum.arturia.com/t/trying-yo-understand-the-beatsteppro-file-schema-exported-from-mcc/2725 (not read in full; page blocks automated fetches).
- **Custom firmware for the BSP itself:** none found (GitHub and forum searches,
  December 2026).
- Related: Behringer, Akai and others now publish firmware tooling
  (e.g. MusicTribeOpenSource `PRO800-Firmware-Packer`), but nothing exists for
  MIDIPLUS-built Arturia devices beyond the KeyStep write-up.

## What could be improved

**Firmware patch (small, data or constant changes first):**
- Behavior constants and tables: LED behavior (the KeyStep patch is the model),
  default values, velocity curves, CV pitch scaling tables, gate lengths, clock
  divisions, the knob-acceleration table.
- Sequencer tweaks that users ask for: per-step ratchets (a forum commenter in
  the KeyStep Pro firmware thread notes "that ratcheting feature is also a
  request for the BeatStep Pro"), a scale/quantize mode for note input
  (Arturia forum feature request, BSP category), more MIDI CC encoders
  (Arturia forum feature request). Feature requests list:
  https://forum.arturia.com/c/step-hardware/beatstep-pro/261 and the Gearspace
  "BeatStep Pro feature request thread"
  https://gearspace.com/threads/beatstep-pro-feature-request-thread.1018920/
  (contents not read: blocked to automated fetches). New features like
  ratchets need real code in the sequencer engine: possible (plaintext C++,
  ~38 KB of free flash in the app slot), but a Ghidra project, not a byte edit.
- Arturia stopped at 2.0.1.6 in 2018, so any fix is owner-made or nothing.

**External brain (no firmware risk):**
- A small MIDI processor (Pico, Teensy, or a Raspberry Pi with a USB host)
  between the BSP and the synths can add ratchets, probability, scale quantize,
  CC remap and song chaining on the MIDI stream today.
- The SysEx settings protocol plus the MCC parameter map make a full
  librarian/editor possible (project and pattern backup/restore,
  song-mode-like project switching), replacing MCC on Linux.

## Safe first experiments (not done; owner's hardware, in order of risk)

1. **Read-only checks.** Note the firmware version MCC reports. Back up all 16
   projects with MCC (Project Browser) to `.beatsteppro` files. On Linux,
   `lsusb` should show `1c75:0287` (expected from the JSON; unverified).
2. **Confirm the way back before anything else.** Power on holding
   Play + Stop + Record; the display should show `UPD` and the host should see
   a new USB device (expected PID `0x0207`, port `BeatStep Updater`). Power-cycle
   to leave. No flash write happens in this step.
3. **Capture the protocol passively.** Re-flash the **stock** 2.0.1.6 file with
   MCC (the normal, supported update) while logging USB-MIDI (macOS: MIDI
   Monitor with its spy driver; Windows: USBPcap + Wireshark). This documents
   the MIDIPlus framing at no extra risk.
4. **Byte-identical re-flash of a repacked stock image.** `arturia_led.py`
   output for the unmodified image is byte-identical to the official file, so
   flashing it is the same as step 3 and proves the tool chain end to end.
5. **Only then, a trivial patch** (for example a one-byte change in a lookup
   table with an obvious visible effect), repacked with `--fix-image-sum`, with
   steps 1-2 already proven so recovery is known to work.

## Verdict

The most reflashable device in this group. Plaintext STM32F103 firmware,
public update files back to 2015, a fully understood container with additive
checksums reproduced byte-for-byte, an update path that never touches the
bootloader, and a direct precedent (patched KeyStep firmware accepted by the
same updater family). Open questions are device-side: RDP state, exact MCU
marking, the MIDIPlus SysEx framing, and whether the bootloader enforces
anything beyond the checksums.

## Provenance

- Downloads page and file list: https://www.arturia.com/support/downloads-manuals/product/beatstep-pro
- Firmware host: https://dl.arturia.net/products/beatstep-pro/firmware/BeatStepPro_Firmware_Update_2_0_1_6.led (and the other names in the table)
- MCC 1.11.1 pkg: https://www.arturia.com/api/download/extra/mcc/MIDI_Control_Center__v1_11_1__2020_04_21_14h15__b1538.pkg
- BSP manual 2.0: https://www.arturia.com/api/download/products/beatstep-pro/manual/beatstep-pro_Manual_2_0_EN.pdf
- Arturia firmware-update FAQ (bootloader combos per device): https://support.arturia.com/hc/en-us/articles/4405748009362-MIDI-Control-Center-MCC-Firmware-Update (page blocks automated fetches; combo quoted via search results and the KVR thread)
- BSP hard reset: https://support.arturia.com/hc/en-us/articles/4405748280722-BeatStep-Pro-Hard-Reset
- KVR "Beatstep Pro bricked? Stuck in update mode...FIXED": https://www.kvraudio.com/forum/viewtopic.php?t=546973
- dsgruss KeyStep RE: https://dsgruss.com/notes/2020/10/02/keystep1.html
- untergeek BeatStep SysEx: https://www.untergeek.de/2014/11/taming-arturias-beatstep-sysex-codes-for-programming-via-ipad/
- ST AN2606 (system memory boot mode): https://www.st.com/resource/en/application_note/an2606-introduction-to-system-memory-boot-mode-on-stm32-mcus-stmicroelectronics.pdf
- Analysis here: `tools/arturia/arturia_led.py`, `tools/arturia/stm32_periph_scan.py`, `tools/arturia/imgmap.py` (December 2026). Vendor files are never committed.
