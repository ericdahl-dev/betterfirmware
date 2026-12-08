# Ableton Push 3 (2023) - controller and standalone

**Type:** Two configurations of the same surface: 8x8 **MPE** pads (per-pad
pressure plus X/Y), 11 touch encoders, jog wheel, 960x160 display, built-in
audio interface (2 in / 2 balanced out / headphones), 2 pedal jacks usable as
CV/Gate/Clock/Trigger outputs, MIDI in/out, USB-C, and (standalone) a USB-A host
port. The **standalone** adds an Intel x86 compute module, 8 GB RAM, 256 GB SSD,
battery and Wi-Fi, and runs a full copy of Live on Linux. A controller unit can be
upgraded to standalone with Ableton's kit.
**Reflash target:** **No reflash needed - standalone is already an open Linux box.**
SSH (including root) is reachable through Ableton's own `push.local/ssh` page. The
XMOS I/O co-processor firmware is not a sensible target.
**Best path:** **On-device software alongside Live** (Max for Live, Python remote
scripts, VST3, or Push Hack-style daemons over SSH) for standalone; **external
brain over the Push 2 protocol** for the tethered controller.

## Hardware

Official tech specs (ableton.com/push/tech-specs):

- Standalone: "Built-in Intel 11th Gen Core i3-1115G4 processor", 8 GB RAM,
  256 GB SSD, Wi-Fi. Controller: no processor or drive, needs a computer over
  USB 2.0.
- Both: 2 inputs (line/instrument), 2 balanced outputs, headphone; class-compliant
  USB MIDI devices supported; pedal jacks output "CV, Trigger, Clock and Gate";
  ADAT via an extender.

From community SSH exploration (federico-pepe/ableton-push-hack,
`docs/push3-internals.md`, observed on real units 2026; not from Ableton):

- Board: Intel `CM11EBI38W` (**NUC 11 Compute Element**), BIOS `EBTGL357...`.
- OS: **AbletonOS** `abletonos-x86_64-intel-v3.21` (v3.20 / v3.23 seen in other
  reports), a Yocto/OpenEmbedded build, kernel **`5.15.48-intel-pk-preempt-rt`**,
  sysvinit, Xorg for the internal display path.
- Storage: one NVMe SSD, **A/B root slots** (two 10 GB ext4 roots, root mounted
  read-only), 8 GB swap, ~210 GB `/data` for user content.
- **XMOS co-processor**, USB `2982:1969` "Ableton Push 3", on an internal hub:
  handles all physical I/O (display over a vendor bulk interface, MIDI, audio,
  battery/power). It presents the same 7-interface USB device to the internal
  Intel module (standalone) or to an external computer (controller mode).
  Co-processor firmware bundle `push3_fw_1.5.4` = XMOS 1.0.91, plus `pmc 1.20`,
  `apc 1.9`, `xySensor 0.13`, `imagery 0.7` sub-images.
- Processes: `/opt/push3/Live` (full Live), `/opt/push3/Push3` (the Push UI app,
  Qt5 + bundled libusb), `PushWebServiceCli` (serves `push.local`),
  `SSHKeyDBusService`, `UpdateDBusService`, `swupdate`.

## Control protocol (controller mode, and inside standalone)

Push 3 is a **superset of the Push 2 protocol**: same Ableton VID `0x2982` (PID
`0x1969`), same display endpoint and frame format (960x160 BGR565, `FF CC AA 88`
header, `0xFFE7F3E7` XOR), same `F0 00 21 1D 01 01 <cmd>` SysEx family with
Push 3 additions (audio controls `0x37/0x38`, power state `0x3A`, arbitrary RGB
LED `0x3B`, firmware update results `0x42`, ...). Sources: Push Hack's internals
doc (names read from Live's `Push2/sysex.pyc`), and DrivenByMoss's
`Push3ControllerDefinition.java` (VID/PID `0x2982/0x1969`, port name "Ableton
Push 3 Live Port"). Ableton has **not** published a Push 3 interface manual
(none found); the Push 2 manual is the practical reference.

## Update path

- **Standalone OS:** over-the-air from the device via `UpdateDBusService` and
  **SWUpdate** writing the inactive A/B slot, then flipping the boot pointer
  (community observation). The Push UI app then flashes the XMOS co-processor
  bundle over USB.
- **Recovery:** a **Push Recovery Image** from the Ableton account download
  archive (sign-in required) written to an 8 GB USB-A stick with balenaEtcher,
  booted from Push's boot-selection screen. Filenames like
  `Push3-RecoveryImage-2.1.10.zip` have been reported. **Not downloaded here**
  (account-gated), so encryption/signing of `.swu` images is **not verified**;
  SWUpdate supports signed images, so assume they are signed.
- **Controller firmware:** shipped with Live and flashed by Live when Push 3 is
  connected; release notes track the package (1.4.6 -> 1.4.10 -> 1.5.0 -> 1.5.4 in
  2024-2026) and now require the power supply during updates.
- **GPL sources:** Ableton published a GPL source release for Push 3 software
  2.4.2 (~725 MB Yocto dump: kernel + stock GPL packages, not the proprietary
  apps), per Push Hack's docs. The kernel config shows **module signing on but
  not enforced** (`CONFIG_MODULE_SIG_FORCE` unset), so out-of-tree modules
  (e.g. ALSA loopback) load. Download location not independently verified.

## Openness: SSH, root, and official extension points

- **SSH is a shipped feature.** Ableton's `SSHKeyDBusService` manages
  `/data/settings/ssh/authorized_keys`; users paste a public key at
  **`http://push.local/ssh`** and confirm on the device, then
  `ssh ableton@push.local` (and `root@push.local`, per Push Hack). Push 2.4.15
  release notes (Oct 2026) say SSH login with **default passwords** is no longer
  possible **in recovery mode** - Ableton is aware of and maintaining SSH, not
  removing it. No official statement found that SSH/root use is supported or
  warranty-safe.
- **Official on-device extension points:**
  - **Max for Live runs in standalone** (Push 12 notes: standalone Max updated to
    9.1.4 in Push 2.4, Jitter/OpenGL handling fixed for Push 3).
  - **Control surface scripts:** since Push 2.4 (Live 12.4), scripts uploaded to
    the User Library appear in Push's Control Surfaces list - so custom Python
    MIDI remote scripts are now an official path. Before that, users copied them
    into `/opt/push3/products/live/Live/AppLive/Python/remote-scripts` over root SSH.
  - USB-A host: class-compliant MIDI controllers, audio interfaces (Push 2.3),
    USB Ethernet (Push 2.4), USB keyboards (community: Live shortcuts work).
  - Linux **VST3** plugins load in on-device Live (Push Hack docs, tested with
    Surge XT on AbletonOS v3.23; Push's own browser does not list them).
- There is **no public SDK** for Push 3 itself.

## Existing community work

- **federico-pepe/ableton-push-hack** (56 stars, active 2026-11, MIT,
  unofficial): framework that installs alongside Live over SSH. Go core library;
  **Push Manager** (web UI at `push.local` + on-device "Shadow UI" app switcher
  via Shift+Help), **Push Display** (`LD_PRELOAD` hook into the `Push3` process
  that intercepts `libusb_bulk_transfer` to overlay or take over the display and
  filter ALSA MIDI into Live), **Push Catalog** (on-device installer for community
  modules), a **PushHack remote script** bridge to Live's API, virtual ALSA
  loopback and Link Audio routing, hosted DSP (`push-hack-braids`). Must be
  uninstalled before Ableton OS updates (the display hook freezes the XMOS flash
  step). Inspired by Move Anything / Schwung for Ableton Move.
- **federico-pepe/push-tethered-app**: the same module host for a tethered Push 3
  (or Push 2) on a desktop, no Live.
- **JGuzak/push-dev-tools** (15 stars): AbletonOS notes, cross-compiler dev
  container, `usbmon` kernel module, Max log paths, `Preferences.cfg` reverse
  engineering and sideload script.
- Ableton forum "Unlock Push 3" thread (2023): root SSH used to replace the
  default Live Set, rename collections, mount shares; SSD swap needed a new
  activation from Ableton.
- **DrivenByMoss**: Push 3 (tethered) as a Bitwig controller, including display.
- Elektronauts (Feb 2026): Melbourne Instruments ROTO-Control script installed on
  Push 3 standalone via root SSH.

## Verdict

Push 3 standalone is the opposite of a locked device: an x86 Linux PC with a
documented-by-the-community filesystem, vendor-provided SSH, and A/B updates that
make experimentation recoverable. There is **no reason to reflash** it; the
XMOS co-processor is the only "firmware" in the traditional sense, it is small,
updated by Live/Push, and the one thing community code is careful to avoid
touching. The risk is churn: every OS update can break hooks (Push Hack must be
reinstalled after each update), and Ableton could close SSH at any time.

**Best "improve" paths, in order of robustness:**

1. **Official:** Max for Live devices and User Library remote scripts running in
   standalone Live (e.g. a generative/step sequencer as an M4L MIDI device).
2. **Unofficial but proven:** Push Hack modules - a standalone process that takes
   over the display, pads and LEDs on demand and sends MIDI/CV out, while Live
   stays available. This is the closest thing to "Push 3 as an open groovebox OS".
3. **Tethered controller:** treat it like a Push 2 with MPE and an audio interface
   (push-tethered-app, push2-python with the Push 3 PID, DrivenByMoss).

## Provenance

- Tech specs: `https://www.ableton.com/en/push/tech-specs/`
- Upgrade kit / upgradability: `https://www.ableton.com/en/push/upgrading-push/`,
  `https://help.ableton.com/hc/en-us/articles/9204692908188` (403 to automated
  fetch; summarized via search), `https://www.ifixit.com/News/94064/all-upgrades-should-work-like-abletons-push-3-upgrade-kit`
- Release notes (firmware versions, M4L, SSH in recovery, control surfaces, USB):
  `https://www.ableton.com/en/release-notes/push-12/`
- Recovery: `https://help.ableton.com/hc/en-us/articles/10726712498076-Recovery-methods-for-Push-3-standalone`,
  `https://help.ableton.com/hc/en-us/articles/23120590588956-Updating-Push-3-Software-and-Firmware`
  (both via search summaries; site blocks automated fetches)
- Manual: `https://cdn-resources.ableton.com/resources/pdfs/push-manual/3/2024-11-05/push3-manual-en.pdf`
- Community internals: `https://github.com/federico-pepe/ableton-push-hack`
  (`docs/push3-internals.md`, `docs/vst3-on-push3.md`, `docs/push3-dsp-hosting.md`,
  `hacks/push-display/README.md`, `MANUAL.md`),
  `https://github.com/federico-pepe/push-tethered-app`,
  `https://github.com/JGuzak/push-dev-tools`
- Forums: `https://forum.ableton.com/viewtopic.php?t=248249`,
  `https://www.elektronauts.com/t/roto-control-midi-controller-by-melbourne-instruments/223673?page=55`,
  `https://www.elektronauts.com/t/upgrading-ableton-push-3-to-standalone/194613?page=2`
- DrivenByMoss Push 3 definition:
  `https://github.com/git-moss/DrivenByMoss/blob/master/src/main/java/de/mossgrabers/controller/ableton/push/Push3ControllerDefinition.java`
- No firmware or OS image was downloaded for Push 3 (recovery images need an
  Ableton account; the XMOS bundle lives inside Live's ~4 GB installer, whose
  Windows zip wraps opaque installer `.bin`/`.cab` volumes - checked by listing
  the remote zip central directory with HTTP range requests, `remotezip.py` (local analysis script, not committed)).
