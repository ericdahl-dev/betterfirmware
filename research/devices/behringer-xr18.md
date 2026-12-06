# Behringer XR18

**Type:** 18-input X-Air rack digital mixer / USB audio interface.
**Reflash target:** **No** (encrypted + signed on-device).
**Best path:** External control/automation over the mixer's **OSC** protocol.

## Firmware investigated

From the vendor downloads page (product `0605-AAD`), firmware **v1.26**, offered
for two hardware revisions:

- Hardware V1 (X18/XR18): build `1.26-0-g350c0609`, ~1.18 MB
- Hardware V2 (XR18): build `1.26-0-g58d57b77`, built 2026-07-29, ~600 KB

Each `.update` file is a 128-byte header (ASCII version string + a couple of
length fields) followed by the payload.

### The payload is encrypted

Measured payload entropy was **8.000 bits/byte** for both files — statistically
flat random, the signature of AES-grade encryption. The only readable text in
either file is the version string in the header; everything after the header is
opaque. No plaintext, no filesystem, no leaking strings.

## Flasher analyzed: X-AIR-Edit 1.8.1

The flasher is **X-AIR-Edit**, a **JUCE C++ app** (analyzed statically on both
the macOS Mach-O and the Windows PE — strings + symbol table, not executed).

Key findings:

- It talks to the mixer over **OSC on UDP** (`UdpConnection`, `osc::pConnect`).
  The binary contains the entire X-Air OSC parameter tree (`/ch/…`,
  `/bus/N/eq/…`, `/bus/N/dyn`, `/status`, `/xinfo`, …).
- Firmware flashing is one method: `ConnectPage::UpdateFirmware()`. Associated UI
  strings: "Firmware Update", "Transferring data…", "Device will reboot now!",
  and the guard "Incompatible Mixer Firmware!".
- **No cryptography anywhere in the editor.** Searched both binaries for
  AES/RSA/SHA/encrypt/decrypt/sign/verify/key — nothing. The only "signature"
  hits are from bundled libraries (libpng sRGB profile, a pkcs7 string from the
  TLS stack).

### Conclusion: the key is in the hardware

Because the editor has no crypto and no key, it does not decrypt or re-sign the
image. It ships the opaque `.update` blob to the mixer, and the **mixer's own
bootloader** decrypts, verifies, and flashes it. "Incompatible Mixer Firmware!"
is the device refusing an image that does not match its model/version/signature.

So decompiling the flasher further will **not** yield a way in — there is no key
in it to find. Getting inside the firmware would mean attacking the on-device
crypto/bootloader (pulling the key off the silicon, or a boot exploit) — a
hardware reverse-engineering project in a different risk class.

## Where the value is: OSC

Like the X32, the X-Air mixers expose a deep (reverse-engineered, widely used)
**OSC control protocol** over the network. It is unencrypted and reachable over
Wi-Fi/Ethernet, and the editor binary already hands over the full command set.
Anything the mixer can do can be driven from code: custom mixing surface,
auto-mixing, scene logic, show automation, integration with other gear — no
firmware access required.

## Notes / corrections

- An early guess that the update used TFTP (port 69) was **wrong**: the `69`
  strings were incidental (color names like `dodgerblue`, etc.). The exact
  transfer sub-protocol to the device was not pinned down from strings; it would
  need a decompile of `UpdateFirmware()`. Not required to reach the conclusions
  above.
