# Akai MIDIMIX

**Type:** Mixer-style control surface: 24 knobs (3×8), 9 faders (8 + master),
mute / solo / rec-arm buttons with LEDs, plus Send All / Bank Left / Bank Right.
**Reflash target:** **No** (class-compliant USB-MIDI, no firmware to flash).
**Best path:** External brain over **MIDI**.

## Firmware situation

Class-compliant USB-MIDI, no driver required, no updatable firmware in the
moddable sense. Same dumb-but-clean surface as the APC controllers.

One wrinkle vs. the APCs: the MIDIMIX has an **onboard editor** (Akai's MIDIMIX
Editor) that remaps every knob/fader/button's MIDI CC and **stores the mapping
in the unit**. So it keeps a persistent config, but that is a fixed remapping
feature, not moddable firmware.

## Where the value is: MIDI

24 assignable knobs + 9 faders + 25 buttons with LED feedback is a strong generic
surface. Everything is CCs and notes; the mute/solo/rec LEDs light when the host
sends MIDI back. Repurpose for mixing, DAW control, lighting, app control, etc.,
from host software or a companion MCU — no reflashing.

## Related

Nearly identical to program against as the [APC Key 25](akai-apc-key25.md) and
[APC mini](akai-apc-mini.md). One "brain" framework could cover all three.
