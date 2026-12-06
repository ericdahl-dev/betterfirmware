# Akai APC Key 25 (mk1)

**Type:** Ableton-style controller: 25 mini keys, an 8×5 clip grid, 8 knobs,
single-color LEDs.
**Reflash target:** **No** (class-compliant USB-MIDI, no firmware to flash).
**Best path:** External brain over **MIDI**.

## Firmware situation

This is the **first-gen (mk1)** unit. It is a class-compliant USB-MIDI device —
the OS auto-installs it, no driver and no Akai software required. There is **no
published firmware update** for the mk1 from Akai or the community; only the
**mk2** generation (RGB pads) got a MIDI firmware updater.

The device barely has "firmware" in the moddable sense: the MCU scans the key/pad
matrix, reads the knob ADCs, sends MIDI, and lights LEDs when the host tells it
to. No DSP, no logic, no exposed bootloader. Making the device itself "smart"
would mean opening it, identifying the MCU, finding an SWD/ISP header, and
writing firmware from scratch — a hardware project with limited payoff.

## Where the value is: MIDI

The whole surface is generic MIDI I/O:

- Pads send note on/off; the grid LEDs are set by sending MIDI back (velocity
  selects the color — green/red/yellow, solid or blinking).
- Keys send normal note messages; knobs send CCs.
- Nothing is hard-wired to Ableton; that is just the default host.

With host software (or a companion MCU acting as USB host) it can become a
standalone step sequencer, stream deck, lighting board, launcher, or a controller
for your own apps — no reflashing. The exact note/CC/LED map can be documented on
demand.
