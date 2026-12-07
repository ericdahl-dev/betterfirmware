# Akai APC64

**Type:** Modern Ableton/standalone pad controller: 64 RGB velocity pads with
**poly aftertouch**, 8 touch faders, 8 CV/Gate ports, MIDI, a built-in
standalone sequencer.
**Reflash target:** **Likely — the firmware is unencrypted.** (One unknown: whether
the device bootloader enforces secure boot. See caveats.)
**Also strong:** Custom Mode (Project Editor) + standalone MIDI/CV, no firmware
access required.

## Why this one is different from the mk1 Akais

The APC Key 25 / APC mini / MIDIMIX are dumb surfaces with no real firmware. The
APC64 is the opposite: it runs a substantial embedded application — a standalone
sequencer, Custom Mode, and drives external gear over MIDI and 8 CV/Gate outputs.
Genuine firmware worth caring about, and (per the analysis below) a realistic
reflash target.

Capabilities: 64 RGB velocity pads with poly aftertouch; 8 touch faders; 8
CV/Gate ports (3.5 mm TS); class-compliant USB-MIDI; USB-powered; up to 6 units;
standalone sequencer; Custom Mode editable per-pad via the APC64 Project Editor.

## Firmware: obtained and analyzed

The vendor FAQ implies the firmware is account-gated, but the **updater installers
are on inMusic's public CDN** (no login), linked from the Akai downloads page:

- Current firmware **1.2.1.6**, Updater **1.0.7**.
- Mac: `APC64 Firmware Updater For Firmware 1.2.1.6 (Updater 1.0.7).dmg` (7.46 MB)
- Win: `Install Akai Professional APC64 Firmware Updater ... .exe` (44.9 MB)
  Both under `https://cdn.inmusicbrands.com/akai/`.

The Mac DMG was extracted (in a disposable sandbox VM) and the firmware pulled
from the updater app bundle: `Contents/Resources/UpdateImage.rbin`, **450,060
bytes**.

### Findings

- **Not encrypted.** Entropy **6.014 bits/byte**; 0 of 55 windows exceed 7.9.
  (Encrypted firmware would be a flat ~8.0, as the Behringer XR18 image is.)
- **Readable code and symbols** throughout — e.g. source paths
  `C:/Dev/projects/adab/trunk/device/fsl_flexspi.c` and NXP SDK function names
  (`FLEXSPI_UpdateLUT`, `LPUART`, `edma`, `lpi2c`, ...).
- **MCU: NXP i.MX RT** (ARM Cortex-M). The whole NXP MCUXpresso `fsl_*` SDK is
  present, and the region load addresses sit at `0x6000_0000` — the i.MX RT
  FlexSPI XIP window, so the firmware runs execute-in-place from external QSPI
  flash. Well-documented chip family with a public SDK and toolchain.
- **Integrity = CRC only.** The container is an `!Rbn` ("RBIN") format with a
  region table; every integrity string is CRC16/CRC32
  (`rbin client: Invalid CRC in Region %u 0x%08x != 0x%08x`). **No RSA / ECDSA /
  Ed25519 / SHA / "signature" strings anywhere in the image.** The format itself
  does no cryptographic verification.
- **Secondary MCU:** the image also carries an **MSP430 FRAM BSL** updater path
  (`MSP430FRAM BSL Driver: ... CRC16`), so the main i.MX RT firmware reflashes a
  secondary MSP430 (likely the pad/LED matrix or power) too. The `.rbin` appears
  to bundle firmware for both chips as separate regions.
- **Transport:** delivered over **USB-MIDI SysEx**; the device is the "rbin
  client", the desktop app the host. (Built on a shared Rane/inMusic
  `MidiFirmwareUpdatePerformer` framework.)

### Reflash verdict: likely feasible — best non-FM-1 candidate

Plaintext firmware + a documented MCU (i.MX RT) + CRC-only integrity is most of
the battle. This is far more open than the XR18's encrypted, on-device-signed
wall.

**Caveats (not yet confirmed):**

1. **CRC is not a signature, but the bootloader might still check one.** The
   `.rbin` format has no signature, but the device's own bootloader could verify
   one before accepting an update, or i.MX RT **secure boot (HAB)** could be
   enabled with fuses blown — in which case a modified (even plaintext) image
   would be refused at boot. Unknown from the file alone; needs the device.
2. Modding is still a reverse-engineering project: decode the `!Rbn` region
   format and its CRCs, the SysEx update command set, and the memory map, then
   build against the NXP SDK. Feasible, not trivial.

### To go further (needs the hardware)

- Confirm whether HAB/secure boot is enforced (read the device, or test a
  CRC-correct repacked image — only with a unit you can recover).
- Fully decode the `!Rbn` region table (offsets, load addresses, per-region
  CRC) — can be done from the file now, no hardware.
- Map the SysEx update protocol from the updater binary
  (`Contents/MacOS/FirmwareUpdater`, 28 MB Mach-O) — no hardware.

## Where the value is today (no firmware access)

Even without reflashing, the APC64 is the richest external-brain target of the
Akais: standalone, Custom Mode reprograms grid + faders, and MIDI + 8 CV gates
can sequence and control hardware synths and modular with no computer.
