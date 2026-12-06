# Akai APC mini (mk1)

**Type:** Ableton-style grid controller: 8×8 clip grid, 9 faders, single-color
LEDs.
**Reflash target:** **No** (class-compliant USB-MIDI, no firmware to flash).
**Best path:** External brain over **MIDI**.

## Firmware situation

This is the **first-gen (mk1)** unit. Class-compliant USB-MIDI, no driver
required, and **no published firmware update** for the mk1. Only the **mk2**
(RGB pads) got a firmware updater.

Like the APC Key 25, there is essentially no firmware worth modifying: the MCU
reads the button matrix and fader ADCs, speaks MIDI, and lights LEDs on host
command. No DSP, no bootloader exposed.

## Where the value is: MIDI

- 8×8 pads send note on/off; LEDs are set by sending MIDI back (velocity selects
  green/red/yellow, solid or blinking).
- 9 faders and the control buttons send CCs/notes.

A great generic grid-plus-faders surface to repurpose from host software or a
companion MCU. The exact note/CC/LED map can be documented on demand.

## Related

Nearly identical to program against as the [APC Key 25](akai-apc-key25.md) and
[MIDIMIX](akai-midimix.md). One "brain" framework could cover all three.
