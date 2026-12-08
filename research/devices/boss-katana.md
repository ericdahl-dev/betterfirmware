# Boss Katana amplifiers (Mk1, MkII, Gen 3)

**Type:** Modeling guitar combo/head amplifiers with built-in BOSS effects,
USB (audio + MIDI) for BOSS Tone Studio editing and USB mass-storage firmware
updates.
**Reflash target:** **MkII: plausible but unproven.** The v2.00 update image is
**not encrypted and not signed**: two LZSS-compressed ARM images, each guarded
only by a 32-bit byte-sum (both verified here). Nobody has published a patched
Katana firmware, and brick recovery is unknown. **Gen 3: No** (application and
updater payloads are encrypted).
**Best path:** The **SysEx parameter protocol** (the "sneaky amps", hidden
parameters and external preset/CC bridges) works today on every generation
with zero brick risk. Firmware patching of the MkII is a research lead, not a
practical path yet.

## Platform

- **Main CPU: ARM Cortex-M3/M4/M7 class (ARMv7-M), Thumb-2 code.** Verified
  here: the decompressed MkII application starts with `mov.w r0, #8;
  msr BASEPRI, r0` (`4F F0 08 00 80 F3 11 88`); `BASEPRI` exists only on
  ARMv7-M. The application is linked to run at `0x60000000` (the Cortex-M
  external-memory region). The exact SoC is **not identified**; the image
  header names it only `ESC91` (MkII) / `ESC4` (Gen 3), which look like Roland
  internal part or platform names (unverified).
- **DSP: Roland "ESC2"** (MkII). The application has a parameter class
  `CPrmESC2DT1` / `CPrmESC2RQ1` and memory names `DSP_PRAM0/1`, `DSP_IRAM0/1`,
  `DSP_ERAM_INTERNAL/EXTERNAL` - verified as strings here. "ESC2" as a Roland
  custom DSP is an inference from these names.
- Internal product codes in the image headers: **AP122** (MkII), **AP146**
  (Gen 3).

## Firmware investigated

### KATANA MkII, System Program v2.00

- **File:** `katana2_sys_v200.zip` (1,053,415 bytes, sha256
  `0eb78085...622cd112`) containing `KATANAM2.BIN` (4,194,304 bytes = a full
  4 MiB flash image, dated 2022-07-11) and `ROMINFO.TXT`
  (`0064,0507,4096` - meaning not decoded; 4096 is probably the image size in
  KiB).
- **Not encrypted.** Code regions are LZSS-compressed (entropy ~7.68, not a
  flat 8.0) with readable fragments; decompression reproduces exact sizes.
- **Flash map (verified here):**

| range | contents |
|---|---|
| `0x000000` | header `ESC91.000`, fields incl. `0x1318` (boot size?) and `0x400000` (image size); Cortex-M vector table at `0x30` (SP `0x010117A0`, reset `0x01000E19`) |
| `0x002000` | **updater** image, header `AP122 Updater  14-0117_11:14:45  1.000003` |
| `0x040000` | **application** image, header `AP122 Appli  220711183308  2.000127` |
| `0x131C1B`-`0x2FFFFF` | erased (`0xFF`) |
| `0x300000` | factory patch data: magic `AA 55 AF 07`, `KATANA Mk2`, raw parameter records with preset names ("Modern Brown", "Classic Crunch", ...) |
| rest | erased |

- **Image header (0x40 bytes):** 40-byte ASCII name/date/version, then u32 LE:
  load address `0x60000000`, header size `0x40`, compressed length, **checksum**,
  load address again, uncompressed length.
  - Updater: length `0x1F6DB`, checksum `0x00F295AD`, unpacked `0x27394`.
  - Application: length `0xF1BDB`, checksum `0x07324ACE`, unpacked
    `0x1E311C` (1,978,652 B).
  - **Checksum = plain 32-bit byte-sum of the compressed payload**, verified
    for both images.
- **Compression = classic Okumura LZSS** (4,096-byte ring buffer initialized
  to spaces, 18-byte max match, threshold 2, flag bits LSB-first, 1 =
  literal). Verified: decompressing the application yields exactly the
  `0x1E311C` bytes the header declares, and it begins with valid Thumb-2 code.
- **Not checked:** the boot header at `0x0` has further fields (e.g.
  `0x01631151`) that may be a checksum over the boot block; tested byte-sum
  and CRC32 over plausible ranges without a match.
- **Delivery (official):** put the amp in update mode so it mounts as a
  `BOSS_KTNMK2` USB drive, copy `KATANAM2.BIN` and `ROMINFO.TXT`, wait; never
  power off during the update
  ([Roland support](https://support.roland.com/hc/en-us/articles/19444871495963-KATANA-MkII-System-Program-Firmware-Version-Update-Process-Videos),
  [BOSS v2.00 page](https://tr.boss.info/support/by_product/katana-50_mk2/updates_drivers/506093)).
  The updater's own strings (`ROMINFO`, `FILE NOT FOUND`, `COMPARE`,
  `Updater sum`, `FAT12`, `BOSS_KTN`) match this flow: it reads a FAT12 drive,
  checks the file and the sum, erases and writes.

### KATANA Gen 3, System Program v1.07

- **File:** `katana3_sys_v107.zip` (sha256 `2fb8fbf3...6048b1ed`):
  `KATANA3.bin` (4,194,304 bytes, 2024-10-02) and `ROMINFO.TXT`
  (`0040,0767,4096`).
- Same overall layout idea, new platform tag: header `ESC4` at `0x0`,
  `AP146_UPD 1.00001` at `0x8000`, `AP146_APP 1.070106` at `0x28000`
  (1,171,776-byte payload, load address `0x60000000`).
- **Encrypted.** Payload entropy **7.995 bits/byte** in every 32 KB window
  for both the updater and the application, with no readable strings.
  Compressed size equals stored size in the header (no separate compression
  stage visible). The header's 32-bit check value is **not** a byte-sum,
  u16-sum or CRC32 of the ciphertext (tested), so it is probably computed over
  the plaintext or is a MAC.
- Conclusion: from MkII to Gen 3 BOSS moved from plaintext + byte-sum to an
  encrypted image. Gen 3 reflashing would need the key from the device.

## What the community has done

All existing Katana "mods" are **protocol tricks**, not firmware patches. We
found no published modified Katana firmware (searches of GitHub and the web,
2026-12-07).

- **Sneaky amps.** The Mk1 firmware contains **28 amp types** (they appear to
  be the GT-100 preamps), of which the panel and Tone Studio expose 5. They
  are selected by writing the amp-type parameter over SysEx, by editing a
  Tone Studio liveset (`.tsl` JSON, field `preamp_a_type`), or with a
  third-party editor. A ready "Sneaky Amps" liveset exists.
  ([katana-dev/docs how-to](https://github.com/katana-dev/docs/blob/master/how-to/use-28-amp-types.md),
  [amp type table](https://github.com/katana-dev/docs/blob/master/tables/amp-types.md);
  tested by the authors on Mk1 firmware 1.0.2.)
  A browser liveset editor maps them by SysEx value (e.g. `0x0B` TWEED,
  `0x0D` VO DRIVE, `0x0F` MATCH DRIVE):
  [katana-tweaker](https://github.com/veddermatic/katana-tweaker), hosted at
  <https://eskimospy.com/katana/>.
- **MkII:** a user reports 15 of the hidden amps load on a Katana Head MkII,
  with a side effect that the send/return loop goes silent
  ([katana-dev/docs#9](https://github.com/katana-dev/docs/issues/9), user
  report, unverified).
- **Reverse-engineered SysEx API.** The Katana uses Roland's usual
  address-map SysEx (DT1/RQ1) "on par with the GT-100", undocumented by Roland
  and reconstructed by sniffing Tone Studio's USB traffic
  ([katana-midi-bridge](https://github.com/snhirsch/katana-midi-bridge), 2017).
  That project adds unlimited external presets recalled by PC and maps
  "deep" parameters to CCs; a commercial counterpart is Primova Sound's
  MIDX-20 (named in the same README).
- **FxFloorBoard** (Colin Willcocks, "Gumtown"; GPLv2, Qt/C++) - the long-
  running third-party editor for BOSS GT units, ported to Katana, exposing
  parameters Tone Studio hides (CUSTOM amp sub-parameters etc.).
  <https://sourceforge.net/projects/fxfloorboard/>. Its maintainer notes he
  no longer owns a Mk1 or MkII to test with
  ([SourceForge activity](https://sourceforge.net/p/fxfloorboard/activity)).
- Community hub: [katana-dev](https://github.com/katana-dev) (docs, Go
  library, Android editor) and the VGuitarForums Katana Dev board linked from
  its README.
- 2026 wave of editors and controllers (not reviewed): e.g. Rust editor
  [haze](https://github.com/wiktor-jozwiak/haze), Gen 3 editor
  [katatone](https://github.com/jpbarraca/katatone),
  [rusty-boss](https://github.com/Splatink/rusty-boss),
  [TuxKatana](https://github.com/s4mdf0o1/TuxKatana), BLE bridges and many
  ESP32/Arduino foot controllers.
- Activity: the protocol scene peaked 2017-2020 and is active again in
  2026 for editors; there is no firmware-level scene.

## Risk / brick recovery

- **Protocol mods: none.** Out-of-range amp types or hidden parameters are
  reset by a patch change or factory reset (sneaky amps are documented as
  louder than expected; test at low master volume).
- **Firmware:** the update writes from a mass-storage drive served by the
  updater image at `0x2000`. The small boot block at `0x0` presumably chooses
  between updater and application, so an interrupted application write
  should still leave update mode reachable - **but this is unverified**, and
  it is unknown whether the official update also rewrites the boot and
  updater regions (the image covers the whole 4 MiB). BOSS warns that power
  loss mid-update can "destroy" the unit. No public brick-recovery method
  (UART/SWD) is known.

## Verdict

The MkII's update format is about as weak as the Akai MPX8's: whole-flash
image, LZSS (a 1990s public-domain scheme), a byte-sum, no encryption, no
signature visible. Unlike the MPX8, the image **does contain the CPU
program**, so a code patch is technically possible: decompress, patch Thumb-2
code, recompress (or store), fix the two header fields and the byte-sum. That
makes the MkII a **candidate custom-firmware target that nobody has touched**.
What blocks it is not crypto but risk: nobody knows whether a bad application
image is recoverable, and the boot-block check is undecoded.

Gen 3 is closed (encrypted image).

Practical paths, in order:

1. **Protocol layer (works now, all generations):** the sneaky amps and hidden
   parameters via SysEx; a better editor, a preset/CC bridge, or a pedal
   controller. Mostly already done by the community; incremental value only.
2. **MkII firmware research (no hardware needed for the first steps):**
   - Load the decompressed application at `0x60000000` in Ghidra (ARM
     Cortex, Thumb) and map the SysEx address handlers. Two leads: the
     parameter tables that gate which amp types the panel cycles through (a
     patch could add sneaky amps to the panel knob), and the `CPrmESC2DT1`
     class, whose errors ("PRG Set without DSP Halt", "Set to UnKnown
     Memory") suggest a SysEx path that writes **ESC2 DSP program RAM** -
     if reachable from USB, that would allow custom DSP code without
     reflashing at all (speculative).
   - Decode the boot-block header check and the updater's write sequence to
     establish whether update mode survives a bad application write.
   - Build a round-trip tool (unpack, recompress, re-sum) and prove that
     repacking the stock image reproduces it byte for byte.
3. Only then, on a sacrificial unit, flash a trivially modified image (a
   string change) to confirm the amp accepts it.

## Tools

Read-only scripts (stdlib only, not committed), in a local scratch folder (not committed):
`katana_hdr.py <KATANAM2.BIN> <hdr_offset_hex>` (tests checksum candidates for
an `AP122` header), `lzss_try.py <file> <off> <len> <out>` (Okumura LZSS
decoder), `entropy_map.py <file>`.

## Provenance

- **Official downloads:**
  `https://static.roland.com/assets/media/zip/katana2_sys_v200.zip` (linked
  from the BOSS v2.00 page above) and
  `https://static.roland.com/assets/media/zip/katana3_sys_v107.zip` (linked
  from <https://tw.boss.info/support/by_product/katana-50_gen_3/updates_drivers/509202>).
- **Verified here:** both containers' layouts and headers, the MkII byte-sum
  for both images, LZSS decompression to the declared size, the ARMv7-M
  instruction evidence, the ESC2 strings, the factory patch block, Gen 3
  entropy and the failed checksum tests.
- **From community sources, not re-verified:** the 28 sneaky amps and their
  values, MkII hidden-amp behavior, the SysEx API description, FxFloorBoard
  capabilities.
- Searches for any patched/custom Katana firmware returned nothing
  (2026-12-07); absence is not proof.
- No vendor firmware is committed.
