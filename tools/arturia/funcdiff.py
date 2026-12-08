#!/usr/bin/env python3
"""funcdiff.py - match functions between two builds of the same Cortex-M
firmware and report which are unchanged, changed or new.

Each function recovered by thumbre.py is fingerprinted by its instruction
mnemonics plus operands, with addresses that move between builds (branch and
call targets, PC-relative literal offsets and literal values that point into
flash) masked out. Exact fingerprint matches are "same"; the rest are paired
by a looser key (mnemonic sequence only, then size and call-graph shape) and
reported as "changed"; leftovers are "new" or "gone".

Usage:
    python -I funcdiff.py OLD.bin NEW.bin [--base 0x08003000] [--map]

--map prints one line per NEW function: new_addr old_addr status size.
Without it, a summary plus the changed and new functions is printed.
Requires capstone and thumbre.py (same directory). Read-only.
"""
import sys, os, re, hashlib
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thumbre import Image

HEXADDR = re.compile(r'#?0x0?8[0-9a-f]{6}')


def fingerprints(img):
    strict, loose = {}, {}
    for s, f in img.funcs.items():
        a, b = [], []
        for k in sorted(f.insns):
            i = f.insns[k]
            ops = i.op_str
            if i.mnemonic.startswith(('b', 'cb')) and not i.mnemonic.startswith(('bic', 'bfi', 'bfc')):
                ops = ''  # branch targets move
            if '[pc' in ops: ops = re.sub(r'\[pc, #-?0x[0-9a-f]+\]', '[pc]', ops)
            if i.mnemonic in ('adr',): ops = ops.split(',')[0]
            ops = HEXADDR.sub('ADDR', ops)
            v = f.consts.get(k)
            lit = '' if v is None or img.base <= (v & ~1) < img.limit else '%x' % v
            a.append(i.mnemonic + ' ' + ops + ' ' + lit)
            b.append(i.mnemonic)
        strict[s] = hashlib.sha1('\n'.join(a).encode()).hexdigest()
        loose[s] = hashlib.sha1(' '.join(b).encode()).hexdigest()
    return strict, loose


def match(old, new):
    so, lo = fingerprints(old); sn, ln = fingerprints(new)
    res = {}
    inv = defaultdict(list)
    for s, h in so.items(): inv[h].append(s)
    used = set()
    for s, h in sn.items():
        c = [x for x in inv.get(h, []) if x not in used]
        if len(c) == 1:  # unique strict match
            res[s] = (c[0], 'same'); used.add(c[0])
    for s, h in sn.items():
        if s in res: continue
        c = [x for x in inv.get(h, []) if x not in used]
        if c: res[s] = (c[0], 'same'); used.add(c[0])
    invl = defaultdict(list)
    for s, h in lo.items():
        if s not in used: invl[h].append(s)
    for s, h in ln.items():
        if s in res: continue
        c = [x for x in invl.get(h, []) if x not in used]
        if c: res[s] = (c[0], 'changed-operands'); used.add(c[0])
    # propagate through call graph: an unmatched callee of matched pair at same call index
    changed = True
    while changed:
        changed = False
        for s, (o, st) in list(res.items()):
            nf, of = new.funcs[s], old.funcs[o]
            nc = [new.funcs[s].insns[k].operands[0].imm for k in sorted(nf.insns) if nf.insns[k].mnemonic == 'bl']
            oc = [old.funcs[o].insns[k].operands[0].imm for k in sorted(of.insns) if of.insns[k].mnemonic == 'bl']
            if len(nc) != len(oc): continue
            for x, y in zip(nc, oc):
                if x in new.funcs and x not in res and y in old.funcs and y not in used:
                    res[x] = (y, 'changed'); used.add(y); changed = True
    return res, used


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'): print(__doc__); return
    base = 0x08003000
    if '--base' in a: base = int(a[a.index('--base') + 1], 16)
    old = Image(a[0], base); old.analyze()
    new = Image(a[1], base); new.analyze()
    res, used = match(old, new)
    if '--map' in a:
        for s in sorted(new.funcs):
            o, st = res.get(s, (None, 'new'))
            print('%08x %s %-16s %d' % (s, '%08x' % o if o else '--------', st, new.funcs[s].end - s))
        return
    cnt = defaultdict(int); byt = defaultdict(int)
    for s in new.funcs:
        st = res.get(s, (None, 'new'))[1]; cnt[st] += 1; byt[st] += new.funcs[s].end - s
    print('old %d funcs, new %d funcs' % (len(old.funcs), len(new.funcs)))
    for k in cnt: print('  %-17s %5d funcs %7d bytes' % (k, cnt[k], byt[k]))
    print('  gone (old only)   %5d funcs' % (len(old.funcs) - len(used)))


if __name__ == '__main__':
    main()
