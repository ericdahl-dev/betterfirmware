#!/usr/bin/env python3
"""thumbre.py - small capstone-based static analysis helper for raw Cortex-M
(Thumb-2) flash images, such as the Arturia BeatStep Pro application image
extracted by tools/arturia/arturia_led.py.

It does recursive-descent disassembly from the vector table plus every BL/B.W
target and code pointer found in data, recovers function boundaries, resolves
PC-relative literal loads (and MOVW/MOVT pairs), and builds a call graph and a
cross-reference index for constants (peripheral registers, RAM globals, flash
tables).

Usage (library):
    from thumbre import Image
    img = Image('image.bin', base=0x08003000)
    img.analyze()
    img.funcs            # {start: Func}
    img.xref_const(0x40013800)   # [(insn_addr, func_start)]

Usage (CLI):
    python -I thumbre.py IMAGE.bin [--base 0x08003000] funcs        # list functions
    python -I thumbre.py IMAGE.bin dis 0x0800321c [count]           # disassemble a function / range
    python -I thumbre.py IMAGE.bin xref 0x40005c00 [0x40005fff]     # code referencing a constant range
    python -I thumbre.py IMAGE.bin callers 0x08004000               # callers of a function
    python -I thumbre.py IMAGE.bin callees 0x08004000
    python -I thumbre.py IMAGE.bin strings [minlen]                 # ASCII strings with code xrefs

Requires capstone (pip install capstone). Reads the image read-only; never
writes or sends anything.
"""
import struct, sys, bisect, re
from collections import defaultdict

try:
    import capstone
    from capstone import arm as carm
except ImportError:  # pragma: no cover
    sys.exit('needs capstone')


class Func:
    __slots__ = ('start', 'end', 'insns', 'callees', 'callers', 'consts', 'blocks', 'name')

    def __init__(self, start):
        self.start = start; self.end = start; self.insns = {}
        self.callees = set(); self.callers = set(); self.consts = {}
        self.blocks = set(); self.name = None


class Image:
    def __init__(self, path, base=0x08003000, end=None):
        self.data = open(path, 'rb').read()
        self.base = base
        self.limit = base + len(self.data)
        # end of code+data actually used (first run of 0xFF to the end)
        d = self.data[:-2].rstrip(b'\xff')  # last 2 bytes: whole-image sum
        self.used_end = base + len(d) if end is None else end
        self.md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
        self.md.detail = True
        self.cache = {}
        self.funcs = {}
        self.code = {}           # insn addr -> func start
        self.const_xref = defaultdict(list)  # value -> [(insn addr, func)]
        self.data_words = set()  # literal pool addresses
        self.code_ptrs = {}      # addr of word -> target (code pointers in data)

    # ---- raw access
    def u8(self, a): return self.data[a - self.base]
    def u16(self, a): return struct.unpack_from('<H', self.data, a - self.base)[0]
    def u32(self, a): return struct.unpack_from('<I', self.data, a - self.base)[0]
    def inimg(self, a): return self.base <= a < self.used_end
    def bytes(self, a, n): return self.data[a - self.base:a - self.base + n]

    def insn(self, a):
        if a in self.cache: return self.cache[a]
        if not self.inimg(a): return None
        off = a - self.base
        r = None
        for i in self.md.disasm(self.data[off:off + 4], a, 1):
            r = i
        self.cache[a] = r
        return r

    # ---- literal resolution
    def lit(self, i):
        """If insn is LDR rX,[pc,#imm] return (pool_addr, value)."""
        if i.id != carm.ARM_INS_LDR or len(i.operands) < 2: return None
        m = i.operands[1]
        if m.type != carm.ARM_OP_MEM or m.mem.base != carm.ARM_REG_PC: return None
        pa = ((i.address + 4) & ~3) + m.mem.disp
        if not self.inimg(pa): return None
        return pa, self.u32(pa)

    def adr(self, i):
        if i.id == carm.ARM_INS_ADR or (i.id == carm.ARM_INS_ADD and len(i.operands) == 3 and i.operands[1].type == carm.ARM_OP_REG and i.operands[1].reg == carm.ARM_REG_PC):
            imm = i.operands[-1].imm
            return ((i.address + 4) & ~3) + imm
        return None

    # ---- recursive descent of one function
    def _jumptable(self, i, f, work):
        """Handle TBB/TBH: entries follow the instruction."""
        if i.id not in (carm.ARM_INS_TBB, carm.ARM_INS_TBH): return False
        m = i.operands[0].mem
        if m.base != carm.ARM_REG_PC: return False
        tb = i.address + 4
        # bound: look back for CMP rX,#n ; BHI
        n = None
        for back in range(2, 14, 2):
            j = self.insn(i.address - back)
            if j and j.id == carm.ARM_INS_CMP and j.operands[1].type == carm.ARM_OP_IMM:
                n = j.operands[1].imm + 1; break
        if n is None or n > 256: n = 16
        step = 1 if i.id == carm.ARM_INS_TBB else 2
        for k in range(n):
            a = tb + k * step
            if not self.inimg(a + step - 1): break
            e = self.u8(a) if step == 1 else self.u16(a)
            t = tb + 2 * e
            work.append(t); f.blocks.add(t)
        tblend = tb + n * step
        for a in range(tb, tblend): self.data_words.add(a)
        return True

    def disfunc(self, start):
        f = self.funcs.get(start) or Func(start)
        self.funcs[start] = f
        work = [start]; seen = set()
        while work:
            a = work.pop()
            while True:
                if a in seen or not self.inimg(a): break
                if a in self.code and self.code[a] != start and a in self.funcs: break
                i = self.insn(a)
                if i is None: break
                seen.add(a); f.insns[a] = i; self.code[a] = start
                nxt = a + i.size
                mn = i.id
                l = self.lit(i)
                if l:
                    pa, v = l
                    f.consts[a] = v; self.data_words.add(pa); self.data_words.add(pa + 2)
                    self.const_xref[v].append((a, start))
                ad = self.adr(i)
                if ad is not None:
                    f.consts[a] = ad; self.const_xref[ad].append((a, start))
                if mn in (carm.ARM_INS_MOVT,):
                    # combine with previous movw on the same reg
                    for back in range(2, 24, 2):
                        j = f.insns.get(a - back) or self.insn(a - back)
                        if j and j.id == carm.ARM_INS_MOVW and j.operands[0].reg == i.operands[0].reg:
                            v = (i.operands[1].imm << 16) | (j.operands[1].imm & 0xFFFF)
                            f.consts[a] = v; self.const_xref[v].append((a, start)); break
                if mn == carm.ARM_INS_BL:
                    t = i.operands[0].imm
                    f.callees.add(t)
                    a = nxt; continue
                if mn == carm.ARM_INS_BLX:
                    a = nxt; continue
                if self._jumptable(i, f, work): break
                if mn in (carm.ARM_INS_CBZ, carm.ARM_INS_CBNZ):
                    work.append(i.operands[1].imm); a = nxt; continue
                if mn == carm.ARM_INS_B:
                    t = i.operands[0].imm
                    cond = i.cc not in (carm.ARM_CC_AL, carm.ARM_CC_INVALID)
                    # IT block conditional b
                    if cond:
                        work.append(t); a = nxt; continue
                    # unconditional: tail call if target is a known func far away
                    if t in self.funcs and t != start:
                        f.callees.add(t); break
                    work.append(t); break
                if mn == carm.ARM_INS_BX:
                    break
                if mn == carm.ARM_INS_POP and any(op.reg == carm.ARM_REG_PC for op in i.operands):
                    if not self._in_it(a): break
                if mn == carm.ARM_INS_LDR and i.operands[0].reg == carm.ARM_REG_PC:
                    break
                if mn in (carm.ARM_INS_MOV,) and i.operands[0].reg == carm.ARM_REG_PC:
                    break
                if mn == carm.ARM_INS_UDF: break
                a = nxt
        if f.insns:
            last = max(f.insns); f.end = last + f.insns[last].size
        return f

    def _in_it(self, a):
        for back in range(2, 10, 2):
            j = self.cache.get(a - back)
            if j is not None and j.mnemonic.startswith('it'):
                n = len(j.mnemonic) - 1  # it, itt, ite...
                return True
        return False

    def analyze(self, extra=()):
        entries = set()
        # vector table
        nvec = 0
        for k in range(1, 128):
            v = self.u32(self.base + 4 * k)
            if v == 0: continue
            if not (v & 1 and self.inimg(v & ~1)): break
            entries.add(v & ~1); nvec = k
        self.nvec = nvec + 1
        self.vectors = {k: self.u32(self.base + 4 * k) for k in range(self.nvec)}
        entries |= set(extra)
        done = set()
        rounds = 0
        while True:
            rounds += 1
            todo = sorted(entries - done)
            if not todo: break
            for e in todo:
                done.add(e)
                if e in self.code and e not in self.funcs:
                    # mid-function target; still register as func
                    pass
                f = self.disfunc(e)
                for c in f.callees:
                    if self.inimg(c): entries.add(c)
            if not (entries - done):
                # scan literal values / data words for code pointers
                for v in list(self.const_xref):
                    if v & 1 and self.inimg(v & ~1) and (v & ~1) not in done:
                        t = v & ~1
                        i = self.insn(t)
                        if i is not None: entries.add(t)
                # scan data region for aligned code pointers (vtables, callback tables)
                for off in range(0, self.used_end - self.base - 3, 4):
                    a = self.base + off
                    if a in self.code: continue
                    v = self.u32(a)
                    if v & 1 and self.base + 0x130 <= (v & ~1) < self.used_end:
                        t = v & ~1
                        i = self.insn(t)
                        if i is not None and (i.id in (carm.ARM_INS_PUSH,) or t in self.funcs or (i.id == carm.ARM_INS_STMDB)):
                            self.code_ptrs[a] = t
                            if t not in done: entries.add(t)
        # callers
        for s, f in self.funcs.items():
            for c in f.callees:
                if c in self.funcs: self.funcs[c].callers.add(s)
        self.starts = sorted(self.funcs)
        # fix end: clamp function end to next function start
        for k, s in enumerate(self.starts):
            f = self.funcs[s]
            nx = self.starts[k + 1] if k + 1 < len(self.starts) else self.used_end
            f.end = min(f.end, nx) if f.end > s else s

    def func_of(self, a):
        if a in self.code: return self.code[a]
        k = bisect.bisect_right(self.starts, a) - 1
        return self.starts[k] if k >= 0 else None

    def xref_const(self, lo, hi=None):
        hi = lo if hi is None else hi
        out = []
        for v, l in self.const_xref.items():
            if lo <= v <= hi: out += [(a, f, v) for a, f in l]
        return sorted(out)

    def strings(self, minlen=4):
        out = []
        for m in re.finditer(rb'[\x20-\x7e]{%d,}\x00' % minlen, self.data):
            out.append((self.base + m.start(), m.group()[:-1].decode()))
        return out

    def dis(self, a, n=None, end=None):
        lines = []
        f = self.funcs.get(a)
        if f and n is None and end is None:
            for k in sorted(f.insns):
                lines.append(self.fmt(f.insns[k], f))
            return lines
        off = a - self.base
        cnt = 0
        stop = end or (a + 4 * (n or 40))
        for i in self.md.disasm(self.data[off:stop - self.base], a):
            lines.append(self.fmt(i, f)); cnt += 1
            if n and cnt >= n: break
        return lines

    def fmt(self, i, f=None):
        s = '%08x: %-10s %-8s %s' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str)
        l = self.lit(i)
        if l: s += '   ; =0x%08x' % l[1]
        if f and i.address in f.consts and not l: s += '   ; =0x%08x' % f.consts[i.address]
        if i.id == carm.ARM_INS_BL:
            t = i.operands[0].imm
            s += '   ; -> %s' % self.label(t)
        return s

    names = {}

    def label(self, a):
        return self.names.get(a, 'sub_%08x' % a)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__); return
    path = args.pop(0)
    base = 0x08003000
    if args and args[0] == '--base':
        args.pop(0); base = int(args.pop(0), 16)
    img = Image(path, base)
    img.analyze()
    cmd = args.pop(0) if args else 'funcs'
    if cmd == 'funcs':
        for s in img.starts:
            f = img.funcs[s]
            print('%08x %6d  in %3d out %3d' % (s, f.end - s, len(f.callers), len(f.callees)))
        print('# %d functions' % len(img.funcs), file=sys.stderr)
    elif cmd == 'dis':
        a = int(args[0], 16)
        n = int(args[1]) if len(args) > 1 else None
        print('\n'.join(img.dis(a, n)))
    elif cmd == 'xref':
        lo = int(args[0], 16); hi = int(args[1], 16) if len(args) > 1 else lo
        for a, f, v in img.xref_const(lo, hi):
            print('%08x in %08x  0x%08x' % (a, f, v))
    elif cmd == 'callers':
        a = int(args[0], 16)
        for c in sorted(img.funcs[a].callers): print('%08x' % c)
    elif cmd == 'callees':
        a = int(args[0], 16)
        for c in sorted(img.funcs[a].callees): print('%08x' % c)
    elif cmd == 'strings':
        ml = int(args[0]) if args else 4
        for a, s in img.strings(ml):
            x = img.xref_const(a)
            print('%08x %-40r %s' % (a, s, ' '.join('%08x' % f for _, f, _ in x)))


if __name__ == '__main__':
    main()
