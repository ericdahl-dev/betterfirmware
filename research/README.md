# Device research

Investigation of specific gear: what it is, whether its firmware can be
modified, and the most practical way to make it better.

Each device was looked at hands-on where possible (downloading and analyzing the
actual firmware or editor binaries), not just from spec sheets. See
[`methodology.md`](methodology.md) for how.

## Summary

| Device | Reflash target? | Why | Best "improve" path |
|---|---|---|---|
| [mVave FM-1](devices/mvave-fm1.md) | **Yes** | Open firmware, active mod scene | Custom firmware modules |
| [Behringer XR18](devices/behringer-xr18.md) | No | Firmware encrypted + signed on-device | External brain over **OSC** |
| [Akai APC Key 25 (mk1)](devices/akai-apc-key25.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai APC mini (mk1)](devices/akai-apc-mini.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai MIDIMIX](devices/akai-midimix.md) | No | Class-compliant USB-MIDI, no firmware to flash | External brain over **MIDI** |
| [Akai APC64](devices/akai-apc64.md) | **Likely** | Firmware analyzed: unencrypted, CRC-only, NXP i.MX RT. Reflashable unless the bootloader enforces secure boot | Reflash (best non-FM-1 candidate), or Custom Mode + **MIDI/CV** |
| [Akai MPX8](devices/akai-mpx8.md) | **Data only** | Update image analyzed: unencrypted, byte-sum checksum only, whole-flash (Medeli OEM, external NOR) - but it is a **data ROM** (samples, strings, fonts, tables), not CPU code. The program lives in the A2's internal ROM, not in this file | Swap the factory sample bank / edit strings, fix checksum, reflash; custom code firmware not possible via SD update |

## The pattern so far

Devices split into two groups:

- **Open: reflash it.** The FM-1 is the lone example here so far. The firmware
  is open, documented, and has a community (The Firmware Hub, fm1-dock). This is
  the "literal firmware" work.
- **Closed or brainless: give it a brain over its protocol.** Everything else.
  The XR18 is locked (encrypted, on-device signature check) but exposes a deep
  OSC control surface. The Akai controllers have essentially no firmware worth
  touching, but are fully controllable over MIDI, including their LEDs.

The second group is the larger one, and the three mk1 Akai controllers are
nearly identical to program against. A single "brain" framework (read controls,
drive LEDs, load per-device profiles) would cover all of them, and it is the
same shape as an external controller bridge.

The **APC64** is a third case, and the most promising find after the FM-1. Its
firmware was obtained (the updater is a public CDN download) and analyzed:
**unencrypted**, CRC-only integrity, running on an NXP i.MX RT MCU, delivered over
USB-MIDI SysEx. That makes it a realistic reflash target — the one open question
is whether the device bootloader enforces secure boot. Even setting reflashing
aside, it is the richest external-brain target of the Akais: standalone, with MIDI
and CV out.
