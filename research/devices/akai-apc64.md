# Akai APC64

**Type:** Modern Ableton/standalone pad controller: 64 RGB velocity pads with
**poly aftertouch**, 8 touch faders, 8 CV/Gate ports, MIDI, a built-in
standalone sequencer.
**Reflash target:** **Unknown — not yet analyzed** (firmware is account-gated).
**Best path today:** Custom Mode (Project Editor) + its deep standalone MIDI/CV
capability, no firmware access required.

## Why this one is different from the mk1 Akais

The APC Key 25 / APC mini / MIDIMIX are dumb surfaces with no real firmware. The
APC64 is the opposite: it runs a **completely standalone sequencer** that works
without Ableton, has a **Custom Mode** that reprograms the whole grid and faders,
and drives external gear over **MIDI and 8 CV/Gate outputs**. There is a
substantial embedded application in here — genuine firmware worth caring about.

Capabilities (from Akai's support docs):

- 64 RGB velocity-sensitive pads, poly aftertouch.
- 8 touch faders.
- 8 CV/Gate ports (3.5 mm TS); CV source per port set in the Global Menu.
- Class-compliant USB-MIDI; USB-powered; up to 6 units at once.
- Standalone sequencer (functions without Ableton).
- **Custom Mode**, edited with the **APC64 Project Editor** software. Per pad:
  Note, Octave, MIDI Channel, Poly On/Off, Send to USB, Send to MIDI, Send to CV,
  Pad On Color, Pad Off Color.

## Firmware situation

- **Delivery is account-gated.** The firmware is downloaded only from the owner's
  registered inMusic account as a per-OS **standalone desktop updater app**. The
  support page names it "APC Firmware Update 1.1.0.14" (2024-era; not confirmed as
  the latest). There is no public firmware link.
- **Update mechanism:** run the installer, open the updater app with the APC64
  connected over USB, Scan For Device, Update Firmware. No SysEx or bootloader
  steps are documented publicly.
- **Not yet investigated:** because the image is behind a login, it has not been
  downloaded or analyzed. Whether it is encrypted/signed (inMusic firmware
  generally is) is unconfirmed. Treat the reflash path as open-question, not
  closed.

### To investigate the firmware (needs Eric)

1. Register the APC64 in the inMusic account and download the OS-matched
   **APC64 Firmware Updater** installer.
2. Hand the installer to a session. Then apply the standard methodology
   (see [`../methodology.md`](../methodology.md)): the updater app is a flasher
   like X-AIR-Edit — unpack it, pull the firmware payload it carries, measure
   entropy (encrypted vs. not), and check the updater binary for crypto to learn
   whether the key lives in the app or on the device.

## Where the value is today (no firmware access)

Even without touching firmware, the APC64 is highly repurposable:

- **Custom Mode / Project Editor** already reprograms the grid and faders and
  routes to USB, MIDI, or CV per pad.
- Standalone + MIDI DIN + 8 CV gates means it can **sequence and control hardware
  synths and modular with no computer** — a strong external-brain target, and a
  much richer one than the mk1 controllers.

## Open questions

- Is the shipping firmware encrypted/signed? (Determines whether custom firmware
  is even feasible.)
- What does the standalone sequencer's firmware expose that Custom Mode does not?
- Does the updater app carry the raw image, or stream it from inMusic at run time?
