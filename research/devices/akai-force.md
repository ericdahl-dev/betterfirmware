# Akai Force

**Type:** Standalone clip-launching groovebox / sampler-sequencer. Same
embedded-Linux family as the MPC (shared `acvs` application, shared update
format), but a Force-specific 8x8 pad grid and mixer-style workflow. No
keyboard; 16 touch strips / knobs in a row.

**Reflash target:** **No (modern firmware), and unnecessary.** The Force sits on
the same Gen 1 RK3288 32-bit platform as the MPCs and shares the AZ01 signed
container + dm-verity chain documented in `akai-mpc.md`. The classic mod scene
(MockbaMod, KikGen IamForce) targets Force firmware up to 3.3-3.5; it works by
running from an SD card or patched image rather than defeating signing. As of
MPC OS 3.10.1 the Force is explicitly included in inMusic's **official developer
mode + root SSH + MPC Plugin SDK**, which is the clean path.

**Best "improve" path:** On 3.10.1, official developer panel (root SSH) + MPC
Plugin SDK plugins. For the richer standalone add-on ecosystem today, the active
community project is **MockbaMod** (SD-card-loaded mod with an add-on manager);
cite with care -- see below.

---

## Platform

- SoC: **Rockchip RK3288**, quad-core Cortex-A17 (ARMv7-A, 32-bit). Same as Gen1
  MPC; Wikipedia's RK3288 article names "AKAI MPC & Force" among its uses.
- The SDK classifies Force in the **32-bit group** alongside MPC X/Live/One, and
  notes a Force-specific Q-Link layout (`Q-Links - 8by1.json`) because the
  Force's knobs are eight in a row.
- Linux kernel observed by community add-ons on recent firmware: **6.6.95,
  armv7l** (reported by the force-link-audio add-on; treat as that author's
  single-unit observation). Internal USB hub is a Microchip USB5537B; audio
  clock 44.1 kHz; ALSA exposes a 4-channel device with channels 3/4 silent.
- Last widely-cited official firmware before the 3.10 line: **Force 3.5** (free
  public beta, May 2025) -- brought MPC3 features, plugin support, stem
  separation (needs an MPC Stems license). A **"Force G2"** box was leaked (Jan
  2027 rumor) but is **unconfirmed / unverified**.

## Firmware format

The Force uses the same **AZ01** container as the Gen1 MPCs (KikGen's `mpcimg` /
`mpcimg2` handle both; the AZ01 container-suite doc and the MPC Plugin SDK's
build presets both list the Force codename). I did not download a separate Force
image -- it is byte-for-byte the same format as the analyzed
`MPC-3.10.1-Gen1-update.img` (xz rootfs, SHA-1 partition integrity, RSA-2048
signature + dm-verity enforced by the shared `az01-signed-fs` / `az01-image`
binaries). The same signing conclusion therefore applies: modern Force firmware
is signed and verity-protected, so image-patching does not survive to 3.10.

---

## Community work (verify / cite)

- **MockbaMod** (by MockbaTheBorg) -- the most active Force-specific community
  mod. It is **not custom firmware**: it is a modified firmware image plus an SD
  card that the firmware reads at boot; without the card the Force runs stock
  Akai firmware unchanged. Documented features: **SSH access, an Addon Manager,
  VNC server, a Node-based web manager, and a wireless file manager**. A whole
  add-on ecosystem has grown around it (all GitHub, verified to exist):
  - `macdigi/force-link-audio` -- streams Force audio over the network as an
    Ableton Link Audio channel (GPL, LD_PRELOAD hook on ALSA `snd_pcm_writei`;
    install by copying to `<SD>/AddOns/` and running `install.sh` over SSH).
  - `sd88me/force-shadow` -- turns the touchscreen into a control surface for
    background audio/MIDI engines.
  - `sd88me/force-audio-jack` -- injects background-process audio into an
    Audio-In track without a loopback cable.
  - `sd88me/force-jv880` -- a Roland JV-880 emulation port (archived Oct 2026).
  - **Sources:** MockbaMod project page
    (bulgariahome.duckdns.org/MockbaTheBorg/MockbaMod -- was unreachable at
    research time, so the feature list is from the MPC-Forums MockbaMod thread
    and rackears.io, treat the exact feature set as **lightly verified**), plus
    the add-on repos above which are directly verifiable.
  - A forum commenter notes Akai released no Force firmware after 3.3/3.5 for a
    long stretch, which is why the SD-card mod approach stayed popular.
- **TheKikGen IamForce / IamForce2** -- boots the Force application in an
  isolated SD-card environment (on any MPC, or extends the Force); needs an
  SSH-modded base image. Covered in `akai-mpc.md`.
- **Official MPC Plugin SDK** (MIT) -- lists **Force (32-bit)** as a supported
  target; one plugin folder runs on Force and all MPCs. This is the sanctioned
  "custom code on the Force" path from 3.10.1 on.

The MockbaMod `LD_PRELOAD` technique is credited (per the add-on READMEs) to
Amit Talwar's earlier `customBufferSize` hook -- i.e. the scene relies on
`LD_PRELOAD` injection into the stock `acvs` app, not on replacing it.

---

## Risk / brick recovery

- MockbaMod's own framing (runs stock without the card) is the safest community
  model: pull the SD card to revert. SSH on these mods typically uses a weak or
  empty root credential, so do not expose a modded Force on an untrusted network.
- Signed 3.10 firmware refuses tampered images; recovery is via USB update mode
  with a stock signed image, same as the MPC.
- Official developer panel on 3.10.1 is the clean, reversible way to get a shell.

---

## The "improve" path

1. **3.10.1 official developer mode + MPC Plugin SDK.** Root SSH, on-device
   terminal, and VST2 plugin authoring that runs on the Force's 32-bit CPU
   (design to the Cortex-A17 budget). Reversible, un-brickable.
2. **MockbaMod** for the ready-made add-on ecosystem (network audio, control
   surfaces, VNC, web/file managers) if you want those specific features now and
   accept community-mod risk.
3. **No-firmware angle:** the Force is already a strong standalone MIDI/clip
   brain; the SDK turns "modding" into plugin authoring.

---

## Provenance (URLs)

- Force 3.5 release notes: https://cdn.inmusicbrands.com/Software/Force%203.5%20Firmware%20Update%20Release%20Notes.pdf
- Force firmware update walkthrough: https://support.akaipro.com/en/support/solutions/articles/69000828125-akai-pro-force-firmware-update-walkthrough
- MockbaMod (project page, may be intermittently down): https://bulgariahome.duckdns.org/MockbaTheBorg/MockbaMod
- MockbaMod overview (rackears): https://www.rackears.io/patches/mockbamod
- MockbaMod thread (MPC-Forums): https://www.mpc-forums.com/viewtopic.php?p=1876963
- Add-ons: https://github.com/macdigi/force-link-audio , https://github.com/sd88me/force-shadow , https://github.com/sd88me/force-audio-jack , https://github.com/sd88me/force-jv880
- TheKikGen MPC-LiveXplore (IamForce, SSH): https://github.com/TheKikGen/MPC-LiveXplore
- Official MPC Plugin SDK (lists Force): https://github.com/inmusic-software/mpc-plugin-builder-sdk
- RK3288 (SoC family): https://en.wikipedia.org/wiki/Rockchip_RK3288
- Force G2 leak (unverified): https://www.gearnews.com/akai-force-firmware-update/
- Shared AZ01 signing evidence: see akai-mpc.md (analysis of MPC-3.10.1-Gen1-update.img)
