#!/usr/bin/env python3
"""List the sections of a Korg "KORG SYSTEM FILE" (.vsb) updater image.

Read-only. Standard library only. Run with: python3 -I korg_vsb.py <file.vsb>

Layout inferred from one file (MS-20M Kit System Updater 1.01,
x14210_0101.vsb, December 2026); field meanings beyond the magic, name and
payload length are guesses and are labeled as such in the output.

Each section is a 0x100-byte header followed by its payload:
  0x00  16 bytes  "KORG SYSTEM FILE"
  0x10  16 bytes  product name, NUL padded (e.g. "MS-20 kit")
  0x20   8 bytes  "SYSTEM" NUL padded
  0x29   1 byte   section index? (1 in the first section, 0 in the second)
  0x2A   2 bytes  version major, minor? (01 01 for "1.01")
  0x2D   2 bytes  device/family id? (01 26)
  0x34   u32 LE   payload length (matches the distance to the next header)
  0x3C   u32 LE   payload length again
"""
import collections
import math
import struct
import sys

MAGIC = b"KORG SYSTEM FILE"


def entropy(b):
    if not b:
        return 0.0
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in collections.Counter(b).values())


def main(path):
    d = open(path, "rb").read()
    print(f"file {path}: {len(d)} bytes, entropy {entropy(d):.3f} bits/byte")
    off = 0
    idx = 0
    while off + 0x100 <= len(d) and d[off:off + 16] == MAGIC:
        h = d[off:off + 0x100]
        name = h[0x10:0x20].split(b"\0")[0].decode("ascii", "replace")
        kind = h[0x20:0x28].split(b"\0")[0].decode("ascii", "replace")
        plen = struct.unpack_from("<I", h, 0x34)[0]
        plen2 = struct.unpack_from("<I", h, 0x3C)[0]
        body = d[off + 0x100:off + 0x100 + plen]
        used = len(body.rstrip(b"\xff"))
        print(f"section {idx} @0x{off:06x}: name={name!r} type={kind!r} "
              f"idx?={h[0x29]} version?={h[0x2A]}.{h[0x2B]:02d} "
              f"id?=0x{h[0x2D]:02x}{h[0x2E]:02x} payload=0x{plen:x} (dup 0x{plen2:x}) "
              f"used=0x{used:x} entropy(used)={entropy(body[:used]):.3f}")
        print(f"  header bytes 0x28-0x3F: {h[0x28:0x40].hex(' ')}")
        print(f"  payload head: {body[:32].hex(' ')}")
        off += 0x100 + plen
        idx += 1
    if off != len(d):
        print(f"trailing/unparsed bytes from 0x{off:x} ({len(d) - off} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: korg_vsb.py <file.vsb>")
    main(sys.argv[1])
