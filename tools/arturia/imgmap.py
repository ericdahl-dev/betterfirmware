#!/usr/bin/env python3
"""Rough map of a raw firmware image: per-window entropy, erased (0xFF) and zero
fill, printable-ASCII density, and a crude Thumb-2 code score (fraction of
halfwords that look like common Thumb opcodes: push/pop/bl/ldr-literal/bx lr).
Usage: imgmap.py image.bin [base_hex] [window]"""
import sys, math, collections, struct
d = open(sys.argv[1], 'rb').read()
base = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
w = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
def ent(b):
    c = collections.Counter(b); n = len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
def thumb(b):
    hw = struct.unpack('<%dH' % (len(b)//2), b[:len(b)//2*2]); n = len(hw) or 1
    k = sum(1 for h in hw if (h & 0xFE00) in (0xB400, 0xBC00) or (h & 0xF800) in (0xF000, 0x4800) or h == 0x4770 or (h & 0xFF00) == 0x4600)
    return k / n
for i in range(0, len(d), w):
    b = d[i:i+w]
    ff = b.count(0xFF)/len(b); z = b.count(0)/len(b)
    pr = sum(1 for x in b if 32 <= x < 127)/len(b)
    t = thumb(b)
    kind = 'erased' if ff > .95 else 'zero' if z > .9 else 'code' if t > .18 else 'text/strings' if pr > .6 else 'data/tables'
    print('0x%08x  ent %.2f  ff %.2f  zero %.2f  ascii %.2f  thumb %.2f  %s' % (base+i, ent(b), ff, z, pr, t, kind))
