#!/usr/bin/env python3
"""armscatter.py - decode the ARM Compiler (armcc / Keil MDK) scatter-load
region table of a raw Cortex-M image and rebuild the initial RAM image.

ARM Compiler 5 startup (__main -> __scatterload) reads a table of 16-byte
entries {load_addr, exec_addr, size, handler}. Handlers are __decompress
(RW data, LZ77-style compressed), __scatterload_copy or
__scatterload_zeroinit (ZI/.bss). This tool finds the table from the
__scatterload ADR anchor, prints the regions and, with --out, writes the
decompressed initial RAM contents (RW data followed by ZI zeros) so global
variables and their initial values can be inspected at their RAM addresses.

Usage:
    python -I armscatter.py IMAGE.bin [--base 0x08003000] [--table-ptr 0x08003164] [--out ram.bin]

--table-ptr is the address of the two relative words {table_start-ptr,
table_end-ptr} that __scatterload loads with ADR + LDM (for the BeatStep Pro
2.0.1.6 image it is 0x08003164). If omitted, the tool searches for the
__scatterload instruction pattern.
Standard library only. Reads the image; writes only the --out file.
"""
import struct, sys


def decompress(src, pos, size):
    """ARM __decompress1 (the variant whose code is at 0x0800316c in BSP 2.0.1.6)."""
    out = bytearray()
    while len(out) < size:
        c = src[pos]; pos += 1
        lit = c & 7
        if lit == 0: lit = src[pos]; pos += 1
        run = c >> 4
        if run == 0: run = src[pos]; pos += 1
        for _ in range(lit - 1):
            out.append(src[pos]); pos += 1
        if c & 8:
            back = src[pos]; pos += 1
            st = len(out) - back
            for k in range(run + 2):
                out.append(out[st + k])
        else:
            out += b'\x00' * run
    return bytes(out[:size]), pos


def find_table_ptr(d, base):
    # ADR r0,#imm ; LDM.W r0,{r10,r11} ; ADD r10,r0 ; ADD r11,r0
    i = d.find(bytes.fromhex('90e8000c'))
    while i >= 2:
        h = struct.unpack_from('<H', d, i - 2)[0]
        if h & 0xF800 == 0xA000 and (h >> 8) & 7 == 0:
            a = base + i - 2
            return ((a + 4) & ~3) + (h & 0xFF) * 4
        i = d.find(bytes.fromhex('90e8000c'), i + 1)
    return None


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    path = a.pop(0); base = 0x08003000; tp = None; out = None
    while a:
        k = a.pop(0)
        if k == '--base': base = int(a.pop(0), 16)
        elif k == '--table-ptr': tp = int(a.pop(0), 16)
        elif k == '--out': out = a.pop(0)
    d = open(path, 'rb').read()
    if tp is None: tp = find_table_ptr(d, base)
    if tp is None: sys.exit('scatter table not found')
    t0, t1 = struct.unpack_from('<2I', d, tp - base)
    s, e = (tp + t0) & 0xffffffff, (tp + t1) & 0xffffffff
    print('table ptr 0x%08x -> table 0x%08x-0x%08x' % (tp, s, e))
    ram = {}
    for x in range(s, e, 16):
        la, ea, sz, h = struct.unpack_from('<4I', d, x - base)
        # handler: absolute if even, else relative (ARM C library convention)
        kind = '?'
        hb = d[(h & ~1) - base:(h & ~1) - base + 4] if base <= (h & ~1) < base + len(d) else b''
        if la == ea or sz == 0: kind = 'none'
        if hb[:2] == bytes.fromhex('0a44'): kind = 'decompress'
        elif hb[:4] == bytes.fromhex('00230024'): kind = 'zeroinit'
        print('  load 0x%08x exec 0x%08x size 0x%x (%d) handler 0x%08x %s' % (la, ea, sz, sz, h, kind))
        if kind == 'decompress':
            data, end = decompress(d, la - base, sz)
            print('    compressed bytes 0x%08x-0x%08x' % (la, base + end))
            ram[ea] = data
        elif kind == 'zeroinit':
            ram[ea] = b'\x00' * sz
        else:
            ram[ea] = d[la - base:la - base + sz]
    if out:
        lo = min(ram); hi = max(k + len(v) for k, v in ram.items())
        img = bytearray(hi - lo)
        for k, v in ram.items(): img[k - lo:k - lo + len(v)] = v
        open(out, 'wb').write(img)
        print('wrote %s: RAM 0x%08x-0x%08x' % (out, lo, hi))


if __name__ == '__main__':
    main()
