# Methodology

How devices in this survey were investigated. The goal each time is to answer
two questions: *can the firmware be modified?* and *if not, what is the best way
to improve the device anyway?*

## Firmware images

1. **Get the real artifact.** Download the actual firmware file from the vendor's
   downloads page, not a description of it.
2. **Identify the container.** Look at the header with a hex dump. Vendor images
   usually start with an ASCII version/build string followed by a few length
   fields, then the payload.
3. **Measure payload entropy.** Compute Shannon entropy over the payload bytes.
   - ~8.000 bits/byte = statistically flat random = **encrypted** (AES-grade).
     Compression alone rarely reaches a flat 8.0.
   - Lower, with structure = compressed and/or contains plaintext regions worth
     unpacking (filesystems, segments).
4. **Look for plaintext.** Run `strings` over the payload. Readable config,
   paths, or a filesystem magic number means there is something to take apart.
   Nothing but the header string means it is opaque (encrypted).

## Flasher / editor tools

When the firmware is opaque, the question becomes *where does the crypto happen?*
If the vendor's editor decrypts or re-signs the image before sending it, the key
is in the editor and can be found. If not, the key lives in the device.

1. **Get the editor binary** (Mac Mach-O is usually the cleanest to read).
2. **Dump strings and the symbol table.** For a C++/JUCE app the mangled symbol
   names reveal class and method structure (e.g. `ConnectPage::UpdateFirmware`).
3. **Search for crypto.** Grep for `aes`, `rsa`, `sha`, `encrypt`, `decrypt`,
   `sign`, `verify`, `key`. Filter out false positives from bundled libraries
   (libpng sRGB, TLS/pkcs7, Apple accessibility).
   - **No crypto symbols = the editor does not handle the key.** The device does.
     Decompiling further will not yield a way in.
4. **Find the transport.** Look for the control protocol (OSC/UDP sockets,
   network ports). Verify any port guess against the surrounding strings before
   trusting it — numbers like `69` turn up inside unrelated data.

## Control-surface devices

For class-compliant USB-MIDI controllers there is typically no firmware to flash.
The investigation shifts to documenting the control surface:

- Which notes/CCs each pad, knob, fader, and button sends.
- How the LEDs are addressed (on simple Akai units, note velocity selects the
  color; the host drives them).
- Whether any config persists in the device (e.g. an onboard CC-remap editor).

That map is enough to repurpose the device entirely from host software or a
companion microcontroller.
