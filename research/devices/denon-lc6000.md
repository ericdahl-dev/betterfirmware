# Denon DJ LC6000 PRIME

**Type:** DJ layer controller: a jog wheel with a 198x198 color display in its
center, a pitch fader, pads, and transport. It works over USB-MIDI with a host DJ
app (Engine DJ, Serato, djay) or alongside Denon's SC-series players.
**Reflash target:** **Yes - proven on hardware.** Custom firmware has been
flashed to the owner's unit and runs. Neither chip encrypts or signs its
firmware, and both have ST's ROM bootloader as a way back.
**Best path:** both paths at once. An external brain over MIDI (DeckBridge), plus
small firmware patches and new code on the display chip where MIDI alone can't
do the job.

> This is the project's most advanced device so far, and the first to run our
> own code. The work lives in **[DeckBridge](https://github.com/ericdahl-dev/deckbridge)**
> (public), Eric's app that connects the LC6000 to Untitled Audio Syndicate.
> This page summarizes it and links there. DeckBridge's issues and tool READMEs
> are the source of truth.

## Hardware

Two STM32 microcontrollers, each updated separately from DfuSe `.dfu` files
inside Denon's updater app:

| Chip | Role | Firmware studied | Update mode |
|---|---|---|---|
| `tp` (top panel) | Buttons, pads, faders, LEDs, MIDI | 00.31 (`jc20_tp_update_00_31_*.dfu`) | Hold BACK + FWD + VINYL at power-on to enter ST's ROM bootloader |
| `wd` (jog wheel / display) | The jog display. An STM32F429 with 1 MB of single-bank flash and SDRAM | 00.50 (`jc20_wd_update_00_50_3A7CE2CA.dfu`) | Only by an "enter update mode" SysEx to its running firmware. There is no button combination |

## Firmware format and integrity

- **Container:** a standard ST DfuSe file with one target and one element, and a
  suffix CRC. The image starts at `0x08008000`. Sectors 0-1 (bootloader) and the
  option bytes are never written.
- **`wd` trailer:** the last 32 bytes of the image hold a version, `0xDEADBEEF`,
  the length covered, a CRC, and `EndOfFlashToken\0`. The CRC is the STM32
  hardware CRC unit's algorithm (CRC-32, polynomial `0x04C11DB7`, init
  `0xFFFFFFFF`, 32-bit words, no reflection, no final XOR). On stock 00.50 it is
  `0x3A7CE2CA`, the hex in the file name. The startup stage boots an image whose
  CRC is correct.
- **`tp`:** no trailer CRC. Only the DfuSe suffix CRC.
- **No encryption and no signature.** Recompute the CRCs and the chip accepts a
  changed image (seen on hardware, 2026-11-19).
- **Read protection is off** (RDP level 0), so flash can be read back over the
  ROM bootloader for backups and verification.

## What has been done

All of these are in DeckBridge, with evidence on its issues:

- **The jog display protocol, decoded.** Images upload over the `WD` MIDI port as
  SysEx (PNG in a 7-bit bitstream, 16 slots, rotated 180 degrees), and the platter
  marker and play state follow pitch-bend and note messages. Tools:
  `tools/lc6000-display/`.
- **A patch tool:** `tools/lc6000-firmware/dfupatch.py` applies small byte
  patches to the stock `.dfu`, recomputes both CRCs, and refuses any image it
  doesn't recognize. It writes only outside the repo and never talks to the
  hardware.
- **Patches proven on the owner's unit (2026-11-19):**
  - `wd` "show slot 16": one byte (`cmp r0, #0xf` to `#0x10`) fixes an
    off-by-one that left the 16th image slot unusable.
  - `tp` "no deck select on hello": one byte of startup data, so the unit starts
    on deck 1 instead of blinking and muting until a pad is pressed.
- **Our own code on the display chip (proven on the owner's unit):** two
  instructions in the stock `wd` image become calls into our code. Block A sits
  in the image's own 9 KB of padding. Block B holds the drawing and fonts, up to
  512 KB, in erased flash above the image, behind a checked header. The display
  now draws the deck, beat ring, needle marker, level meter and time remaining
  itself from small messages, instead of showing uploaded images. The C is
  tested natively (sanitizers, freestanding build) and in an emulator.
  Source: `tools/lc6000-display-fw/`.
- **Tooling for the owner:** a flash wizard (`flash-day.sh`) that backs up,
  writes only the sectors that change, and reads everything back. Also a Mac
  firmware updater app and a recovery guide (`docs/LC6000-RECOVERY.md`).
- **Not yet on hardware:** a core-voltage fix (`wd` regulator at Scale 1 for its
  180 MHz clock, a suspect for display drop-outs) is written but unflashed.

## Risk and recovery

- **`tp`:** low risk. The ROM bootloader can't be overwritten, the button
  combination always reaches it, and Denon's updater restores stock from there
  (seen on hardware).
- **`wd`:** higher risk. Update mode needs the chip's own firmware running, so
  an image that fails before it can handle the update-mode SysEx can only be
  recovered with an SWD probe on the opened unit. The hook design limits this:
  our code runs only after the host's own message, and a power cycle clears a
  crash. Restoring Denon's stock `wd` image with Denon's updater is **not yet
  proven** (DeckBridge #469).

## Verdict

The LC6000 is the model for what Better Firmware means by "both paths". The
external brain (DeckBridge over MIDI and OSC) does most of the work. Firmware
changes are used only where the protocol can't reach: fixing a vendor bug and
drawing a live display on the chip itself. Open items: prove the stock `wd`
restore, try the voltage fix, and have an SWD probe ready before riskier `wd`
work.

## Provenance

- DeckBridge repo: `https://github.com/ericdahl-dev/deckbridge`, especially
  `tools/lc6000-firmware/README.md`, `tools/lc6000-display-fw/`,
  `tools/lc6000-display/README.md` and `docs/LC6000-RECOVERY.md`.
- Hardware evidence: DeckBridge issues #425, #432, #435, #439 and #468 (flashes
  and read-backs on the owner's unit, 2026-11-19). Open: #469 (stock `wd`
  restore), #438 (voltage fix), #433 (SWD).
- Denon's firmware and updater are inMusic copyright and are not redistributed.
  The tools take the user's own copy.
