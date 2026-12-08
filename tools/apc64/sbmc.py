#!/usr/bin/env python3
"""
sbmc.py - the APC64 "SBMC" 7-in-8 MIDI SysEx payload codec.

Reverse-engineered from the official updater's
    LRaneMidiFirmwareUpdaterUtils::sbmcEncode8To7  (0x100090280)
    LRaneMidiFirmwareUpdaterUtils::sbmcDecode7To8  (0x10008f490)
    LRaneMidiFirmwareUpdaterUtils::sbmc8To7Size    (0x10009bb60)
    LRaneMidiFirmwareUpdaterUtils::sbmc7To8Size    (0x10009bb40)
(x86_64 slice of "Akai Professional APC64 Firmware Updater").

MIDI data bytes may only use 7 bits (0x00-0x7f); 0x80+ is reserved for status
bytes. To ship arbitrary 8-bit firmware over SysEx, every 7 payload bytes are
grouped with one leading "high-bits" byte:

    group = [ hi, d0 & 0x7f, d1 & 0x7f, ... up to d6 & 0x7f ]

where bit k of `hi` (k = 0..6) is the top bit (0x80) of data byte dk. The flag
byte comes FIRST in each group (many MIDI schemes put it last; this one does
not). The device bootloader runs the matching decode.

Size formulas (exact, from the binary):
    encode_size(n) = (8*n + 6) // 7      # sbmc8To7Size
    decode_size(n) = (7*n + 7) // 8      # sbmc7To8Size (an upper bound)

Validation (see test_sbmc.py): decode(encode(x)) == x for every length
0..512, and len(encode(x)) == encode_size(len(x)) for all of them. Because the
decoder here is a faithful transcription of the device-side routine, an encoder
proven to be its exact inverse produces a stream the device reconstructs
correctly. (This is verified offline; a full on-device flash is not, see
apc64_update.py.)
"""


def encode_size(n):
    """Encoded length of n raw bytes (vendor sbmc8To7Size)."""
    return (8 * n + 6) // 7


def decode_size(n):
    """Upper-bound decoded length of n encoded bytes (vendor sbmc7To8Size)."""
    return (7 * n + 7) // 8


def encode(data):
    """Pack raw 8-bit bytes into 7-bit SysEx payload bytes."""
    out = bytearray()
    for i in range(0, len(data), 7):
        chunk = data[i:i + 7]
        hi = 0
        for k, b in enumerate(chunk):
            if b & 0x80:
                hi |= (1 << k)
        out.append(hi)
        for b in chunk:
            out.append(b & 0x7f)
    return bytes(out)


def decode(data):
    """Unpack 7-bit SysEx payload bytes back into raw 8-bit bytes."""
    out = bytearray()
    hi = 0
    group = 0
    for b in data:
        if group == 0:
            hi = b
        else:
            out.append((((hi << (8 - group)) & 0x80) | (b & 0x7f)) & 0xFF)
        group = 0 if group >= 7 else group + 1
    return bytes(out)


if __name__ == "__main__":
    import os
    for n in range(0, 513):
        d = os.urandom(n)
        e = encode(d)
        assert decode(e) == d, f"roundtrip fail n={n}"
        assert len(e) == encode_size(n), f"size fail n={n}"
    print("sbmc.py: roundtrip 0..512 OK, sizes match vendor sbmc8To7Size")
