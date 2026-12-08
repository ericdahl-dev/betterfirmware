# Denon DJ Prime / Engine OS players (Prime 4, Prime Go, SC6000; one platform)

**Type:** Standalone DJ media players / all-in-one controllers running **Engine
OS**, inMusic's embedded Linux. Touchscreens, jog wheels, on-board music
library, streaming. Same inMusic update-image lineage as the Akai MPC/Force
(shared `AZ01` / `AZ0x` containers, same `rkdeveloptool`/U-Boot recovery).

**Reflash target:** **Yes for 1st-generation decks -- this is the strongest
reflash target in the whole survey.** A full, actively-developed custom OS
(**EngineX-OS**) builds modified `*-Update.img` files and installs them on real
SC6000 / Prime 4 / Prime Go / SC5000 hardware. 2nd-generation decks (Prime 4+,
Prime 4 G2, SC Live, System One) use a newer signed container and need a
one-time fastboot OEM unlock (which wipes internal storage) before they accept a
modified image.

**Best "improve" path:** Install **EngineX-OS** (GPL-3, 16 decks) for native
4-deck, Pro DJ Link, on-board stems, and 7-10 streaming services. For your own
changes, the reverse-engineering toolchain (deathcamel58's notes + `mpcimg` +
binwalk + `rkdeveloptool`/UART) lets you unpack, modify, and repack the 1st-gen
rootfs.

---

## Platform

- SoC (1st gen): **Rockchip RK3288** (ARMv7, 32-bit) -- same chip family as the
  Akai Gen1 units; `rkdeveloptool` maskrom recovery is documented against RK3288.
  2nd-gen "AZ04" platform (System One, per the notes) is **RK3588** (AArch64).
- Hardware/codename map (deathcamel58, confirmed against image headers I pulled):
  - **1st gen:** Prime Go `JP11`/`JP07`, SC5000 `JP07`/`JP08`, **SC6000 `JP13` /
    SC6000M `JP14`**, **Prime 4 `JC11`**, Prime 2 `JC16`, Mixstream Pro `NH08`.
  - **2nd gen:** Prime 4+ / Prime Go+ / SC Live 2 / SC Live 4 = `JC11S` / `JP11S`
    / `JP20` / `JP21`; Prime 4 G2 + Rane System One = `AZ04` (RK3588).
- Engine OS is the same Linux base family as MPC (Buildroot on older, the stack
  shares `az01-*` tooling and the inMusic kernel modules).

## Firmware format (confirmed from downloaded image headers)

I fetched the first 64 KB of the current **Engine OS 5.4.0** images from the
official CDN (`public.inmusiccdn.com/Engine/5.4.0/RELEASE/...`):

- **SC6000** (`SC6000-5.4.0-Update.img`, 156 MB): magic **`AZ01`**, build
  `SNAPSHOT-20261124100759`, devices `inmusic,jp13` + `inmusic,jp14`,
  description `Planck AZ01 Premium upgrade Image`. First partition `PARTP` =
  `splash`, integrity **`sha1`**. Same AZ01 family as the Akai Gen1 image.
- **Prime 4** (`PRIME4-5.4.0-Update.img`): `AZ01`, device `inmusic,jc11`.
- **Prime Go** (`PRIMEGO-5.4.0-Update.img`): `AZ01`, device `inmusic,jp07`.
- **Prime 4+** (`PRIME4PLUS-5.4.0-Update.img`, 472 MB): magic **`AZ0x`** (the
  newer signed container), build `SNAPSHOT-20261124100841`, devices JC11S/JP11S/
  JP20/JP21, partitions `splash`/`updatesplash`/`kernel`/`rootfs`, signing key
  hint **`denon-1`**, `BOOT` FIT images. This matches deathcamel58's "signed
  firmware layout": SHA-256 partition hashes + a variable-length signature block
  (suspected DER ECDSA, unconfirmed) and FIT u-boot images signed RSA-2048 with
  key `denon-1`.

So the generational split is visible in the magic bytes: **1st-gen = AZ01
(SHA-1 partition integrity, repackable with `mpcimg`)**, **2nd-gen = AZ0x
(SHA-256 + signature, needs OEM unlock)**. This is exactly why EngineX-OS
installs directly on 1st-gen but requires an unlock step on 2nd-gen.

## Extraction / repack toolchain (deathcamel58 + KikGen)

- **1st-gen AZ01:** `mpcimg extract <img> <out>` then `binwalk -e <out>.img`
  gives a browsable, modifiable ext4 rootfs; repack with the AZ01 maker. Older
  `AZ01` uses 32-bit sizes + SHA-1 and no hard signature, so repacking works.
- **2nd-gen AZ0x:** `binwalk -eM <img>` extracts, but the extractor **refuses to
  repack** because the vendor signing key is required; the device rejects an
  unsigned result. The OS may still be modifiable if you can get it to boot (the
  author notes this is untested from the file alone).
- **Recovery / low level:** fastboot from the U-Boot console over **UART**
  (`fastboot 0`; writes blocked until a global **OEM unlock**, which is
  irreversible-ish and the other OEM commands can brick). Maskrom recovery via
  `rkdeveloptool` (RK3288). Update mode over SSH with `reboot loader`. Button
  combos per deck (e.g. Prime 4: hold right-deck Shift+Eject + power; SC6000:
  hold Source+Eject+Layer + power).

---

## Community work (verify / cite)

- **EngineX-OS** (github.com/Cd1s/EngineX-OS, **GPL-3.0-or-later**) -- cloned
  metadata and README read directly. A "deeply refactored" custom Engine OS on
  the official 5.4.0 base, covering **all 16 inMusic decks** (SC5000/6000, Prime
  4/4+/G2/2/Go/Go+, SC Live 2/4, Mixstream Pro/+/Go, Rane System One). Features:
  native 4-deck layouts, Pro DJ Link / CDJ sync, **4-part on-deck stems** (with
  LAN/server/on-deck backends), **7-10 streaming services** (TIDAL, Spotify,
  Deezer, NetEase, SoundCloud, Beatport, Apple Music) + WebDAV/NAS, Rekordbox USB
  plug-and-play, a `:8080` web console, and a Mod Hub.
  - **Activity (verified via GitHub API):** ~130 stars, 24 forks, releases
    through **v5.4.0.2 dated 2026-12-07** (same day as this research); very
    active (hundreds of commits; AI agents among contributors). This is a live,
    maintained project, not an abandoned proof of concept.
  - **Install model:** 16 unified `*-Update.img` + 4 `EngineX-Installer`
    binaries per release. 1st-gen installs directly from a FAT32/exFAT USB drive
    (the stock USB update path). 2nd-gen runs the installer once over USB to
    **unlock the `.img` update chain** (first unlock **erases internal
    storage**), after which USB or on-screen OTA works. LAN install over **root
    SSH** preserves data. Installer verifies `SHA256SUMS.txt.sig` and the SHA-256
    of the official base. No stock firmware binaries are redistributed.
  - **Revert to stock:** documented -- `enginex-installer --restore-stock`
    (1st-gen, via Computer Update mode) or `--uninstall` / "Revert to Stock" in
    the `:8080` console (2nd-gen, keeps library).
- **deathcamel58 "Denon Reverse Engineering Help"**
  (deathcamel58.github.io/denon-reverse-engineering) -- the primary
  reverse-engineering reference: firmware layout, extract/repack, UART/fastboot,
  button combos, SoC. Read directly.
- **Official Engine OS 5.4** (Dec 2026) adds offline streaming, Serato on Prime
  4 G2, stability fixes -- no official SSH/dev-mode feature is documented for
  Engine OS (unlike the Akai 3.10.1 line). SSH on these decks remains a
  community/RE path.

---

## Risk / brick recovery

- **2nd-gen first unlock wipes internal storage** -- back up first. Power/USB
  interruption during a flash can damage the unit (EngineX warns explicitly,
  and so does deathcamel58 for the OEM commands).
- 1st-gen is the forgiving case: AZ01 is repackable, maskrom + `rkdeveloptool`
  and the USB/UART update modes give real recovery options, and EngineX ships a
  restore-to-stock path.
- EngineX is independent / unaffiliated with inMusic; flashing voids warranty.

---

## The "improve" path

1. **1st-gen (SC6000/SC5000/Prime 4/Prime Go): install EngineX-OS** for an
   immediate large feature jump (4-deck, stems, streaming, Pro DJ Link),
   reversible to stock. Best effort-to-reward in the group.
2. **Build your own:** unpack the 1st-gen AZ01 rootfs (`mpcimg` + binwalk),
   modify, repack, and flash via USB update mode; use UART/`rkdeveloptool` as the
   safety net. Fully feasible from the file, no vendor key needed on AZ01.
3. **2nd-gen (Prime 4+, G2, System One):** EngineX still supports them, but
   accept the one-time OEM-unlock storage wipe; building your own signed AZ0x
   image is blocked without the `denon-1` key.

---

## Provenance (URLs)

- Engine OS downloads (official, per-device `*-Update.img`): https://enginedj.com/downloads
  - Current images analyzed (headers): `https://public.inmusiccdn.com/Engine/5.4.0/RELEASE/dfc200413d8b1d63/SC6000-5.4.0-Update.img` (+ PRIME4, PRIMEGO, PRIME4PLUS)
- EngineX-OS: https://github.com/Cd1s/EngineX-OS (releases: https://github.com/Cd1s/EngineX-OS/releases)
- Denon Reverse Engineering Help: https://deathcamel58.github.io/denon-reverse-engineering/
  - Updating / recovery: https://deathcamel58.github.io/denon-reverse-engineering/updating.html
  - Extracting: https://deathcamel58.github.io/denon-reverse-engineering/extracting.html
  - Signed layout: https://deathcamel58.github.io/denon-reverse-engineering/signed-firmware-layout.html
  - Unsigned layout: https://deathcamel58.github.io/denon-reverse-engineering/unsigned-firmware-layout.html
- inMusic firmware format overview (codename table, AZ01/AZ0x): https://deathcamel58.github.io/denon-reverse-engineering/firmware.html
- `mpcimg` tool: https://github.com/TheKikGen/MPC-LiveXplore/tree/master/imgmaker
- Engine OS 5.4 (official, Dec 2026): https://sonicstate.com/news/2026/12/03/engine-dj-update/
- Prime Go console access (3rd-party RE): http://dnttalo.cluster029.hosting.ovh.net/doku.php?id=denon_prime_console
