# Ableton Push 2 (2015)

**Type:** Live controller designed in-house by Ableton: 8x8 RGB velocity pads
with poly/channel pressure, 11 touch-sensitive encoders, touch strip, RGB
buttons, **960x160 color display**, 2 pedal jacks, USB 2.0 high speed, no audio.
**Reflash target:** **No (not worth it).** Firmware is obtainable (ships with Live)
and does not look encrypted, but the ISA is unidentified, the flashing channel is
deliberately undocumented, and everything a user needs is already public.
**Best path:** External brain over the **officially documented MIDI + USB
display protocol**. This is the best-documented controller in the whole survey.

## Official documentation

Ableton publishes the **"Ableton Push 2 MIDI and Display Interface Manual"** at
`github.com/Ableton/push-interface` (verified: repo exists, last push 2026-01-22;
`doc/AbletonPush2MIDIDisplayInterface.asc`, rev 1.1 for firmware 1.0.60, plus
`Push2-map.json` with the full control map). It covers:

- **USB layout:** USB 2.0, two MIDI interfaces (**Live port** and **User port**,
  each in/out) plus a vendor-specific **display interface** (bulk endpoint).
  VID `0x2982` (Ableton), PID `0x1967`.
- **MIDI map:** every pad, button, encoder (relative CC), touch event, touch strip
  and pedal; LED colors by palette index with animation (blink/pulse via MIDI
  channel), and SysEx to rewrite the palette.
- **SysEx** (`F0 00 21 1D 01 01 <cmd> ... F7`): MIDI mode (Live/User/Dual), color
  palette entries, white balance, LED/display brightness, LED PWM frequency, pad
  velocity curve, per-pad sensitivity and calibration-adjacent values, aftertouch
  mode (channel vs poly), touch strip configuration and LED control, pedal
  configuration, device inquiry (firmware version, build, serial, board revision),
  statistics (power source, uptime).
- **Display protocol:** a fixed 16-byte frame header `FF CC AA 88 00 ...`, then
  160 lines x (960 px x 16-bit **BGR565** + 128 filler bytes) = 2048 bytes/line,
  sent in 512-byte USB packets, each line XORed with the pattern `0xFFE7F3E7`.
  60 fps double-buffered; the panel goes black after 2 s without a frame. libusb
  sample code included.
- **What is deliberately not documented:** "hacked firmware updates" and
  factory calibration. The manual says reserved display-interface messages are
  used for **firmware flashing** and diagnostics and can brick the unit ("requiring
  to open the case and reflash the firmware").

Ableton also published (now archived) `Ableton/push2-display-with-juce`, a C++
JUCE demo that renders to the display.

## Firmware: obtained and analyzed

Push 2 firmware ships inside Live's `MIDI Remote Scripts/Push2/firmware/` as
`app_push2_stable_<version>.upgrade`. Mirrored copies of the decompiled scripts
on GitHub include it: **1.0.71** (Live 12, 62,720 bytes), **1.0.69** and
**1.0.63** (Live 10.1, plus a `app_push2_dev_1.0.64.upgrade`).

Live's `Push2/firmware.py` picks the newest `app_push2_stable_*` file, and a hidden
`Options.txt` flag `_Push2DevFirmware` lets Live switch between stable and dev
images. A separate `FlashData.bin` is referenced as the update's data file. The
actual transfer is done by Live's native code (not in the Python scripts).

### Findings (1.0.71 and 1.0.63 compared)

- **Header:** constant magic `7B 8A FF 00`, then **8 bytes that differ per
  version** (a checksum/hash of some kind - too short to be an RSA/ECDSA
  signature), then a table of little-endian 32-bit fields (lengths/offsets;
  one value repeats twice). Code-like data starts around offset `0x56`.
- **Not encrypted (high confidence).** Whole-file entropy **6.89** (1.0.71) and
  **6.99** (1.0.63); 4 KB windows range 3.3-6.98, none near 8.0. **26.7% of bytes are
  identical at the same offset between the two versions**, and the first ~0x60
  bytes of code match exactly - impossible for chained/randomized encryption.
- **Very few strings** (29 strings of 6+ chars, all noise), so no symbol or
  source-path leaks like the APC64.
- **ISA unidentified.** Not ARM Thumb (zero `bx lr`, zero `pop {pc}`), and a
  strongly repeated 16-bit pattern `00 0F` (655 times on even offsets) suggests a
  16-bit-instruction machine. Push 3's I/O co-processor is an **XMOS** chip (see
  the Push 3 doc), so XMOS xCORE is a reasonable guess for Push 2 too -
  **unverified**; no Push 2 teardown found that names the chips.
- Firmware is small (~62 KB) for a device that streams 18 MB/s of display data,
  so the display path is probably handled in hardware/peripheral logic.

### Update path

Live installs new Push 2 firmware automatically when Push 2 is connected and
configured as a control surface; the display then asks you to restart. Ableton
now requires the power supply to be connected during firmware updates (Push
12 release notes). Push 2 firmware updates were broken and then restored in Push
2.1 (Oct 2024) and again in 2.4.15 (Oct 2026), so Live is still shipping Push 2
firmware in 2026.

### Reflash verdict: no

Unencrypted is not enough here. The ISA is unknown, there are no symbols, the
flashing commands are intentionally undocumented, and Ableton warns of hard bricks.
More importantly, **there is nothing to gain**: Push 2 is a USB peripheral with
no CPU to spare, and the full control surface is already open. Every
"make it better" idea lives on the host side.

## Existing community work (driving Push 2 without Live)

Verified on GitHub (stars as of 2026-12-07):

- **ffont/push2-python** (99, MIT): Python library for MIDI + display
  (pyusb/libusb), with a simulator. Basis for:
  - **ffont/pysha** (33, archived): Push 2 as a **standalone MIDI controller on a
    Raspberry Pi** (originally for Squarp Pyramid).
  - **ffont/shepherd** (19, active 2026-12): open source **Live-style clip/session
    sequencer** (8x8 session grid, step sequencer, piano roll, MIDI to hardware
    synths). Started as a **Raspberry Pi backend + Python Push 2 controller**
    (`legacy/`), now a native desktop/iPad app that still drives Push 2 directly.
- **federico-pepe/push-tethered-app** (21, active 2026-11): cross-platform desktop
  "module host" that takes over a **Push 2 or tethered Push 3** (display, pads,
  encoders, LEDs) without Live; modules in Go/Python/JS over a JSON stdin/stdout
  protocol. Sibling of Push Hack for Push 3 standalone.
- **dliess/Push2Control** (31): Qt/QML MIDI controller app for Linux (ALSA + libusb).
- **net147/Push2Qml** (22): run QML on the display; can emulate a Push 1.
- **mbracher/push2_display** (28, Rust crate): `embedded-graphics` `DrawTarget`
  for the display.
- **samhiatt/node-ableton-push2** (52, npm `ableton-push2`) and
  **benbenbenbenbenbenbenbenben/push2.js** (29, WebMIDI + Chrome display mirror).
- **greyivy/learn-push2-with-svelte** (54): music-theory trainer in the browser.
- **nkhlmn/push2-midi-controller** (21): Max patch turning Push 2 into a generic
  scale-aware MIDI controller for any DAW or hardware.
- **jzgdev/Push2UserModeScript** (60): Live remote scripts for User mode.
- **DrivenByMoss** (git-moss, 820 stars, LGPL): full Push 1/2/3 support in
  **Bitwig Studio** (Bitwig 5.3+ table lists Push 1/2/3), including the Push 2/3
  USB display (`Push2Display.java`, `PushUsbDisplay.java`). A Reaper port exists
  (`git-moss/DrivenByMoss4Reaper`); whether its Push display support matches
  Bitwig's was **not verified**.

## Verdict

Push 2 is the poster child for "external brain": a high-quality grid, encoders and
a 960x160 color screen, all driven by a published protocol. Firmware is
obtainable and unencrypted, but reflashing it would be hard and pointless.

**Best "improve" path:** a small Linux box (Raspberry Pi 4/5 or similar USB host)
running a sequencer that owns Push 2 over libusb + ALSA MIDI. Shepherd's legacy
Pi backend and push-tethered-app's module host are ready-made starting points;
the main engineering work is UI, timing (MIDI clock out), and DIN/USB MIDI output.
Budget for the external power supply in a standalone rig: on USB power alone the
firmware caps global LED brightness (to 8) and display brightness (to 100, with
reduced backlight) to stay under the USB power limit (interface manual).

## Provenance

- Interface manual: `https://github.com/Ableton/push-interface`
  (`doc/AbletonPush2MIDIDisplayInterface.asc`, `doc/Push2-map.json`)
- JUCE display demo: `https://github.com/Ableton/push2-display-with-juce`
- Firmware files (third-party mirrors of files shipped in Live):
  - `https://github.com/gluon/AbletonLive12_MIDIRemoteScripts` `Push2/firmware/app_push2_stable_1.0.71.upgrade`
    (62,720 bytes, SHA-256 `4f8ad677b58058bd4c31ed7b22a1dcffa73c33a5bd0ad32057869aed3ea051a4`)
  - `https://github.com/gluon/AbletonLive10.1_MIDIRemoteScripts` `Push2/firmware/app_push2_stable_1.0.63.upgrade`
    (60,416 bytes, SHA-256 `aa6d6fa28b222ffc33e7df0a9c37eb48b5b8e4f9c5d1dd0c902478595f9947e6`)
  - Update logic: decompiled `Push2/firmware.py` in the Live 12 mirror.
- Update behavior: `https://help.ableton.com/hc/articles/209776005` (via search
  summary; the help site returns 403 to automated fetches),
  `https://www.ableton.com/en/live-manual/12/using-push-2/`,
  `https://www.ableton.com/en/release-notes/push-12/`
- Community: `https://github.com/ffont/push2-python`, `https://github.com/ffont/pysha`,
  `https://github.com/ffont/shepherd`, `https://github.com/federico-pepe/push-tethered-app`,
  `https://github.com/dliess/Push2Control`, `https://github.com/net147/Push2Qml`,
  `https://github.com/mbracher/push2_display`, `https://github.com/samhiatt/node-ableton-push2`,
  `https://github.com/benbenbenbenbenbenbenbenben/push2.js`,
  `https://github.com/greyivy/learn-push2-with-svelte`,
  `https://github.com/nkhlmn/push2-midi-controller`,
  `https://github.com/jzgdev/Push2UserModeScript`,
  `https://github.com/git-moss/DrivenByMoss`,
  `https://www.mossgrabers.de/Software/Bitwig/Bitwig.html`,
  `https://github.com/git-moss/DrivenByMoss4Reaper`
- Teardown (no chip IDs): `https://www.synthtopia.com/content/2015/11/25/ableton-push-2-teardown/`
- Analysis scripts: `fwinfo.py` (local analysis script, not committed), `isa.py`, `cmp.py`.
