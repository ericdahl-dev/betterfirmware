#!/usr/bin/env python3
"""Parse Arturia .led firmware update files (KeyStep, KeyStep 37, BeatStep,
BeatStep Pro and related MIDI Control Center devices).

Format (inferred from the files, extending dsgruss.com 2020 KeyStep notes):
  file   = ASCII hex text; decoded bytes = sequence of records
  record = u16 BE length L, then L bytes:
             4-byte product tag, command stream, u16 LE checksum
           checksum = (0x10000 - sum(body without the checksum)) & 0xFFFF
  commands (opcode + 5 parameter bytes, big-endian, page unit = 256 bytes):
    09 PPPP NNNN xx    select/erase page PPPP (meaning of NNNN unclear)
    0a OOOOOO LLLL     load LLLL data bytes (follow inline) into RAM buffer at OOOOOO
    0b PPPP NNNN xx    program buffer to flash page PPPP, NNNN pages
    0d .. / 0e ..      finalize (exact meaning unverified)
    00                 end of commands in this record
Standard library only. Usage:
  arturia_led.py FILE.led [--out image.bin] [--base 0x08000000]
  arturia_led.py FILE.led --repack image.bin --write NEW.led [--fix-image-sum]
    Rebuild a .led using FILE.led as the template: every 0a data payload is
    refilled from image.bin (same layout as --out) and every record checksum is
    recomputed. --fix-image-sum also rewrites the last u16 of the image with
    (0x10000 - sum(all other bytes)) & 0xFFFF (the KeyStep / KeyStep 37 /
    BeatStep Pro whole-image check). With an unmodified image the output is
    byte-identical to the template (use this to prove the round trip).
    Research tool: nothing here talks to a device.
"""
import sys, math, zlib, argparse, collections, struct

def records(d):
    p = 0
    while p + 2 <= len(d):
        L = int.from_bytes(d[p:p+2], 'big')
        yield p, d[p+2:p+2+L]
        p += 2 + L

def entropy(b):
    if not b: return 0.0
    c = collections.Counter(b); n = len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('--out'); ap.add_argument('--base', default='0x08000000')
    a = ap.parse_args()
    base = int(a.base, 0)
    d = bytes.fromhex(open(a.file).read().strip())
    tags = collections.Counter(); bad = 0; ops = collections.Counter()
    buf = bytearray(0x10000); image = {}; finals = []
    nrec = 0
    for off, body in records(d):
        nrec += 1
        s = (0x10000 - sum(body[:-2])) & 0xFFFF
        if s != int.from_bytes(body[-2:], 'little'): bad += 1
        tags[body[:4].hex()] += 1
        q = 4; cmd = body[:-2]
        while q < len(cmd):
            op = cmd[q]; ops[op] += 1
            if op == 0x00: break
            prm = cmd[q+1:q+6]; q += 6
            if op == 0x0a:
                o = int.from_bytes(prm[:3], 'big'); n = int.from_bytes(prm[3:5], 'big')
                buf[o:o+n] = cmd[q:q+n]; q += n
            elif op == 0x0b:
                pg = int.from_bytes(prm[:2], 'big'); n = int.from_bytes(prm[2:4], 'big') * 256
                image[pg*256] = bytes(buf[:n])
            elif op in (0x0d, 0x0e):
                finals.append((op, prm.hex()))
            elif op != 0x09:
                print('unknown opcode %02x at record@%d' % (op, off)); break
    print('file bytes (decoded): %d  records: %d  bad checksums: %d' % (len(d), nrec, bad))
    print('product tags:', dict(tags)); print('opcodes:', {hex(k): v for k, v in ops.items()})
    print('finalize cmds:', finals)
    lo = min(image); hi = max(k + len(v) for k, v in image.items())
    img = bytearray(b'\xff' * (hi - lo))
    for k, v in image.items(): img[k-lo:k-lo+len(v)] = v
    print('image: flash 0x%08x-0x%08x (%d bytes)' % (base+lo, base+hi, len(img)))
    sp, rst = struct.unpack('<II', img[:8])
    print('vector table: SP=0x%08x Reset=0x%08x' % (sp, rst))
    print('entropy: %.3f bits/byte' % entropy(img))
    w = 4096; hiw = sum(1 for i in range(0, len(img), w) if entropy(img[i:i+w]) > 7.9)
    print('4K windows > 7.9 bits/byte: %d of %d' % (hiw, (len(img)+w-1)//w))
    t = img.rstrip(b'\xff')
    print('16-bit sum of whole image: 0x%04x ; last u16 LE 0x%04x ; (0x10000-sum(all but last2))=0x%04x' % (
        sum(t) & 0xFFFF, int.from_bytes(t[-2:], 'little'), (0x10000 - sum(t[:-2])) & 0xFFFF))
    print('crc32(image to last non-FF): 0x%08x' % (zlib.crc32(t) & 0xffffffff))
    if a.out:
        open(a.out, 'wb').write(img); print('wrote', a.out)

def repack(template, image_path, out_path, fix_sum):
    d = bytes.fromhex(open(template).read().strip())
    # first pass: learn layout (which buffer bytes land on which flash page)
    pages = []  # (record index, data offset in decoded file, length, flash offset)
    buf_src = {}  # buffer offset -> (file offset, length)
    recs = list(records(d))
    pending = []
    for ri, (off, body) in enumerate(recs):
        q = 4; cmd = body[:-2]
        while q < len(cmd):
            op = cmd[q]
            if op == 0x00: break
            prm = cmd[q+1:q+6]; q += 6
            if op == 0x0a:
                o = int.from_bytes(prm[:3], 'big'); n = int.from_bytes(prm[3:5], 'big')
                pending.append((o, off + 2 + q, n)); q += n
            elif op == 0x0b:
                pg = int.from_bytes(prm[:2], 'big'); n = int.from_bytes(prm[2:4], 'big') * 256
                for (o, fo, ln) in pending:
                    pages.append((pg*256 + o, fo, ln))
                pending = []
    lo = min(p[0] for p in pages)
    img = bytearray(open(image_path, 'rb').read())
    if fix_sum:
        s = (0x10000 - sum(img[:-2])) & 0xFFFF
        img[-2:] = s.to_bytes(2, 'little')
    out = bytearray(d)
    for flash, fo, ln in pages:
        out[fo:fo+ln] = img[flash-lo:flash-lo+ln]
    covered = set()
    for flash, fo, ln in pages: covered.update(range(flash-lo, flash-lo+ln))
    stray = [i for i in range(len(img)) if img[i] != 0xFF and i not in covered]
    if stray:
        raise SystemExit('image has %d non-FF bytes in pages the template never programs (first at +0x%x); not supported' % (len(stray), stray[0]))
    for off, body in records(bytes(out)):
        L = len(body); s = (0x10000 - sum(out[off+2:off+L])) & 0xFFFF
        out[off+L:off+L+2] = s.to_bytes(2, 'little')
    open(out_path, 'w').write(bytes(out).hex().upper())
    print('wrote', out_path, '(%d decoded bytes)' % len(out))

if __name__ == '__main__':
    if '--repack' in sys.argv:
        ap = argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('--repack', required=True)
        ap.add_argument('--write', required=True); ap.add_argument('--fix-image-sum', action='store_true')
        a = ap.parse_args(); repack(a.file, a.repack, a.write, a.fix_image_sum)
    else:
        main()
