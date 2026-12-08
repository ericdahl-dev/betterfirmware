# APC64 firmware internals (a3: device-code reverse engineering)

Static analysis of the APC64's on-device firmware, extracted from the official
`UpdateImage.rbin` (firmware 1.2.1.6) with [`tools/apc64/rbin.py`](../../tools/apc64/rbin.py).
This is the "what is the device actually running" map that a full Ghidra pass
builds on. Reproduce it with [`tools/apc64/analyze.py`](../../tools/apc64/analyze.py).

> No vendor firmware is committed. Supply your own `UpdateImage.rbin` from the
> official updater (see the tools README).

## Platform

- **MCU:** NXP **i.MX RT1060 family** (RT1062 most likely — Cortex-M7,
  ARMv7-M, little-endian, Thumb-2). Identified by the clock-controller
  fingerprint in the image: CCM at `0x400FC000` and CCM_ANALOG/PMU at
  `0x400D8000`, with code XIP from external FlexSPI NOR at `0x60000000`
  (so RT1062, not the internal-flash RT1064). Ghidra language id
  `ARM:LE:32:Cortex`.
- **Execution:** XIP from QSPI NOR flash, mapped at `0x60000000` (FlexSPI).
- **Internal project codename:** `adab` (paths like
  `C:/Dev/projects/adab/trunk/...`). Built on the NXP MCUXpresso SDK
  (`fsl_flexspi.c`, serial_manager, LPUART debug console, USB device HAL).
- **Board tag string:** `Board: [ADAB] APC64 PCB Rev %c`.
- **Version string:** `Image: Application, Version: %i.%i.%i.%i`.

## Region map

The `.rbin` holds three code regions (see `rbin.py info`):

| load addr | size | role |
|---|---|---|
| `0x6007d000` | 68896 B | standalone **FlexSPI bootloader / flash driver** (its own copy of `fsl_flexspi.c`, `FLEXSPI_UpdateLUT`, FlexSPI config block) |
| `0x60095000` | 38036 B | **application vector table + boot stub** (also carries a FlexSPI driver copy) |
| `0x6009e4a0` | 342944 B | **main application code** — the vectors point here |

The app vector table is at the start of the `0x60095000` region:

```
SP        0x20000800      (DTCM stack top)
Reset     0x600b985d      -> in the 0x6009e4a0 code region
NMI/Fault 0x600b99xx      (same code region)
```

So `0x60095000` and `0x6009e4a0` are one linked firmware image (table + code);
`0x6007d000` is the separate bootloader that receives the SysEx update and
writes flash. Load all three in one Ghidra program ([`ghidra_load.py`](../../tools/apc64/ghidra_load.py))
so the cross-region vectors resolve.

## What the strings tell us (RE targets)

The app is a debuggable build with assertion paths and named functions in its
log strings — directly usable as Ghidra labels. Notable subsystems:

- **USB MIDI device stack:** `Initializing USB MIDI Device Drivers`,
  `usb/usbd_device_driver_hal.c`, endpoint asserts. This is the class-compliant
  USB-MIDI interface the host talks to.
- **MIDI engine:** `midiProcess`, `midiSendSysEx`, `midiRecvPayload`,
  `midiGetQueue`, `midiPurgeFromBuffer`, `midiWriteComplete`, per-port tx
  buffers, and SysEx framing errors (`received SysEx END without an ID?`). This
  is where the firmware-update SysEx (reversed in a2) is parsed.
- **Control surface:** `ctrl_platform/buttons.c`, `drivers/mgrADC.c` (the
  touch strip / analog), `Drum Pad 1..16`, `LED Level`, `MIDI Channel`.
- **Operating modes:** `Custom (APC64)`, `DAW (APC64)`, `MIDI (APC64)`,
  `MIDI-DIN` — the mode switch surface users see.
- **Debug console:** LPUART serial port (`lpuart_adapter.c`,
  `serial_port_uart.c`) — there is a UART debug output on the PCB.

## Peripheral and application map (RE pass 2)

Reproduce with `tools/apc64/wordscan.py` (tallies peripheral base addresses
referenced in the image) and `perimap.py` (disassembly-based), plus string
analysis. The hardware the firmware actually drives:

| subsystem | how it's driven | evidence |
|---|---|---|
| **Color LCD** | **SPI TFT** over FlexIO-SPI + LPSPI with eDMA (not the parallel eLCDIF) | `Detecting TFT LCD`, `FLEXIO_SPI_Master*`, `EDMA_LpspiMasterCallback`, `g_lpspiEdmaPrivateHandle` |
| **8 faders** | **ADC2** (`0x40404000`, the most-referenced peripheral, x86) | `Fader 1`..`Fader 8` |
| **Touch strips** | separate controller over a **digital comms bus** (LPI2C) | `ERROR - Loss of Touchstrip Communications Detected!`, `LPI2C_Master*` |
| **8 CV outs + gate** | **FlexPWM4** (`0x401EC000`, x59) → PWM-derived CV; gate via GPIO/clock | `CV1`..`CV8 Channel/Source`, `Gate Length`, `Gate-Legato`, `CLOCK_ControlGate` |
| **RGB pad grid / buttons** | GPIO1 (`0x401B8000`) + GPIO5 (`0x400C0000`); LED brightness via PWM | `buttons.c`, `LED Level`, `Drum Pad 1..16` |
| **Sequencer clock** | **GPT** general-purpose timer (`0x400E8000`) | `GPT_PR_PRESCALER_MASK`, `tcrPrescaleValue` |
| **USB MIDI** | USB1 OTG (`0x402E0000`), class-compliant | `usbd_device_driver_hal.c`, `umidiGetSendPayload` |
| **Debug** | LPUART serial | `lpuart_adapter.c` |

So the 8 CV outputs are **PWM-filtered, not a dedicated DAC chip** — a practical
detail for any custom firmware that wants to drive them.

### Application architecture

The app is **C++ with a page/widget UI framework**. The step sequencer and its
config are UI "pages" — class names visible in the image (and therefore in the
vtables/RTTI once Ghidra analyzes it):

- `CPageStepSequencer`, `CPageStepSeqConfig`, `CPageSwing`, `CPageScreenSaver`,
  `CTestScreenWidget`.
- Sequencer surface: `StepSeq Config`, `Sequence `, `Last Step`, `Swing`,
  `Swing Enable`, `Save Disabled`.
- A **scale table**: `Chromatic`, `Major`, `Minor`, `Dorian`, `Phrygian`,
  `Lydian`, `Mixolydian`, `Locrian`, `HarmMinor`, `MldcMinor` (melodic minor),
  `Blues`, with `Out of Scale` handling.

These are the highest-value patch/extension targets: the scale table and the
step-sequencer page are exactly where "make it sequence the way we want" lives.

## Scale system and sequencer internals (RE pass 3)

The two concrete targets for a "make it sequence the way we want" patch are now
located in the image. Reproduce the scale dump with `tools/apc64/scales.py`.

### Scale table — found, mapped, patchable

Scales are stored as **precomputed note-maps**: each is the ascending list of
every allowed MIDI note `0..127` (Chromatic in C = all 128 bytes `00..7f`; a
7-note scale ≈ 75 bytes; a pentatonic ≈ 54; whole-tone ≈ 64). An **index table**
of `{ptr:u32, len:u32}` entries at VA `0x600e6504` points at each note-map; the
note-map blob begins at VA `0x600e40e8`.

The firmware precomputes **16 scale types × 12 root keys = 192 note-maps**. The
16 types (all identified by `scales.py`):

> Chromatic, Major, Minor (natural), Harmonic Minor, Melodic Minor, Dorian,
> Phrygian, Lydian, Mixolydian, Locrian, Major Pentatonic, Minor Pentatonic,
> Blues, Double Harmonic (Byzantine), Hungarian Minor, Whole Tone.

**Patch cost:** changing an existing scale in place (same note count) is a
byte edit of its note-map, then `rbin.py pack` (which recomputes the region
CRC32). Adding a scale type, or changing a scale's length, means rebuilding the
note-map blob, its 192 index entries, and the type count/name table — bigger,
but still plain data with no crypto in the way. The only remaining gate is
whether the device's secure boot accepts a modified image (hardware-only; see
below).

### Step sequencer — anchored for the full Ghidra pass

The UI is C++ with recoverable RTTI. For the step sequencer:

- Class `CPageStepSequencer` (base `CPage`), RTTI type-name at VA `0x600d9134`,
  type_info at `0x600d914c`, **vtable at VA `0x600d9fcc`**. First virtual
  methods: `0x600a7cab`, `0x600a87e5`, `0x600aa355`, `0x600aa385`, `0x600a61e1`,
  `0x600b0175`.
- Also `CPageStepSeqConfig` (type-name VA `0x600d9110`).

The per-step data (note / velocity / probability / mutation / tie) is runtime
RAM state, so its layout comes from the **constructor** — found by locating
where the `0x600d9fcc` vtable value is stored into an object. That is a
function-trace best done in Ghidra proper (load with `ghidra_load.py`, then
start from the vtable). This pass gives the exact entry point for it.

## Integrity / security posture (so far)

- Region integrity is **CRC32 only** (per-region, checked by the bootloader —
  "Invalid CRC in Region %u"). No signature in the container format.
- Whether the i.MX RT **HAB secure boot** is fused on (which would reject a
  modified image regardless of CRC) is **not determinable from the image
  alone** — it depends on the device's OTP fuses. Unknown until tested on
  recoverable hardware.

## Status and next steps

Done: platform id (RT1062), region map, vector table + reset entry, the
peripheral map and app architecture above, the Ghidra project loader, and the
`wordscan.py` / `perimap.py` scanners.

Done (RE pass 3): the scale table (index at `0x600e6504`, 192 note-maps,
16 types × 12 keys, all identified) and the `CPageStepSequencer` vtable anchor
(`0x600d9fcc`).

Next (full Ghidra pass, needs the tool installed):
1. Load with `ghidra_load.py`, auto-analyze, recover the `CPage*` vtables, and
   apply the string-derived function names.
2. From the `0x600d9fcc` vtable, find the `CPageStepSequencer` constructor and
   read the per-step data structure layout (note / velocity / probability /
   mutation / tie) — the last piece for a custom-sequencer patch.
3. Confirm the CV path: trace `CLOCK_ControlGate` and the `CV*` config into the
   FlexPWM4 writes to see the volt-per-octave mapping.
4. Walk from `midiProcess` / SysEx parsing to the bootloader to confirm the a2
   write-path framing (the one piece a2 left unverified).
