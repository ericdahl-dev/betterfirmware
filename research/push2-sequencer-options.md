# Push 2 standalone sequencer - what to build on, and what hardware to host it

Research date: 2026-12-07. Research only: no code was run, nothing was sent to any device.
Builds on `research/devices/ableton-push2.md` in the Better Firmware repo (protocol, display
format, community list). This file goes one level deeper: code review of the candidate projects
and a concrete look at the three host options the owner named (Raspberry Pi, ESP32, Arduino UNO Q).

Claims marked **(unverified)** come from a single secondary source or from reasoning, not from a
primary document or code that was read.

## TL;DR

- **Host: Raspberry Pi 4 or 5 running Linux is the clear first choice**, with a small
  **microcontroller as the MIDI clock and DIN/CV output stage** once timing matters. The Arduino
  UNO Q is the same idea on one board (Linux MPU + STM32 MCU) and is the most interesting second
  choice, but its USB host path is young and fussy. ESP32 is only viable as the **ESP32-P4**
  (the S3 and older parts cannot drive the display at all), and it means writing everything from
  scratch on a stack nobody has used with a Push 2.
- **Software: no existing project is a finished standalone Push 2 sequencer on a Pi today.**
  Build our own engine, borrowing from two places:
  1. **ffont/shepherd** (MIT, active) for the sequencer design and Push 2 UI (session grid, step
     sequencer, piano roll, Push 2 display renderer and MIDI map in C++). Its timing core needs
     fixing before it is a good clock source.
  2. **federico-pepe/push-tethered-app** (Go, active, Pi 5 + Push 2 confirmed at 29.9 fps) for the
     USB/display/MIDI plumbing on Linux. **It has no license file**, so it is read-only reference
     until the author adds one; its shared `core/` (ableton-push-hack) is MIT.
- **Biggest risks:** MIDI clock jitter on Linux (every reviewed project ties timing to the audio
  block or the frame loop), USB power and hub behavior, and the scope of a sequencer UI.

## The display is the deciding constraint

From the official interface manual: each frame is a 16-byte header plus 160 lines of 2048 bytes
(960 px x 2 bytes + 128 filler), sent as 640 bulk packets of 512 bytes. That is **327,696 bytes
per frame**.

| Frame rate | Bytes/s | Fits in |
|---|---|---|
| 60 fps (panel native) | ~19.7 MB/s | USB 2.0 high speed (480 Mbit/s) only |
| 30 fps | ~9.8 MB/s | high speed only |
| 10 fps | ~3.3 MB/s | high speed only |
| ~2-3 fps | ~1 MB/s | the practical ceiling of USB full speed (12 Mbit/s) |

- 512-byte bulk packets are a high-speed packet size; full-speed bulk is limited to 64 bytes.
  Whether Push 2 exposes its display interface at all when enumerated at full speed is
  **unverified** (no report found either way). Even if it does, full speed caps the display at a
  slide show.
- The panel blanks after 2 s without a complete frame, so the host must keep streaming (or resend
  the same frame) even when nothing changes.
- Measured: push-tethered-app holds **29.9 fps on a Pi 5** with a Push 2 (916 frames over 30 s);
  its docs say 30 fps (~9.4 MB/s) runs without errors and 60 fps fits the budget. push2-python
  reports >36 fps with pre-converted BGR565 frames on a desktop.
- **Conclusion: the host needs a high-speed USB host.** That rules out every ESP32 except the P4,
  rules out the UNO R4 / classic Arduinos, and keeps Raspberry Pi, UNO Q (via hub), ESP32-P4 and
  Teensy 4.x (an MCU with a high-speed host port, not on the owner's list).

## Part 1 - existing projects

Stars and last push from the GitHub API on 2026-12-07.

| Project | Lang | License | Stars | Last push | What it is |
|---|---|---|---|---|---|
| ffont/shepherd | C++ (JUCE 9) + Python | MIT (JUCE is AGPLv3/commercial) | 19 | 2026-12-04 | Clip/session sequencer; desktop + iPad app with a Push 2 UI |
| ffont/shepherd `legacy/` | Python | MIT | - | unmaintained | The old Raspberry Pi controller (Push2Controller) for the C++ backend |
| ffont/pysha | Python | MIT | 33 | 2021-06 (archived) | Push 2 as a standalone MIDI controller on a Pi (for Squarp Pyramid) |
| ffont/push2-python | Python | MIT | 99 | 2022-06 | Push 2 library: MIDI (mido) + display (pyusb), simulator |
| federico-pepe/push-tethered-app | Go | **none (no LICENSE)** | 21 | 2026-11-08 | Module host that takes over Push 2/3 without Live; Pi 5 tested |
| federico-pepe/ableton-push-hack | Go | MIT | 56 | 2026-11-25 | Push 3 standalone research; shared `core/` used by the app above |
| jasonbirchler/AhPushIt | Python | MIT | 0 | 2026-09 | Fork-style app on push2-python/pysha; called a sequencer, reads as a controller app |
| samhiatt/node-ableton-push2 | TypeScript | ISC | 52 | 2022-12 | Node MIDI library; display not covered |
| benbenbenbenbenbenbenbenben/push2.js | JS | none | 29 | 2017-04 | WebMIDI library + display mirror in Chrome |
| mbracher/push2_display | Rust | MIT OR Apache-2.0 | 28 | 2025-03 | `embedded-graphics` DrawTarget over rusb; display only |
| dliess/Push2Control | C++/Qt | GPL-3.0 | 31 | 2020-05 | Qt/QML MIDI controller for Linux; 434 MB repo with vendored deps |
| git-moss/DrivenByMoss | Java | LGPL | 820 | active | Push 1/2/3 support for Bitwig (and Reaper port) |
| Ardour (built-in Push 2 surface) | C++ | GPL | - | active | Ardour DAW drives Push 2 natively on Linux, including ARM |

### ffont/shepherd (current app)

- **Architecture:** JUCE app. `Sequencer.cpp` (2283 lines) owns state; `MusicalContext` renders
  MIDI clock; `Source/push/` has `Push2Device` (MIDI map, palette SysEx, only-send-what-changed LED
  updates), `Push2DisplayRenderer` (960x160 frames) and a macOS-only simulator window. A WebSocket
  server lets Python scripts (`pyshepherd`) drive it.
- **Sequencer features:** 8x8 session grid with clip/scene launching, fixed-length recording,
  count-in, metronome, overdub, quantize, undo/redo, piano roll, step sequencer with drum rows,
  per-note chance and micro timing, generators, MPE, automation lanes, external MIDI device
  definitions, plus audio tracks and plugins.
- **Push 2 status:** the README is explicit: the new app's Push 2 mode "works with the Push 2
  simulator (macOS); connecting a real Push 2 is work in progress". `Push2Device.h` says the real
  transport (MIDI ports + USB display) is "later". So today **there is no libusb display path** in
  the C++ app.
- **Timing (code read):** MIDI clock ticks are placed at sample offsets inside each audio block
  (`renderMidiClockInSlice`), but the block is then sent with JUCE's `sendBlockOfMessagesNow`,
  which sends everything immediately and drops the offsets. Clock and notes are therefore
  quantized to the audio block: at 256 samples / 48 kHz that is ~5.3 ms of jitter, at 512 samples
  ~10.7 ms. That is well above what a drum machine slaving to it will tolerate.
- **Sync:** sends clock/start/stop out (also to Push for LED animation sync). **No external clock
  input** found; it is always master.
- **Quality:** clean, well-commented code, an `AGENTS.md` with threading rules (state changes only
  on the message thread, engine lock shared with the audio thread, a ThreadSanitizer build). Tests
  exist only for `pyshepherd` (pytest, 4 files); no C++ unit tests found.
- **Pi:** the legacy JUCE backend ran headless on a Pi under `xvfb`; the current app ships Linux
  arm64 builds (Ubuntu 22.04, glibc 2.35+). A headless Pi build driving a real Push 2 is suggested
  in the README but not done.
- **Extending it:** medium-hard. It is a large app with audio, plugins, Freesound and an iPad UI;
  a Pi sequencer would want a headless, MIDI-only build, a real Push 2 transport, and a rewritten
  MIDI output scheduler. JUCE's AGPLv3 matters only if we ever distribute closed binaries.
- **Verdict: borrow heavily** (data model, Push 2 modes and layouts, display renderer, MIDI map).
  Possibly build on it if the owner is happy with C++/JUCE and the timing fix is accepted upstream.

### shepherd `legacy/Push2Controller` and ffont/pysha

- Python apps on push2-python: pycairo draws into an RGB16_565 surface, numpy converts to BGR565
  and XORs, pyusb writes the frame; mido/python-rtmidi for MIDI. Target 60 fps with a sleep loop
  and a measured fps counter.
- pysha's own notes: on a **Pi 2 "it works a bit slow"**, on a **Pi 4 "much faster and reliable"**;
  it has a setting to **disable screen rendering for slow Pis**, and code comments describe
  reconnect problems on the Pi (it restarts the app instead).
- Timing lives in the C++ backend (Shepherd) or in external gear (Pyramid), not in Python.
- **Verdict: ignore as a base, borrow UI ideas.** Python with a GIL and a draw loop is the wrong
  place for the clock.

### ffont/push2-python

- MIT, ~2600 lines, last commit 2022. Clean API for pads, buttons, encoders, touch strip, palette,
  display, plus a browser simulator. Display path is numpy-based; the README says BGR565 input
  gives >36 fps, RGB565 ~14 fps, and to use C/C++ for "hardcore" display use.
- **Verdict: reference** for the MIDI map and palette handling; fine for quick prototyping.

### federico-pepe/push-tethered-app

- **Architecture:** Go, ~22,000 lines, 39 test files. `internal/display` (gousb/libusb, frame
  prep), `internal/midi*` (rtmidi via ALSA on Linux), a module host with Go modules compiled in
  and out-of-process modules (Python, JS, anything) over a JSON stdin/stdout protocol, an optional
  Wails/WebKit UI, browser mirror, multi-unit support. Very thorough protocol docs
  (`docs/protocol/*.md`, including USB safety rules such as "never SetAutoDetach").
- **Pi evidence:** confirmed on a **Pi 5 (Debian 13, arm64)** with **Push 2**: monitor module at
  29.9 fps, correct port roles after an ALSA port-name fix. Pi 4 assumed, not tested.
- **Sequencer:** `modules/seq` is an 8-step, 8-lane gate sequencer written as a proof. It follows
  external MIDI clock when present. But **timing is advanced inside `Draw`**, which the host calls
  from a single goroutine on a frame ticker (30 fps by default), so steps are quantized to ~33 ms.
  Fine for a demo, unusable as a musical clock without a separate timing thread.
- **License:** the GitHub API reports no license and the repo has no LICENSE file, so by default
  all rights are reserved. Ask the author before copying code. The shared `core/` in
  ableton-push-hack is MIT.
- The repo has a `CLAUDE.md` and plans folder; much of it looks AI-assisted. Docs are good; how
  well the code holds up under load is unknown.
- **Verdict: borrow the plumbing** (or depend on it, if licensed) for display + MIDI on Linux. Its
  module host is a nice way to keep the sequencer separate from the Push 2 driver.

### Other libraries

- **node-ableton-push2:** MIDI only (no display), stale. **Ignore.**
- **push2.js:** 2017, browser-only. **Ignore.**
- **mbracher/push2_display (Rust):** tiny, permissive, display only (`rusb` + embedded-graphics).
  **Borrow** if the engine is written in Rust; it is ~200 lines, easy to own.
- **dliess/Push2Control:** GPL, stale since 2020, huge repo. **Ignore.**
- **DrivenByMoss:** the most complete Push 2 UX outside Live (sequencer modes, display layouts),
  but it lives inside Bitwig (x86 Linux, macOS, Windows) or Reaper. **Borrow UX ideas only.**
- **Ardour:** natively supports Push 2 on Linux and runs on a Pi, so "Ardour on a Pi" is a
  no-laptop option today, but it is a DAW, not a pattern sequencer, and heavy for a Pi.
  **Mention, not build on.**
- **ESP32 / microcontroller + Push 2:** nothing found. A lines (llllllll.co) thread reports a
  Teensy 4.1 failing to recognize the Push 2 because of its descriptor layout (thread returned
  403 to fetch; via search summary, **unverified**). Teensy + **Push 1** projects exist
  (zazze/teensy_and_push1, renaudfv/teensy-push-mlr), which have no USB display.

## Part 2 - host hardware

### Requirements recap

1. High-speed USB host with libusb-style bulk access (display) plus USB MIDI class (pads, LEDs).
2. 5 V for the Push 2 only if running without its PSU. Push 2's PSU is **12 V DC, 1.25 A,
   center positive** (retailer spec; no official Ableton page found). On bus power the firmware
   caps LED brightness at 8 and the backlight at ~7 % and designs for the 500 mA USB limit
   (interface manual). **Plan on using the Push 2 PSU** in a standalone rig.
3. A steady clock. Targets used here:
   - DIN MIDI sends one byte every 320 us, so sub-0.3 ms is the floor anyone can hear about.
   - Good hardware clocks: well under 0.5 ms jitter. Aim for **< 0.5 ms peak** on clock out and
     **< 1 ms** on notes.
   - USB MIDI adds frame quantization (1 ms full speed, 125 us high speed per microframe), and
     USB-MIDI 1.0 has no timestamps.
4. Outputs for the owner's gear (see the gear section below): DIN MIDI and ideally clock/CV.

### Option A - Raspberry Pi (recommended)

| | Zero 2 W | Pi 4 | Pi 5 |
|---|---|---|---|
| CPU | 4x A53 1 GHz, 512 MB | 4x A72 1.5-1.8 GHz | 4x A76 2.4 GHz |
| USB host | 1x micro-USB OTG, USB 2.0 HS (dwc2); needs an OTG hub for Push 2 + anything else | 2x USB 2.0 + 2x USB 3.0 (VL805) | 2x USB 2.0 + 2x USB 3.0 (RP1) |
| USB power budget | limited by input supply | 1.2 A shared (commonly cited, **unverified here**) | 600 mA total unless a 5 V 5 A supply is detected, then 1.6 A; `usb_max_current_enable=1` forces it |
| Push 2 display | works in principle; pysha said Pi 2 was slow, so expect to render in C/Go/Rust, not Python | Python apps reported "fast and reliable" | 29.9 fps measured (Go) |
| Fit | smallest, cheapest; one flaky port, little RAM | sweet spot for cost, power and maturity | fastest; picky about power |

- **Software:** standard Debian (Pi OS), libusb, ALSA sequencer/rawmidi, every reviewed project
  runs here. Easiest development by far: SSH in, use any language, debug live.
- **Timing:** Linux can hit sub-millisecond MIDI timing with a dedicated `SCHED_FIFO` thread,
  `clock_nanosleep` on `CLOCK_MONOTONIC`, ALSA rawmidi writes, CPU isolation (`isolcpus`) and
  no GUI. PREEMPT_RT is now in mainline (6.12) but is not a guaranteed win on Pi: reports show
  worse I2C and PPS jitter with RT on Pi 4/5 because interrupt handlers become threads
  (forum/mailing-list data, **unverified for MIDI**). A Zynthian thread reports bad DIN MIDI timing
  on Pi 5 compared to Pi 4 (anecdotal, no measurements). USB-MIDI out from a Pi to a class
  device adds up to ~1 ms of USB frame quantization. **Measure before trusting it**; this is the
  main reason for the hybrid option below.
- **DIN MIDI out:** a USB-MIDI interface (class compliant), or the Pi's own UART at 31250 baud
  through a simple opto/buffer circuit (PL011 UART; needs the Bluetooth overlay moved on Pi 4/Zero).
  HATs exist (Blokas Pisound adds DIN MIDI + audio; several MIDI-only HATs).
- **Boot:** ~15-30 s for stock Pi OS Lite; 5-10 s with a trimmed image (systemd cuts, no
  network wait). Needs a read-only root or overlayfs so a power yank does not corrupt the SD card.
- **Power:** Pi 4 ~3-6 W, Pi 5 ~4-10 W, plus Push 2 on its own 12 V PSU. A single 12 V brick
  with a 12 V-to-5 V buck could feed both in one box.
- **Cost (approx, check current prices; Pi prices rose in late 2025):** Zero 2 W ~$15-20,
  Pi 4 2 GB ~$45-55, Pi 5 2-4 GB ~$50-80, plus PSU, SD card, case.
- **Enclosure:** easy; plenty of cases, or mount it under/behind the Push 2.

### Option B - ESP32

- **ESP32 / S2 / S3:** S2/S3 have USB OTG at **full speed only** (12 Mbit/s, 64-byte bulk, ~0.5 MB/s
  theoretical per Espressif's table). Espressif's FAQ says high speed is only on the P4. The
  original ESP32 and C-series have no USB OTG host at all. **Not viable for the display**; at best
  an S3 could do pads and LEDs with no screen, if Push 2's MIDI works at full speed (**unverified**).
- **ESP32-P4:** has two USB 2.0 OTG controllers, one **high speed (480 Mbit/s)** and one full speed.
  ESP-IDF's host library supports HS devices and all four transfer types (bulk included); newer
  docs say only one controller can be host at a time. Forum measurements of HS bulk reads reach
  **~18-30 MiB/s** (USB mass storage), which covers the ~9.8 MB/s of 30 fps and is close for 60 fps.
  - **Class drivers:** ESP-IDF ships host drivers for CDC, MSC, HID, UVC, not MIDI. The display is
    plain vendor bulk, which the host library handles directly. For MIDI either write a small
    class driver or use **TinyUSB host** (TinyUSB supports P4 HS host on dwc2 and has a MIDI host
    driver; the rppicomidi `usb_midi_host` driver was the basis; **P4 + TinyUSB MIDI host
    unverified in practice**). Espressif staff say HS hubs with FS devices behind them need
    TinyUSB (split transactions), not the ESP-IDF host stack.
  - **Pros:** boots in under a second, deterministic timing (hardware timers, UART at 31250 baud for
    DIN MIDI, DAC/PWM for CV), low power, dual-core 360-400 MHz RISC-V with 768 KB SRAM and PSRAM
    (a 960x160 RGB565 frame is 307 KB, so double-buffering lives in PSRAM), 2D-DMA/PPA and LVGL
    support for drawing.
  - **Cons:** no one has driven a Push 2 from one (nothing found). Everything is greenfield: USB
    enumeration of a composite device with two MIDI interfaces + vendor interface, the sequencer,
    the UI toolkit, storage, preset management. Debugging is slow compared to Linux. No Wi-Fi on
    the P4 itself (boards pair it with an ESP32-C6).
  - **Cost:** P4 dev boards ~$20-60 (Waveshare ESP32-P4 boards, Espressif EV board;
    **approximate**).
- **Verdict:** a P4 build is a legitimate "appliance" endgame (instant boot, rock-solid clock), but
  a poor first platform. Consider it after the sequencer design is proven on Linux.

### Option C - Arduino UNO Q

Verified from the official datasheet (ABX00162/ABX00173, modified 2026-07-12):

- **What it is:** Qualcomm Dragonwing **QRB2210** (4x Cortex-A53 @ 2.0 GHz, Adreno 702, 2 or 4 GB
  LPDDR4, 16/32 GB eMMC, Wi-Fi/BT) running **Debian Linux**, plus an **STM32U585** (Cortex-M33
  @ 160 MHz, 2 MB flash, 786 KB SRAM) running Arduino sketches on **Zephyr**. They talk through
  **Arduino Bridge**, an RPC layer over UART/SPI/USB CDC.
- **USB:** a single USB-C port, "**USB 3.1 with role-switching capabilities**", DisplayPort Alt-Mode
  shared on the SuperSpeed pairs. Peripherals need a **USB-C dongle/hub with PD input**; Arduino
  says without one the board will not boot in SBC mode. USB-C PD asks only for 5 V / 3 A; VIN takes
  7-24 V. A MOSFET sources VBUS when it is host.
- **Known problems:** the QRB2210 controller can start in device mode when nothing is plugged at
  boot (community fix writes `host` to a debugfs file; Arduino calls that case unsupported);
  host mode reported failing when powered from VIN rather than PD; "might not work with every
  random dongle"; Arduino's own hub (ACT AC7022) reported working. **No report found of a USB MIDI
  device or a Push 2 on an UNO Q.**
- **Performance:** A53 at 2 GHz sits between a Pi Zero 2 W and a Pi 4. Enough for a Go/C++/Rust
  sequencer and a 30 fps display; Python rendering would be marginal (**estimate**).
- **The interesting part:** it is a built-in hybrid. Linux handles Push 2 (display, pads, files,
  Wi-Fi), the STM32 handles the clock and outputs: its 3.3 V UART can drive DIN MIDI directly
  (MIDI 1.0 allows 3.3 V signaling), timers give microsecond clock, and its DAC/PWM pins can do
  clock/gate and CV with a level shifter or op-amp.
- **Boot:** 20-30 s per the datasheet.
- **Price:** ~$45-55 (2 GB), ~$65-75 (4 GB), plus a PD hub (~$20-40).
- **Software stack:** Arduino App Lab (Python + sketches) is the official path; plain Debian + SSH
  also works. Bridge latency and jitter are not documented (**unknown**).
- **Verdict:** **strong second choice**, especially for the "one board in a box" hybrid, once
  someone confirms Push 2 enumerates at high speed through a PD hub. Budget a week of USB
  bring-up risk.

### Teensy 4.1 (not on the owner's list, worth knowing)

The only common MCU board with a **high-speed USB host port** and a mature host library
(USBHost_t36, MIDI host built in). ~$32. The one Push 2 report found is a descriptor recognition
problem (**unverified**), which is a software fix, not a hardware wall. Useful as the timing
co-processor in the hybrid, or as an ESP32-P4 alternative with a bigger music-maker community.

## Timing and outputs for the owner's gear

| Gear | Connections (as researched) | What the sequencer needs |
|---|---|---|
| Arturia BeatStep Pro | USB MIDI (class compliant), DIN MIDI in/out, clock in/out (3.5 mm), 2x CV/gate/velocity out + 8 drum gates; sync from internal, USB, MIDI or analog clock | DIN or USB MIDI notes + clock. Either the BSP is the master (sequencer follows its clock) or a slave. Using the BSP as a MIDI-to-CV bridge from external MIDI is reported by a community wiki (**unverified**) |
| Denon LC6000 Prime | USB MIDI controller (Engine DJ / Serato layer controller) | Unclear role: it is a controller, not a clock source. **Ask the owner** whether it should control the sequencer or whether DJ tempo sync matters |
| M-VAVE FM-1 | USB-C class-compliant MIDI, BLE MIDI, 3.5 mm TRS MIDI in (needs DIN-to-TRS adapter); 6-op FM, multitimbral on recent firmware | USB MIDI host port or DIN via TRS adapter. Users report noticeable latency on all its inputs |
| Korg SQ-1 | Step sequencer with CV/gate out, sync in/out, DIN MIDI out, USB-MIDI (per owner; not researched here) | Possible CV/gate/sync interface for the Push 2 rig. **Dependency:** whether it accepts external MIDI notes/clock and can act as a MIDI-to-CV converter is being researched separately. If it can, it covers CV/gate and analog sync and the box needs no CV hardware of its own; if it only follows clock, it is a sync slave, not a converter |

- **Clock master or slave:** the sequencer should do both. Clock in is harder (it must lock and
  smooth an external tempo). Shepherd has no clock in; push-tethered-app's seq module does.
- **USB host for the synths:** with a Linux host, the FM-1 and BeatStep Pro can plug into the
  same USB host (class compliant), which also gives them power. With an MCU host, each extra USB
  device needs hub support (TinyUSB) and multiple MIDI class instances.
- **CV:** none of the owner's listed gear needs CV from the sequencer, since the BeatStep Pro
  already has CV out and the Korg SQ-1 may serve as the CV/gate/sync bridge (pending the separate
  SQ-1 research). Skip CV hardware on the box in v1; revisit only if neither the BSP nor the SQ-1
  can convert external MIDI to CV, or if Eurorack is in the picture.

## Ranked recommendation

1. **Raspberry Pi 4 (or 5) + Push 2 on its own PSU, Linux, engine in C++/Go/Rust.** Most mature,
   already proven at 30 fps with a Push 2, easiest to develop and debug, USB host for the synths.
   Start with USB-MIDI and a class-compliant DIN interface, measure jitter, and only then decide
   on the hybrid. Pi 4 is the safer pick (more relaxed USB power rules, better MIDI anecdotes);
   Pi 5 if rendering headroom matters.
2. **Hybrid: Pi (UI, display, storage) + small MCU (clock, DIN MIDI out, optional clock/CV) over
   UART.** The Pi sends timestamped events a few ms ahead; the MCU plays them on its own timer, and
   handles clock in/out. A Raspberry Pi Pico/RP2040 (~$5) or Teensy is enough. This is how to get
   sub-0.1 ms clock without fighting Linux.
3. **Arduino UNO Q.** The same hybrid on one board. Rank it first if a bench test shows Push 2
   works reliably through a PD hub and the owner likes the single-board build.
4. **ESP32-P4.** Best "appliance" (instant boot, deterministic), but greenfield and unproven with
   Push 2. A phase-2 port, not a starting point.
5. **ESP32-S3 / other ESP32s / UNO R4 / classic Arduino.** Not viable: no high-speed USB host, so
   no usable display.

## Projects to build on

1. **Shepherd** for sequencer design and Push 2 UI (MIT). Either contribute a headless Linux build
   with a real Push 2 transport and a sample-accurate MIDI scheduler upstream, or port its model
   and modes into our own engine.
2. **push-tethered-app** for proven Linux USB/display/MIDI plumbing on the Pi. Ask the author to
   add a license (the `core/` in ableton-push-hack is already MIT); until then, reference only.

Either way, the clock must run on its own high-priority thread (or MCU), never in the audio
block loop or the display loop. Both reviewed projects get this wrong today.

## Biggest risks

- **Clock jitter on Linux.** Every existing project ties timing to the audio block (Shepherd,
  ~5-11 ms) or the frame loop (push-tethered-app seq, ~33 ms). Fixable, but must be designed in and
  measured with a scope or MIDI analyzer.
- **USB power and enumeration.** Pi 5's 600 mA default, UNO Q's PD-hub dependency and host-mode
  boot bug, hub quirks with the Push 2's composite device. Using the Push 2 PSU removes most of it.
- **Scope.** A Live-like session sequencer is a large project (Shepherd is years of work). Define
  a small v1 (for example 8 tracks of 16-64 step patterns + clock master/slave) and grow.
- **License of push-tethered-app** (none) and JUCE's AGPLv3 if Shepherd code is shipped in a
  closed binary.
- **SD card corruption** on power loss in a gig box (use a read-only root).

## Open questions for the owner

1. Which way should clock go: is the BeatStep Pro the master, or should the Push 2 rig be master
   for everything? Does DJ tempo (the LC6000 / Engine DJ setup) need to sync too?
2. What does the LC6000 do in this rig: control the sequencer, or is it a separate DJ setup?
3. What sequencer do you want first: a Live-style clip launcher (Shepherd-like), a step sequencer
   per track (Elektron/BSP-like), or both? How many tracks and steps?
4. Language preference for the engine (C++, Go, Rust, Python for UI only)? This decides whether to
   build on Shepherd or on push-tethered-app's plumbing.
5. Do you want DIN MIDI and analog clock/CV jacks on the box, or is USB to the BSP, SQ-1 and FM-1
   enough for v1 (with the BSP or SQ-1 handling CV/gate)? And is boot time (~10-30 s Linux vs ~1 s MCU) a real concern for how you play live?

## Sources

- Ableton Push 2 MIDI and Display Interface Manual: https://github.com/Ableton/push-interface/blob/master/doc/AbletonPush2MIDIDisplayInterface.asc
- Better Firmware Push 2 notes: `research/devices/ableton-push2.md` (local repo)
- Shepherd: https://github.com/ffont/shepherd (code read: `Shepherd/Source/Sequencer.cpp`,
  `MusicalContext.cpp`, `Source/push/Push2Device.h`, `AGENTS.md`, `legacy/README.md`)
- pysha: https://github.com/ffont/pysha
- push2-python: https://github.com/ffont/push2-python
- push-tethered-app: https://github.com/federico-pepe/push-tethered-app (code read:
  `docs/platform/linux.md`, `docs/archive/open-questions.md`, `docs/protocol/display.md`,
  `modules/seq/seq.go`, `internal/host/host.go`)
- ableton-push-hack: https://github.com/federico-pepe/ableton-push-hack
- AhPushIt: https://github.com/jasonbirchler/AhPushIt
- node-ableton-push2: https://github.com/samhiatt/node-ableton-push2
- push2.js: https://github.com/benbenbenbenbenbenbenbenben/push2.js
- push2_display (Rust): https://github.com/mbracher/push2_display
- Push2Control: https://github.com/dliess/Push2Control
- DrivenByMoss: https://github.com/git-moss/DrivenByMoss
- Ardour Push 2 support: https://manual.ardour.org/using-control-surfaces/Ableton_Push2/
- Octopush: https://github.com/ffont/octopush
- Teensy + Push 2 thread (403 to fetch, via search summary): https://llllllll.co/t/push-2-usb-midi-and-teensy-4-1/33834
- Teensy + Push 1: https://github.com/zazze/teensy_and_push1
- Zynthian Push 1 driver thread: https://discourse.zynthian.org/t/driver-for-ableton-push-1-first-steps/12166
- Arduino UNO Q datasheet: https://docs.arduino.cc/resources/datasheets/ABX00162-ABX00173-datasheet.pdf
- Arduino UNO Q docs: https://docs.arduino.cc/hardware/uno-q/
- UNO Q product page: https://www.arduino.cc/product-uno-q
- UNO Q host-mode fix: https://github.com/Psalmustrack/arduino-uno-q-usb-fix
- UNO Q USB/VIN forum thread: https://forum.arduino.cc/t/uno-q-usb-port-not-working-if-board-powered-from-5v/1442207
- UNO Q dongle thread: https://forum.arduino.cc/t/uno-q-usbc-dongle-issue/1410296
- UNO Q review (price): https://www.tomshardware.com/raspberry-pi/arduino-uno-q-review
- ESP32-P4 USB host (ESP-IDF): https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32p4/api-reference/peripherals/usb_host.html
- ESP32 USB-OTG overview (speeds, throughput table): https://docs.espressif.com/projects/esp-iot-solution/en/latest/usb/usb_overview/usb_otg.html
- ESP USB FAQ (HS only on P4): https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/usb.html
- ESP32-P4 host mode / hubs thread: https://esp32.com/viewtopic.php?p=147391
- ESP32-P4 throughput thread: https://esp32.com/viewtopic.php?p=154896
- Full-speed host vs 512-byte endpoints (anecdotal): https://hackaday.io/project/204697/logs
- TinyUSB MIDI host (origin): https://github.com/rppicomidi/usb_midi_host
- Raspberry Pi 5 USB power white paper: https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009856-WP-1-USB%20Power%20delivery%20on%20Raspberry%20Pi%205.pdf
- PREEMPT_RT jitter on Pi (I2C): https://spinics.net/lists/linux-rt-users/msg27339.html
- Pi 4 PREEMPT_RT notes: https://behai-nguyen.github.io/2025/02/18/linuxcnc-05-pi-4b-preempt-rt-revisited.html
- Zynthian Pi 5 MIDI timing report: https://discourse.zynthian.org/t/stuck-hanging-notes/11145
- MIDI clock jitter discussion: https://in-thread.sonic-pi.net/t/thoughts-on-jitter-and-midi-clocks/4529
- Push 2 PSU spec (retailer): https://www.bhphotovideo.com/c/product/1193411-REG/ableton_87565_push_usb_software.html
- Push 2 PSU polarity thread: https://forum.ableton.com/viewtopic.php?p=1788189
- BeatStep Pro: https://www.arturia.com/products/hybrid-synths/beatstep-pro/details ,
  https://www.soundonsound.com/reviews/arturia-beatstep-pro ,
  https://helpwiki.evergreen.edu/wiki/index.php/BeatStepPro_MIDI_to_CV
- M-VAVE FM-1: https://synthanatomy.com/2026/07/m-vave-fm-1-review-low-budget-pocket-fm-ynthesizer-with-iconic-sounds.html ,
  https://www.synthtopia.com/content/2026/07/13/m-vave-introduces-fm-1-fm-pocket-synthesizer/ ,
  https://www.matrixsynth.com/2026/10/how-to-hook-up-your-m-vave-fm-1-to.html
