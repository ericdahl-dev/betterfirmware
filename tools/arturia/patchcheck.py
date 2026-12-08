#!/usr/bin/env python3
"""patchcheck.py - check a text patch description against a raw flash image
and show what each edit does, without writing anything by default.

Patch format (same as DeckBridge tools/lc6000-firmware): one edit per line,
`ADDRESS OLD-HEX NEW-HEX`, absolute flash address, `#` starts a comment.

For every edit the tool checks that the image holds OLD at ADDRESS, that old
and new have the same length and that edits do not overlap, then prints the
Thumb-2 disassembly of the instruction(s) before and after (capstone, if
installed). It also prints the whole-image u16 sum the BeatStep Pro image
would need in its last two bytes after the edit (what
`arturia_led.py --repack ... --fix-image-sum` writes).

Usage:
    python -I patchcheck.py IMAGE.bin PATCH.patch [--base 0x08003000] [--out PATCHED.bin]

--out writes the patched image (with the image sum fixed) for use with
arturia_led.py --repack. Keep that file outside any repository: it is a
derived vendor image. The tool never talks to a device.
"""
import sys


def parse(path):
    edits = []
    for n, line in enumerate(open(path), 1):
        line = line.split('#', 1)[0].strip()
        if not line: continue
        a, o, w = line.split()
        o, w = bytes.fromhex(o), bytes.fromhex(w)
        if len(o) != len(w): sys.exit('line %d: old/new length differ' % n)
        edits.append((int(a, 16), o, w))
    edits.sort()
    for (a1, o1, _), (a2, _, _) in zip(edits, edits[1:]):
        if a1 + len(o1) > a2: sys.exit('overlapping edits at 0x%08x' % a2)
    return edits


def dis(md, code, addr):
    if md is None: return code.hex()
    out = ['%s %s' % (i.mnemonic, i.op_str) for i in md.disasm(code, addr)]
    return '; '.join(out) if out else '(not decodable as Thumb)'


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return
    img_path, patch_path = a[0], a[1]
    base = int(a[a.index('--base') + 1], 16) if '--base' in a else 0x08003000
    out = a[a.index('--out') + 1] if '--out' in a else None
    img = bytearray(open(img_path, 'rb').read())
    try:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
    except ImportError:
        md = None
    bad = 0
    for addr, old, new in parse(patch_path):
        off = addr - base
        if off < 0 or off + len(old) > len(img) - 2:
            print('0x%08x: outside the image or inside the image sum' % addr); bad += 1; continue
        cur = bytes(img[off:off + len(old)])
        if cur != old:
            print('0x%08x: MISMATCH image has %s, patch expects %s' % (addr, cur.hex(), old.hex())); bad += 1; continue
        # show whole instructions around the edit (align to the edit start)
        print('0x%08x  %s -> %s' % (addr, old.hex(), new.hex()))
        print('    before: %s' % dis(md, old, addr))
        print('    after:  %s' % dis(md, new, addr))
        img[off:off + len(old)] = new
    if bad:
        sys.exit('%d edit(s) failed; nothing written' % bad)
    s = (0x10000 - sum(img[:-2])) & 0xFFFF
    print('stored image sum: 0x%04x; needed after patch: 0x%04x (bytes %s at 0x%08x)'
          % (int.from_bytes(img[-2:], 'little'), s, s.to_bytes(2, 'little').hex(), base + len(img) - 2))
    if out:
        img[-2:] = s.to_bytes(2, 'little')
        open(out, 'wb').write(img); print('wrote', out)


if __name__ == '__main__':
    main()
