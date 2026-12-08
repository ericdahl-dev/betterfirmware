# Akai MPC (One, Live / Live II, X, Key 61 / 37, X SE, One+ -- one platform)

**Type:** Standalone embedded-Linux music production workstation. Touchscreen,
pads, a full DAW-class application running on an ARM SoC, with USB-MIDI, audio
I/O, and a sampler/sequencer. Treated here as one platform with two hardware
generations.

**Reflash target:** **No longer practical by defeating the vendor chain -- but
you no longer need to.** Modern firmware (MPC OS 3.10.1, the current release) is
RSA-2048 signed with a dm-verity-protected rootfs (confirmed from the image,
below). The old mod path (KikGen `mpcimg`, the autorun hack, SSH-patched images)
only worked up to roughly MPC 2.9 / Force 3.9. As of November 2026 inMusic
itself shipped an **official developer mode with root SSH and an MIT-licensed
MPC Plugin SDK**, which replaces the reason anyone wanted to reflash.

**Best "improve" path:** **Official route.** Enable the 3.10.1 "Enhancements
(Beta)" developer panel (root SSH + on-device terminal) and build native plugins
with the MPC Plugin SDK. For older units stuck below 3.10, KikGen's SSH images
and `IamForce` are the legacy path.

---

## Two hardware generations

Both generations are documented by community reverse-engineering and confirmed
against the update images (see Firmware, below).

**Gen 1 (32-bit)** -- MPC X, X SE, Live, Live II, One, One+, Key 61, Key 37.
- SoC: **Rockchip RK3288**, quad-core ARM Cortex-A17 (ARMv7-A, 32-bit, NEON),
  ~1.6-1.8 GHz. (Wikipedia's RK3288 article lists Akai MPC and Force among its
  design wins; DTS filenames in the reverse-engineering notes contain `rk3288`.)
- Device-tree codenames: ACV5 (X), ACV5S (X SE), ACV8 (Live), ACVA (One),
  ACVA2 (One+), ACVB (Live II), ACVM (Key 61), ACVR (Key 37). These are the
  `inmusic,acv*` compatible strings; all eight are listed in the Gen1 update
  image header (confirmed below).
- The MPC Plugin SDK targets this group as "Cortex-A17 class" and builds 32-bit
  `arm-linux-gnueabihf` ELF shared objects for it.

**Gen 2 (64-bit)** -- MPC Live III, MPC XL, MPC One G2, MPC Key 37 G2.
- 64-bit AArch64, "Cortex-A55/A76 class" per the SDK. Akai markets a "Gen 2
  8-core processor" with ~4x the processing power of Gen 1. Exact SoC not
  confirmed from public sources (candidate: a Qualcomm or Rockchip octa-core; I
  could not verify the specific part, so leave it **unverified**).
- Codenames in the Gen2 image header: ACVA3, ACVC, ACVG, ACVR2, ADA2S
  (confirmed below). Announced models: MPC XL (NAMM 2026), MPC One G2 / Key 37
  G2 (June 2026).

Kernel: Gen2 runs **Linux 6.6.x PREEMPT_RT**, built with **Yocto** (older MPCs
used Buildroot), glibc 2.39. External mounts are `noexec`. (KikGen "MPC 3 first
analysis".)

---

## Firmware: obtained and analyzed

Both current images are public on inMusic's CDN, no login, linked from the Akai
MPC firmware downloads page (the page is a Gatsby site; the real URLs are in its
`page-data.json`):

- `MPC-3.10.1-Gen1-update.img` -- 168,021,920 bytes, dated 2026-11-10.
- `MPC-3.10.1-Gen2-update.img` -- 377,572,576 bytes, dated 2026-11-10.
- Both under
  `https://cdn.inmusicbrands.com/Software/MP3108CNOVOP/`.

### Gen 1 container (`AZ01`)

- Header magic **`AZ01`**, build string `SNAPSHOT-20261107130239`, description
  `MPC upgrade image`. Device table lists all eight `inmusic,acv*` codenames.
- Single partition `PARTL` named `rootfs`, compression `xz`, integrity `sha1`.
- Payload is an **xz stream** (magic `FD 37 7A 58 5A`) at offset 0x155; it
  decompresses to a **Linux ext2/ext4 filesystem** (superblock magic `0x53EF`
  at 0x438 confirmed). So the rootfs is plaintext once xz is removed -- but see
  the signature finding, which is the decisive point.
- Trailer ends with an `EOF\x10\x00\x00\x00` marker (matches KikGen's "EOF"
  trailer and the AZ01 container suite doc).

### The decisive finding: modern MPC firmware is signed and verity-protected

Pulled from the Gen1 3.10.1 rootfs itself (via `debugfs`, no mounting), several
`/usr/bin/az01-*` binaries establish the integrity chain:

- **`az01-signed-fs`** -- sets up a dm-verity device and verifies it against an
  RSA signature. Strings: `EVP_DigestVerifyInit`, `EVP_sha256`,
  `PEM_read_PUBKEY`, `OPENSSL_3.0.0`, `/usr/lib/az0x/pubkeys/%s.pub`, and the
  fatal errors `invalid image: bad verity signature` and `invalid image: no
  trusted signature found`.
- **`/usr/lib/az0x/pubkeys/akai-1.pub`** -- a real **2048-bit RSA public key**
  (confirmed with `openssl pkey -text`: "Public-Key: (2048 bit)").
- **`az01-bootloader-sig`** -- SHA-256 over the image, checks `RSA bits`,
  `hash bits`, and a version field; prints `signing key hash:` and refuses on
  `wrong tag on signed image`.
- **`az01-image`** -- the container tool has `--verify` and `--signing-keys`;
  internals `az01_verify_image`, `az01_image_for_each_signature`,
  `(no valid signature found)`.
- **`az01-ssh-login`** -- a ForceCommand wrapper that pins SSH access to a unit
  by `inmusic,product-code` and `serial-number` read from the device tree (so
  SSH is tied to signed certificates / per-unit identity).

**Conclusion:** the rootfs is distributed xz-plaintext, but at install/boot it
is wrapped in dm-verity whose root hash is signed with an inMusic RSA-2048 key,
and the container itself carries an RSA signature the bootloader checks. A
modified rootfs would fail verity and be refused. This is a genuine secure-boot
style chain, not CRC. It is far stronger than the APC64 (`!Rbn`, CRC-only) or
the pre-3.10 MPC, and explains why the KikGen/MockbaMod image-patching approach
does not carry forward to current firmware.

### Gen 2 container (`AZ0x`)

- Header magic **`AZ0x`**, format version 1, build `SNAPSHOT-20261107130240`.
- Device codenames ACVA3, ACVC, ACVG, ACVR2, ADA2S. Key-name hint `akai-1`
  (same signing identity as Gen1).
- Partition markers `BOOT` (uncompressed FIT u-boot images), `PART` (xz),
  `PARR` (recovery). Each partition carries a **SHA-256**. A `u64`-length
  **signature block** sits before the first partition. (Layout matches
  deathcamel58's "AZ0x / signed firmware layout" notes: SHA-256 partition
  hashes, device mask, and a variable-length signature the author suspects is
  DER ECDSA -- unconfirmed.)
- Gen2 images are **not xz-compressed as one blob**; the rootfs is a raw ext
  partition inside the container (KikGen found it at a byte offset and
  loop-mounted it). The signing still gates it.

---

## Community work (verify / cite)

- **TheKikGen / MPC-LiveXplore** (github.com/TheKikGen/MPC-LiveXplore) -- the
  foundational MPC hacking project. Provides: `mpcimg` / `mpcimg2` (AZ01
  extract/repack tools, C and Python), SSH-enabled patched update images, the
  **autorun hack** (ran unsigned scripts from a USB stick by exploiting a gap in
  the `autorun.check` manifest hashing), **IamForce / IamForce2** (boots the
  Force application on an MPC from an SD card without touching internal
  firmware), `tkgl_bootstrap`, an `LD_PRELOAD` MIDI control-surface hack, and
  **VNC4MPC**. SSH images permit **root login with an empty password** and
  enable `sshd` at boot. Verified: repo cloned and read directly.
  - **Scope / version limit:** the autorun hack is documented as working up to
    MPC 2.9 / Force 3.9 on FAT32 media; KikGen itself forecast inMusic closing
    it. My image analysis confirms it is closed on 3.10.1 (signed verity).
- **Official MPC Plugin SDK** (github.com/inmusic-software/mpc-plugin-builder-sdk,
  **MIT license**, inMusic Brands) -- cloned and read. Header-only C++ framework
  (`framework/mpc_plugin.h`), builds VST 2.4 `.so` plugins for every MPC with
  one `tools/build.py` command (zig/gcc/docker cross-toolchains). Ships
  `tools/mpc_remote.py` and `tools/mpc_firmware.py` which talk to the device
  over **root SSH** in developer mode (confirms the official SSH path;
  `az01-update --file /data/az01-update.img`, `reboot loader`/`reboot update`).
  Targets glibc 2.31 for headroom; 32-bit `cortex_a17`, 64-bit `cortex_a55`.
- **SampQOL** and similar community mods raise track/FX limits; MusicRadar
  reports inMusic is now working "alongside some of these new community
  developers," i.e. semi-official (unverified beyond that reporting).

---

## Risk / brick recovery

- Any filesystem edit voids warranty and can prevent boot (KikGen warns
  explicitly). Modern signed firmware will simply refuse a tampered rootfs.
- Official recovery: the MPC has a USB update mode (hold a model-specific button
  at power-on, or `reboot loader`/`reboot update`), and will re-accept a signed
  vendor image. One forum user bricked an MPC One on a bad pre-3.10 image edit
  and recovered via USB update mode.
- The official developer panel (3.10.1) is a far safer sandbox: it turns SSH on
  and off cleanly and runs `autorun.sh` from a drive, with an on-screen terminal,
  `dmesg`, `journalctl`, and a resource monitor -- no firmware patching needed.

---

## The "improve" path, in order of preference

1. **Update to 3.10.1, enable Enhancements (Beta) -> External Plugin Support +
   Developer Panel.** You get root SSH, a terminal, and the ability to install
   VST2 `.so` plugins. Write plugins with the MIT SDK (synths, effects, drum
   synths), build with `tools/build.py`, push over the network with
   `tools/mpc_remote.py`. This is sanctioned, reversible, and cannot brick the
   signed system.
2. **Use the SDK's remote tooling** for live reload/debug over SSH -- effectively
   a supported "root shell + custom code" workflow that the community previously
   had to hack in.
3. **Pre-3.10 units only:** KikGen SSH images + IamForce for the classic mod
   experience, accepting the empty-root-password security tradeoff.
4. **No-firmware-access angle:** even stock, the MPC is a capable USB-MIDI host
   and standalone brain; the SDK means "modding" is now a plugin-authoring task,
   not a reverse-engineering one.

---

## Provenance (URLs)

- Akai MPC firmware downloads (page + `page-data.json` with real CDN links):
  https://www.akaipro.com/downloads-and-support/downloads/firmware/mpc/
- Firmware images (downloaded, analyzed):
  https://cdn.inmusicbrands.com/Software/MP3108CNOVOP/MPC-3.10.1-Gen1-update.img ,
  https://cdn.inmusicbrands.com/Software/MP3108CNOVOP/MPC-3.10.1-Gen2-update.img
- MPC 3.10.1 release notes (dev mode / SSH / SDK, supported models):
  https://cdn.inmusicbrands.com/Software/MPC/MOPN4PCOPEN/MPC%203.10.1%20-%20Release%20Notes.pdf
- Official MPC Plugin SDK (MIT): https://github.com/inmusic-software/mpc-plugin-builder-sdk
- TheKikGen MPC-LiveXplore: https://github.com/TheKikGen/MPC-LiveXplore
  - Autorun hack wiki: https://github.com/TheKikGen/MPC-LiveXplore/wiki/Custom-scripts-with-autorun-on-AKAI-MPC
  - SSH wiki: https://github.com/TheKikGen/MPC-LiveXplore/wiki/Enabling-SSH-on-the-MPC-Live-X-one-Force
  - MPC 3 first analysis (Gen2 Yocto/6.6 kernel): https://github.com/TheKikGen/MPC-LiveXplore/wiki/MPC-3-first-analysis
- inMusic update-image format reference (AZ01/AZ0x, SHA/signature):
  https://deathcamel58.github.io/denon-reverse-engineering/firmware.html
- RK3288 (SoC family, Akai listed): https://en.wikipedia.org/wiki/Rockchip_RK3288
- Coverage of the SDK / vibe-coding plugins (2026-11-12):
  https://www.synthtopia.com/content/2026/11/12/akai-opens-mpc-3-to-vibe-coding/ ,
  https://www.musicradar.com/music-tech/you-can-now-vibe-code-plugins-for-your-mpc-with-the-help-of-akais-official-sdk
- MPC XL / Gen2 processor marketing: https://www.kvraudio.com/news/65939
