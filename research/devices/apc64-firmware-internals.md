# APC64 firmware internals (a3: device-code reverse engineering)

Static analysis of the APC64's on-device firmware, extracted from the official
`UpdateImage.rbin` (firmware 1.2.1.6) with [`tools/apc64/rbin.py`](../../tools/apc64/rbin.py).
This is the "what is the device actually running" map that a full Ghidra pass
builds on. Reproduce it with [`tools/apc64/analyze.py`](../../tools/apc64/analyze.py).

> No vendor firmware is committed. Supply your own `UpdateImage.rbin` from the
> official updater (see the tools README).

## Platform

- **MCU:** NXP i.MX RT (Cortex-M7), ARMv7-M, **little-endian, Thumb-2**.
  Ghidra language id `ARM:LE:32:Cortex`.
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

## Integrity / security posture (so far)

- Region integrity is **CRC32 only** (per-region, checked by the bootloader —
  "Invalid CRC in Region %u"). No signature in the container format.
- Whether the i.MX RT **HAB secure boot** is fused on (which would reject a
  modified image regardless of CRC) is **not determinable from the image
  alone** — it depends on the device's OTP fuses. Unknown until tested on
  recoverable hardware.

## Status and next steps

Done (this pass): platform id, region map, vector table + reset entry, subsystem
inventory from strings, Ghidra project loader.

Next (full Ghidra pass, needs the tool installed):
1. Load with `ghidra_load.py`, auto-analyze, apply the string-derived function
   names above.
2. Walk from `midiProcess` / SysEx parsing to the bootloader entry to confirm
   the a2 write-path framing (the one piece a2 left unverified).
3. Map the LED/pad matrix driver — the most useful target for custom firmware
   (richer LED control, custom modes) and the "external brain" bridge.
