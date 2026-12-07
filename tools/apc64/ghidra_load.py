# APC64 firmware loader for Ghidra (Jython GhidraScript).
#
# Builds the full APC64 memory map in one program so cross-region references
# (the app vector table at 0x60095000 points into the code at 0x6009e4a0)
# resolve. Loads the region .bin files produced by:
#
#     python3 rbin.py unpack UpdateImage.rbin regions/
#
# Usage:
#   1. In Ghidra: File > New Project, then File > New Program with language
#      "ARM:LE:32:Cortex" (ARM Cortex little-endian).  (Or import any one region
#      file with that language to create the program, then delete its block.)
#   2. Window > Script Manager > Run this script.  It asks for the `regions/`
#      directory, creates an initialized block per region at its load address,
#      marks the app reset vector as an entry point, and disassembles it.
#
# The region filenames carry the load address (region0_0x6007d000.bin), which
# is how this script places each block. Device memory (DTCM/OCRAM at
# 0x20000000, peripherals at 0x40000000) is left uncreated; add RAM blocks
# yourself if you want data references to resolve.
#
# @category APC64
import os
import re
import struct
from java.io import FileInputStream

RESET_VECTOR_OFFSET = 4  # word 1 of a Cortex-M vector table


def run():
    regions_dir = askDirectory("APC64 regions directory", "Choose").getPath()
    mem = currentProgram.getMemory()
    space = currentProgram.getAddressFactory().getDefaultAddressSpace()
    files = []
    for fn in sorted(os.listdir(regions_dir)):
        m = re.search(r"0x([0-9a-fA-F]{8})\.bin$", fn)
        if m:
            files.append((int(m.group(1), 16), os.path.join(regions_dir, fn), fn))
    if not files:
        print("no region*_0x........bin files found in %s" % regions_dir)
        return

    first_vt_load = None
    for load, path, fn in files:
        size = os.path.getsize(path)
        addr = space.getAddress(load)
        name = "region_%08x" % load
        fis = FileInputStream(path)
        try:
            mem.createInitializedBlock(name, addr, fis, size, monitor, False)
            print("block %s @ 0x%08x  %d bytes" % (name, load, size))
        finally:
            fis.close()
        if first_vt_load is None:
            first_vt_load = (load, path)

    # The smallest-address region that starts with a RAM SP word is the vector
    # table; mark its reset handler as an entry and disassemble.
    for load, path, fn in files:
        with open(path, "rb") as f:
            head = f.read(8)
        if len(head) == 8:
            sp, reset = struct.unpack("<II", head)
            if 0x20000000 <= sp <= 0x20400000 and (reset & 1):
                tgt = space.getAddress(reset & ~1)
                createLabel(tgt, "app_reset", True)
                addEntryPoint(tgt)
                disassemble(tgt)
                print("app reset @ 0x%08x (from VT at 0x%08x) -> entry + disassembled"
                      % (reset & ~1, load))
                break
    print("done. Run Analysis > Auto Analyze next.")


run()
