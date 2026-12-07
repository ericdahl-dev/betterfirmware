#!/usr/bin/env python3
"""
analyze.py - bootstrap static analysis of an APC64 firmware image.

Unpacks the .rbin (via rbin.py), then for each region reports: a guessed
Cortex-M vector table (SP + reset/fault vectors), a disassembly around the
reset handler, and notable strings. This is the "where do I start" map that
feeds the Ghidra project (see ghidra_load.py).

  python3 analyze.py UpdateImage.rbin            # all regions
  python3 analyze.py UpdateImage.rbin --strings  # also dump function-name strings

The APC64 app is ARMv7-M (Cortex-M7, i.MX RT), little-endian, Thumb-2.
Needs `capstone` for the disassembly (pip install capstone); without it the
vector-table and string analysis still run.
"""
import sys
import os
import re
import struct
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rbin  # noqa: E402

try:
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
    HAVE_CS = True
except ImportError:
    HAVE_CS = False

RAM_RANGES = [(0x20000000, 0x20400000), (0x80000000, 0x80400000), (0x00000000, 0x00400000)]


def in_ram(a):
    return any(lo <= a <= hi for lo, hi in RAM_RANGES)


def vt_candidates(data, load, limit=0x4000):
    out = []
    for off in range(0, min(len(data), limit), 4):
        if off + 8 > len(data):
            break
        sp, reset = struct.unpack_from("<II", data, off)
        if in_ram(sp) and (reset & 1) and (load <= (reset & ~1) < load + len(data) + 0x400000):
            out.append((off, sp, reset))
    return out


def notable_strings(data, want_funcs=False):
    hits = []
    for m in re.finditer(rb"[\x20-\x7e]{5,}", data):
        s = m.group().decode("latin1")
        low = s.lower()
        key = any(k in low for k in (
            "apc", "akai", "adab", "midi", "usb", "version", "firmware",
            "board", "sysex", "pad", "led", "rane", ".c"))
        if key and "array_size" not in low:
            hits.append((m.start(), s))
    return hits


def analyze_region(data, load, name, dis_reset=True, strings=False):
    print(f"\n===== {name}  @0x{load:08x}  ({len(data)} bytes) =====")
    cands = vt_candidates(data, load)
    print(f"vector-table candidates: {len(cands)}")
    for off, sp, reset in cands[:4]:
        print(f"  @+0x{off:05x}  SP=0x{sp:08x}  reset=0x{reset:08x}")
    if cands:
        off, sp, reset = cands[0]
        names = ["SP", "Reset", "NMI", "HardFault", "MemManage", "BusFault",
                 "UsageFault", "-", "-", "-", "-", "SVC", "DebugMon", "-",
                 "PendSV", "SysTick"]
        print(f"best table @+0x{off:x}:")
        for i, nm in enumerate(names):
            if off + 4 * i + 4 <= len(data):
                v = struct.unpack_from("<I", data, off + 4 * i)[0]
                print(f"  {i:2} {nm:10} 0x{v:08x}")
        if dis_reset and HAVE_CS:
            roff = (reset & ~1) - load
            if 0 <= roff < len(data):
                print(f"reset @0x{reset & ~1:08x} (file +0x{roff:x}):")
                md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
                for ins in list(md.disasm(data[roff:roff + 48], reset & ~1))[:12]:
                    print(f"  0x{ins.address:08x}: {ins.mnemonic:<7} {ins.op_str}")
    if strings:
        print("notable strings:")
        seen = set()
        for off, s in notable_strings(data):
            if s not in seen:
                seen.add(s)
                print(f"  +0x{off:05x}  {s}")


def main(argv=None):
    p = argparse.ArgumentParser(description="APC64 firmware bootstrap analysis")
    p.add_argument("image")
    p.add_argument("--strings", action="store_true", help="dump notable strings")
    args = p.parse_args(argv)
    raw = open(args.image, "rb").read()
    blocks = rbin.parse(raw)
    if not HAVE_CS:
        print("(capstone not installed: skipping reset-handler disassembly)")
    for b in blocks:
        for i, r in enumerate(b["regions"]):
            seg = raw[b["file_off"] + r["data_off"]:
                      b["file_off"] + r["data_off"] + r["stored_len"]]
            analyze_region(seg, r["load_addr"],
                           f"block{b['block_index']} region{i}",
                           strings=args.strings)
    return 0


if __name__ == "__main__":
    sys.exit(main())
