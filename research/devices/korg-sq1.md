# Korg SQ-1

**Type:** Hardware analog-style step sequencer (2015): 2 x 8 steps with a knob
and button per step, 8 sequencer modes, 2x CV/Gate out (CV 1 V, 2 V, 5 V
V/oct or 8 V Hz/V; gate 10 V, + or - polarity), sync in/out, littleBits out,
MIDI out on a 3.5 mm jack (DIN adapter included), USB-MIDI (also bus power),
AA batteries. Discontinued (Korg lists it as "sold out").
**Reflash target:** **No, not with what is public.** Korg has never published
an SQ-1 firmware update in any region checked. The manual says USB is "also
used to update the SQ-1's operating system software", but no file exists to
analyze. The MCU is a Fujitsu/Spansion (now Infineon) **FM3** ARM Cortex-M3
part, read from teardown photos; exact part number unread.
**Best path:** **External brain over USB-MIDI.** The SQ-1 has a documented
two-voice **MIDI-to-CV converter** mode (notes received over USB drive CV/Gate
A and B), so a Push 2-driven sequencer can use it as a cheap 2-voice CV/gate
interface with Hz/V and negative-gate support today. Simple hardware mods
(reset, start/stop, transpose summing) are the second path.

Nothing here was sent to a device. Research only, December 2026.

## Hardware

| Item | Detail | Source |
|---|---|---|
| MCU | Cypress/Spansion **FM3** 32-bit ARM ("much like the Electribe 2"); chip shows `FM3` and `ARM` logos in the photo, part number not legible | Auxren teardown (text + photo) |
| Boards | Main board **KLM-3441**, panel board **KLM-3442A** (silkscreen in photo) | Auxren photo |
| Debug/programming | Unpopulated **6-pad header** next to the crystal beside the MCU; purpose **unverified** (likely programming/SWD) | Auxren photo, inference |
| Power | 2x AA or USB bus power; an inductor near the MCU suggests an onboard boost converter for the 10 V gate / 8 V CV rails (**inference**) | Manual specs; photo |
| CV out (A, B) | Range 1 V, 2 V, 5 V (V/oct) or 8 V (Hz/V), set per channel with FUNCTION + step button; "8 V = 3 octaves" because Hz/V doubles per octave | Manual, Korg FAQ |
| CV behavior | LINEAR (continuous knob), MINOR, MAJOR, CHROMA (quantized, root fixed at C) | Manual, CDM |
| Gate out | 10 V, + or - polarity (global, power-on setting) | Manual specs, FAQ |
| Sync | SYNC IN max 20 V, SYNC OUT 5 V pulse, 15 ms at the start of each step; polarity selectable; SYNC IN carries clock only, no start/stop | Manual, FAQ |
| MIDI out | 3.5 mm stereo minijack, "mini-plug to DIN adapter cable" included. TRS wiring type (A/B) **not verified** - use the Korg adapter | Manual specs |
| USB | USB-MIDI (class compliant on Mac; Korg Windows driver offered), bus power, OS update path | Manual, Korg downloads |
| littleBits OUT | Dedicated jack; works regardless of gate polarity | FAQ |
| No MIDI DIN in | Input is USB only | CDM, MIDI implementation |

How the CV is generated (MCU DAC, PWM, or external DAC) is not known; the
photo shows a small IC labeled U1 among the CV/gate parts but its marking is
not readable.

## Firmware

### Is there a public SQ-1 update?

- **No.** The SQ-1 download pages (US, JP and other regions; product id 436)
  list only the owner's manual, MIDI implementation (TXT, rev 1.00,
  2015-02-27), MIDI implementation chart, FAQ, and the Korg USB-MIDI Windows
  driver. No system updater. Checked December 2026.
- The bundle product **"MS-20M Kit + SQ-1"** (product id 437) does list
  **System Updater 1.01 (2016-03-10)**, Windows ZIP and Mac DMG. It is **not
  SQ-1 firmware**: the page says "System updater for MS-20M Kit", "Do not try
  to load this System Updater in instruments other than MS-20M Kit!", the
  update procedure only covers the MS-20M module (TRIG SW at power-on with
  patch cables in), and the image header names `MS-20 kit`. Release note:
  "Fixed a problem receiving MIDI USB when MIDI channel is not set to 1." Some
  search summaries attribute "1.01" to the SQ-1; that is a conflation with
  this bundle file.
- The SQ-1 version can be read without an updater: the SQ-1 answers the
  Universal Identity Request and Korg's "Search Device" SysEx with major/minor
  version bytes (see MIDI implementation). Untested here.

### What a Korg updater for this class of device looks like (from the MS-20M Kit file)

Analyzed because it is the closest public artifact and shows the format an
SQ-1 update would most likely use. Reproduce with
`tools/korg/korg_vsb.py <file.vsb>` (stdlib, read-only).

- ZIP contents: `kmupdate.exe` (PE32, Korg's generic "KORG System Updater",
  dated 2015-04-09), English/Japanese PDFs, and `x14210_0101.vsb` (38,400
  bytes). The vendor binary was not run.
- **Container ("KORG SYSTEM FILE", `.vsb`):** two sections, each a 0x100-byte
  header plus payload. Header: `KORG SYSTEM FILE`, product name `MS-20 kit`,
  type `SYSTEM`, then (inferred) a section index (1, then 0), version bytes
  `01 01` (= 1.01), an id `01 26`, and the payload length as u32 LE, twice
  (0x1400 and 0x8000). Section 0 (5 KB, 0xF8C used) and section 1 (32 KB,
  0x715E used) are padded with 0xFF.
- **Entropy:** 6.04 bits/byte overall, 6.48 / 6.57 on the used parts of the
  two payloads, lots of 0xFF padding and readable fragments (`MS20`, `GLOB`).
  **Not encrypted.**
- **Integrity:** no checksum identified in this pass (a 2-byte value `02 80`
  sits at header offset 0x40 of section 1; meaning unverified). `kmupdate.exe`
  strings show device checks (`Bad Device ID`, `Version Error`,
  `Rx Msg Error(1:Not KORG ID)`), a Korg-driver requirement
  (`requires 1.08 or later`) and packet logging (`Tx Packet:%3d (Address:
  %06X)`), i.e. the host streams addressed packets to a device that is
  already in a key-combo "update mode".
- **CPU:** section 1 begins with big-endian 32-bit words (`0000028C`,
  `000001A8`, then `000001A8`/`FFFFFFFF` repeating), which looks like a vector
  table but **not** a little-endian Cortex-M one. Capstone sweeps were not
  conclusive. The MS-20M Kit's CPU is **not identified**, and nothing here
  says the SQ-1 (FM3, ARM) uses the same CPU. The `01 26` id next to the SQ-1's
  SysEx family id `0x0131` is suggestive of a shared Korg id space (**inferred**).

### Recovery and read-back options (hardware, not tried)

- With no public image, a bad flash has no official recovery. Do not attempt
  any write.
- FM3 parts have an on-chip serial boot ROM selected by the mode pins and a
  flash security feature that blocks read-out when enabled (Infineon
  AN204438). Whether Korg enabled security, and which pins the 6-pad header
  exposes, are **unknown**. Reading the flash over SWD or the boot ROM would
  be the only route to a firmware image; that is a case-open hardware
  project.

## MIDI implementation (Korg rev 1.00, 2015-02-27)

**Transmits:**
- Note On `9n kk 40` (fixed velocity 64), Note Off as `9n kk 00`, notes
  48-108. Channel A on the global channel, channel B on global + 1 (wraps 16
  to 1). **Only when the SQ-1 is clock master** (internal clock; a Cycling '74
  tutorial shows it also sends notes when clocked from SYNC IN, but not when
  slaved to USB MIDI clock).
- Clock F8, Start FA, Stop FC (same condition), Active Sensing FE.
- Identity Reply: `F0 7E 0g 06 02 42 31 01 00 00 <minor LSB MSB> <major LSB MSB> F7`
  (Korg family 0x0131, member 0).
- Korg Search Device Reply: `F0 42 50 01 0g dd 31 01 00 00 <ver x4> F7`.
- No CC, no pitch bend: LINEAR mode and SLIDE are CV-only (Korg rejected
  pitch bend as "too complicated", per CDM).

**Receives (USB only):**
- Note On/Off (velocity ignored for CV, as far as documented) - drives the
  **MIDI-to-CV converter**: "When the SQ-1 receives a note message via USB
  MIDI, it outputs the corresponding CV and GATE ... if the SQ-1 itself is
  outputting a CV, such as while the sequencer is running, that operation
  takes priority."
- CC 120 All Sound Off, CC 123 All Notes Off.
- Clock F8 / Start FA / Stop FC, recognized only when SYNC IN is unplugged.
- Identity Request (`F0 7E gg 06 01 F7`, gg = global channel or 7F) and
  Search Device Request (`F0 42 50 00 dd F7`).
- No SysEx for settings or pattern data. There is no editor and nothing to
  back up: patterns live on the knobs.

## Hidden and power-on settings

- **Global parameter mode:** hold **START/STOP** while powering on. Then:
  - 16 step buttons = MIDI channel for A (1-16); B is always A + 1.
  - **MODE/CLEAR** lit/unlit = GATE OUT polarity + / -.
  - A separate button pair sets SYNC IN/OUT polarity (rise/fall) and the
    auto power-off on/off (button glyphs did not survive PDF text
    extraction; see the manual's "Global parameter settings").
  - **SEQUENCER MODE selector** position = step resolution and sync ratio:
    Alternate = 1/4 + SYNC x2, Order = 1/8 + x2 (factory), Parallel Turn =
    1/16 + x2, Parallel Order = 1/4 + x1, CV Duty = 1/8 + x1, CV Slide =
    1/16 + x1. Put it on CV/DUTY RANDOM or RANDOM to keep the current
    resolution while saving the other settings.
  - Press the **power button** to save and restart.
- **Factory defaults:** CV A/B range 1 V, behavior LINEAR, MIDI ch 1 (B = 2),
  1/8 + SYNC x2, gate +, sync + (rise), auto power-off on.
- **FUNCTION + MODE** resets GATE ON/OFF, ACTIVE STEP and SLIDE for all steps.
- **STEP JUMP while stopped:** holding a step button opens the gate and
  outputs that step's CV, so pitches can be tuned with the sequencer stopped
  (Korg tips). Users also use step jump as a crude external reset (ModWiggler).

Where the global settings are stored (MCU flash vs EEPROM) is unknown.

## Limits users complain about

- **No transpose or root change**; scales are C major/minor only. Korg's
  engineer told CDM he "had only two buttons for selection." Called the
  biggest gap on Gearspace and in MusicRadar's review.
- **No MIDI out while slaved to USB clock**, and it does not pass the clock
  on (CDM; Cycling '74; Gearspace).
- **No MIDI DIN in**, so a standalone DIN rig cannot clock it except via
  SYNC IN (pulse clock, no start/stop).
- **Mode dial retriggers** the sequence instantly; no on-beat mode change
  (CDM, Audiofanzine).
- **Linear pitch and slide do not reach MIDI**; fixed velocity 64; no CCs.
- **No swing, no song mode, no pattern memory**, B channel locked to A + 1,
  ignores swung MIDI clock (Gearspace, Audiofanzine, Sweetwater reviews).
- Flimsy, inconsistent knobs; screwdriver for batteries (user reviews).

## Community work

- **Firmware hacks / alternative firmware:** none found (web, GitHub-style
  searches, December 2026). No SQ-1 firmware has ever been public, so there
  is nothing to patch.
- **Teardowns:** Auxren, "Inside the Korg SQ1" (2015): FM3 MCU, notes that
  sequencing lives in the MCU so sequencing mods are hard; Markus Fuller
  video teardown (via Synthtopia).
- **Hardware mods:**
  - External **start/stop** jack via transistor edge detectors + 555,
    powered from the USB 5 V rail (Audiostry).
  - **Reset input via CV** discussion and step-jump trick (ModWiggler
    t=144700).
  - **Per-step trigger outs** discussion (ModWiggler t=168368; one poster
    claims an "stm uC", contradicted by the FM3 photo).
  - **Banana jacks** for Buchla-style systems (Auxren, via MatrixSynth); gate
    is strong enough to trigger Buchla modules.
  - Monotron CV/gate mod driven by the SQ-1 (Synthtopia, KVR).
- **Software:** Cycling '74 "Soft hacking the Korg SQ-1": Max drives SYNC IN
  with an audio pulse (for swing) and reads the SQ-1's step notes back over
  USB.
- **Editors:** none exist or are needed (no settings SysEx).

## Improvement paths

**1. External brain over USB-MIDI (best, no risk).**
- Use the SQ-1 as a **2-voice MIDI-to-CV/gate interface**: notes on the
  global channel drive CV/Gate A, global + 1 drive CV/Gate B. This is the part
  the owner's Push 2 standalone sequencer needs. Unique outputs compared with
  the BeatStep Pro: **Hz/V (8 V)** for MS-20-family gear, **negative gate**,
  10 V gate, littleBits out.
- Constraints: the SQ-1 is a USB **device**, so the brain (Pi, Linux box,
  or a USB-host microcontroller) must be USB host for both the Push 2 and the
  SQ-1. MIDI-to-CV only works while the SQ-1's own sequencer is stopped. No
  velocity or mod CV (gate and pitch only). Pitch span follows the CV RANGE
  setting; the mapping of MIDI note to volts and out-of-range behavior are
  **undocumented**, so measure before relying on it. Glide must be done
  elsewhere (no slide via MIDI).
- Alternative wiring: clock the SQ-1 from **SYNC IN** (pulse from the brain,
  which also lets the brain apply swing, per Cycling '74) and read its step
  notes over USB; the brain then adds transpose, scales, ratchets, probability
  and song chaining before sending MIDI to other synths (or to the BSP's MIDI
  in). The SQ-1's own CV outs stay untransposed in this mode.

**2. Hardware mods (moderate effort, low risk to firmware).**
- Transpose: an op-amp summing stage on each CV out (external offset CV or a
  pot) fixes the most-requested gap for V/oct gear without firmware.
- Start/stop and reset jacks (Audiostry circuit; step-jump trick).

**3. Reflash (not feasible today).**
- Needs a firmware image that does not exist publicly. Only path: open the
  case, identify the FM3 part, probe the 6-pad header, and try to read flash
  over SWD or the FM3 boot ROM, which fails if Korg set flash security. Even
  with an image, new features mean disassembling a bare-metal ARM binary with
  no symbols. Not worth it for a $99 sequencer when path 1 covers the
  owner's plan.

## Safe first experiments (not done; owner's hardware, read-only first)

1. `lsusb` / `aconnect -l` with the SQ-1 on USB: record VID/PID and port name.
2. Send an Identity Request (`F0 7E 7F 06 01 F7`) and log the reply to learn
   the installed firmware version (a standard query; changes nothing).
3. MIDI-to-CV characterization with the sequencer stopped: send notes on ch 1
   and 2, measure CV with a multimeter at each CV RANGE setting, note the
   lowest/highest accepted note and the gate timing.
4. Only then build the Push 2 brain against those measured numbers.

No firmware experiment is proposed: there is no image to work with.

## Verdict

Not a reflash target. Korg never published SQ-1 firmware, the only nearby
updater belongs to the MS-20M module, and the FM3 MCU would need a hardware
read-out (possibly blocked) to get an image. But the SQ-1 is already a good
**"dumb" CV/gate endpoint**: a documented 2-voice USB MIDI-to-CV mode with
Hz/V and negative gate makes it a natural output stage for the owner's Push 2
sequencer, with hardware mods (transpose summing, reset, start/stop) for the
standalone gaps.

## Provenance

- SQ-1 downloads (manual, MIDI implementation, chart, FAQ; no updater): https://www.korg.com/us/support/download/product/0/436/ and https://www.korg.com/jp/support/download/product/0/436/
- SQ-1 MIDI implementation (TXT): https://cdn.korg.com/us/support/download/files/11a47e772ad32115be65cfc4cd0221dc.txt
- SQ-1 owner's manual (2024 reissue): https://cdn.korg.com/us/support/download/files/bbfeff342894daac1ecf1c3e087b5b67.pdf
- SQ-1 FAQ / tips (PDF): https://cdn.korg.com/us/support/download/files/8b8a7a7cd058590597aa8f8812e28cd3.pdf (also https://www.korg.com/us/products/dj/sq_1/faq_tips.php)
- MS-20M Kit + SQ-1 downloads and System Updater 1.01 page: https://www.korg.com/us/support/download/product/0/437/ , https://www.korg.com/us/support/download/software/0/437/2893/ (Win), https://www.korg.com/us/support/download/software/0/437/2894/ (Mac)
- MS-20M Kit updater ZIP (analyzed; SHA-256 fe6df1c09bd1d1e90eb4c958b568b6579c045d60db16195b0e54efbb96c2ab82): https://cdn.korg.com/us/support/download/files/a3c05002a23110deb3b8fe1d7ffd2598.zip
- Auxren, "Inside the Korg SQ1": http://www.auxren.com/2015/08/inside-korg-sq1.html
- Markus Fuller teardown (Synthtopia): https://synthtopia.com/?p=68773
- CDM in-depth guide: https://cdm.link/2015/02/heres-korgs-99-sq1-sequencer-can-cant/
- Cycling '74, "Soft hacking the Korg SQ-1": https://cycling74.com/tutorials/soft-hacking-the-korg-sq-1-sequencer
- Audiostry start/stop mod: https://www.audiostry.com/post/korg-sq-1-mod-start-stop-control
- ModWiggler reset thread: https://www.modwiggler.com/forum/viewtopic.php?t=144700 ; trigger-outs thread: https://www.modwiggler.com/forum/viewtopic.php?t=168368 ; "Dark Time killer?" thread: https://www.modwiggler.com/forum/viewtopic.php?t=133001 (ModWiggler blocks automated fetches; content via search summaries, unverified in full)
- Gearspace: https://gearspace.com/threads/new-korg-sq-1-sequencer.981493/ and https://gearspace.com/threads/korg-sq-1-step-sequencer-anyone-have-one.985601/ (via search summaries)
- MusicRadar review: https://www.musicradar.com/reviews/tech/korg-sq-1-sequencer-617533
- Audiofanzine: https://en.audiofanzine.com/sequencer/korg/sq-1/
- Banana jacks (MatrixSynth): https://www.matrixsynth.com/2018/03/korg-sq-1-with-banana-jacks.html
- Infineon AN204438, flash security for FM0+/FM3/FM4: https://community.infineon.com/t5/Community-Translations/Community-Translation-AN204438-HOW-TO-SET-UP-FLASH-SECURITY-FOR-FM0-FM3-AND-FM4/td-p/169313
- Analysis here: `tools/korg/korg_vsb.py` (December 2026). Vendor files are never committed.
