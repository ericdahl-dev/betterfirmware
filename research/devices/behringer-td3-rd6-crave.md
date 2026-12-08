# Behringer TD-3, RD-6 and Crave (SynthTribe-updated synths)

**Type:** Low-cost analog clones with a digital sequencer/controller MCU: TD-3
(TB-303 bassline), RD-6 (TR-606 drum machine), Crave (semi-modular mono synth
with sequencer). All are USB-MIDI class compliant and updated with the
SynthTribe app.
**Reflash target:** **Unknown - firmware not obtained.** Behringer does not
publish these files; SynthTribe pulls them from an **authenticated cloud API**.
No file means no entropy, container or integrity analysis yet.
**Best path today:** The SysEx protocol (pattern and settings editing) is
reverse-engineered and has open-source tools; build on that. For firmware,
the realistic route is the `.syx` that SynthTribe caches locally after an
update on a machine that owns the device.

## What was tried

- **Product pages** (`https://www.behringer.com/en/products/0718-AAR`,
  `0718-AAQ`, TD-3 variants) say "Manuals, firmware and support stay
  available", but the only software links in the page data are the SynthTribe
  installers (`Synthtribe-Setup-3.3.4.zip`, `Synthtribe-3.3.4.dmg` on
  `cdn-media.empowertribe.com`). No firmware file is linked. Release notes
  (PDF) are on `cdn.mediavalet.com` (e.g. RD-6 v1.0.5, Crave v1.1.3).
- **SynthTribe 3.3.4 for Windows** (Inno Setup 6.7.0, 111 MB) was unpacked
  without running it (the single LZMA2 data block decompressed with Python's
  `lzma`; script kept in a local scratch folder (not committed)). Findings:
  - Firmware endpoint: `https://cloud.midasconsoles.com/api/v2/firmware/`,
    with `.../api/v2/auth/tokens` (plus a staging host). The app embeds client
    credentials to get a token. **Not used here:** querying a private API with
    credentials lifted from the app is outside this project's "publicly
    downloadable" rule.
  - Per-device JSON configs embedded in the app:

    | Device | USB PIDs (VID `0x1397`) | protocol | SysEx model id | cloud family |
    |---|---|---|---|---|
    | TD-3 | `0x1226`, `0x1227` | 1 | `00 01 0A` | `td-3` |
    | TD-3-MO | `0x1265`, `0x1266`, `0x1227` | 1 | `00 01 0A` | `td-3-mo` |
    | RD-6 | `0x122C`, `0x122D` | 3 | `00 01 0D` | `rd6` |
    | Crave | `0x121E`, `0x121F` | 1 | `00 01 05` | `crave` |

    The second PID in each pair is very likely the update/bootloader mode
    (TD-3 and TD-3-MO share `0x1227`); inferred, not verified.
  - Newer devices' configs carry explicit DFU parameters (for example GO MIDI
    HOST: `"bootAddress": "0x2403FFFC"`, `"INTAddress": "0x08008000"`,
    `"getVersionOnDFU": true`), i.e. STM32 internal-flash DFU at 0x08008000.
    TD-3, RD-6 and Crave have a bare `"Update"` function with no parameters,
    so their method is set by the protocol number in code (not decoded here).
  - Strings: `is in DFU Mode`, `bootloader rejected`, `INTFLASH`,
    `QSPIAddress`, `vid_1397`.
- A Gearspace user reported (years ago) that SynthTribe stores firmware
  locally as `.syx` after download (example name `behringer_td-3_td-3_1.2.4.syx`,
  under a `FWData` folder) and that TD-3 owners have re-flashed older `.syx`
  firmware with MIDI-OX/SendSX. Unverified here.

## What is known without the file

- **TD-3:** Sector101's teardown says only "a modern ARM processor ... can accept
  firmware updates using the USB connection" (no part marking in the text). The
  TD-3 SysEx: `F0 00 20 32 00 01 0A <cmd> ... F7`, nibble-split values, no
  checksums; command `03 30` is the mode command that **enters DFU** (per
  TD-3-Commander's design notes, which deliberately never send it, and note
  that "the payload framing inside the firmware stream is undocumented").
  Latest version reported by users: 1.3.7 (TD-3), 2.0.1 (TD-3-MO).
- **RD-6:** release notes up to v1.0.5 (2021) on Behringer's CDN; FW Radar
  lists 1.0.6 (2022). No teardown naming the MCU found.
- **Crave:** release notes v1.1.3 (2021-10-14). No teardown naming the MCU
  found.
- **Related evidence on Behringer practice:** the RD-8's updater needs an
  "STM32 bootloader driver" on Windows (Sweetwater), the Neutron updates by
  DFU in "Boot mode", and Behringer now publishes some firmware tooling
  (MusicTribeOpenSource: `PRO800-Firmware-Packer`, BCR32 and a GD32F350 grid
  controller kit). This suggests STM32/GD32-class MCUs and unsigned DFU are
  common in this line, but **nothing confirms it for these three models**.

## Community work

- TD-3 pattern/settings editors: mattWoolly/TD-3-Commander (protocol design doc,
  credits 303patterns.com notes), rOOmUSh/td3-control (tested with FW 1.3.7),
  beholder-d/td3-pattern, subatomicglue/behringer-td3-editor.
- No custom or alternative firmware found for TD-3, RD-6 or Crave (searches,
  December 2026). The TD-3 mod scene is hardware (Gearspace "TD3 DIY mods").

## Verdict

Not assessable yet: no firmware file. The update path (Behringer VID, a
separate update PID, "DFU" in the app and in the TD-3's own mode command)
looks like STM32-style USB DFU, which would be a good sign, but that is
inference. Next step if an owner turns up: run a normal SynthTribe update and
copy the cached `.syx` from the local cache, then analyze it like the
Arturia files. Meanwhile the SysEx editors are the practical "make it better"
route (better pattern editing is what TD-3 owners actually ask for).

## Provenance

- TD-3 product pages: https://www.behringer.com/en/products/0718-AAR, https://www.behringer.com/en/products/0718-AAQ
- SynthTribe 3.3.4 (Windows): https://cdn-media.empowertribe.com/a0d978d153f109afaf8a7907fffb1a34/Synthtribe-Setup-3.3.4.zip (unpacked, not run; deleted after analysis)
- Crave release notes v1.1.3: https://cdn.mediavalet.com/aunsw/musictribe/GzH-LPbT2kKFDAIeA9UyCA/BfbCRAtf_0Gn1dxwtZGaBA/Original/Release-Notes_BE_P0DPX_CRAVE_v.1.1.3.pdf
- RD-6 release notes v1.0.5: https://cdn.mediavalet.com/aunsw/musictribe/eyIfku5x1kSDDVi8_BvYSg/RZTBOHBn2UOzDmMNnFLwdQ/Original/BE_P0E4G_RD-6_Firmware-Release-Notes_v1.0.5.pdf
- FW Radar Behringer list: https://fwradar.com/brand/behringer
- Sector101 TD-3 teardown: https://blog.sector101.co.uk/2020/03/28/behringer-td-3-teardown/
- TD-3-Commander: https://github.com/mattWoolly/TD-3-Commander (design doc: docs/DESIGN.md)
- td3-control: https://github.com/rOOmUSh/td3-control
- Gearspace "Behringer Synth Tool / firmware access" (cache paths, `.syx` reflash anecdote; quoted via search results, page blocks automated fetches): https://gearspace.com/board/electronic-music-instruments-and-electronic-music-production/1297888-behringer-synth-tool-firmware-access.html
- Gearspace Pro-1 thread (".syx loaded from a Behringer server"): https://gearspace.com/board/electronic-music-instruments-and-electronic-music-production/1205263-behringer-pro-1-a-159.html
- Sweetwater RD-8 firmware update: https://www.sweetwater.com/sweetcare/articles/behringer-rd-8-firmware-update/
- MusicTribeOpenSource: https://github.com/MusicTribeOpenSource
