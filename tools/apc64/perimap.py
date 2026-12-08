#!/usr/bin/env python3
"""Inventory peripheral base addresses a Cortex-M Thumb image references.
Collects LDR-literal constants and MOVW/MOVT-built addresses, tallies those in
peripheral ranges, and labels known i.MX RT bases.
Usage: perimap.py <region.bin> <load_hex>"""
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

path, load = sys.argv[1], int(sys.argv[2], 16)
data = open(path, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True

# Known i.MX RT1xxx peripheral bases (labelled ranges). base -> name
KNOWN = {
    0x400FC000: "CCM", 0x400D8000: "CCM_ANALOG/PMU", 0x401F8000: "IOMUXC",
    0x400A8000: "USB_ANALOG",
    0x401B8000: "GPIO1", 0x401BC000: "GPIO2", 0x401C0000: "GPIO3",
    0x401C4000: "GPIO4", 0x400C0000: "GPIO5",
    0x42000000: "GPIO6-9(RT1170)",
    0x40184000: "LPUART1", 0x40188000: "LPUART2", 0x4018C000: "LPUART3",
    0x40190000: "LPUART4", 0x40194000: "LPUART5", 0x40198000: "LPUART6",
    0x403A0000: "LPI2C1", 0x403A4000: "LPI2C2", 0x403A8000: "LPI2C3",
    0x403AC000: "LPI2C4",
    0x40394000: "LPSPI1", 0x40398000: "LPSPI2", 0x4039C000: "LPSPI3",
    0x403A0000b: "LPSPI4",
    0x401AC000: "FLEXIO1", 0x401B0000: "FLEXIO2", 0x42020000: "FLEXIO3",
    0x402B8000: "eLCDIF(LCD)", 0x402A8000: "FlexSPI1", 0x402A4000: "FlexSPI2",
    0x402E0000: "USB1", 0x402E0200: "USB2",
    0x40400000: "ADC1", 0x40404000: "ADC2", 0x400E8000: "ADC1(RT101x)",
    0x401E0000: "PWM1/FlexPWM1", 0x401E4000: "PWM2", 0x401E8000: "PWM3",
    0x403E0000: "FlexPWM(alt)",
    0x40020000: "DMA0/eDMA", 0x400E4000: "GPT1", 0x400E8000b: "GPT2",
    0x40080000: "AOI", 0x402C0000: "CSI(camera)",
    0x40034000: "SNVS", 0x400A4000: "DCDC",
    0xE000E000: "SCS/NVIC/SysTick", 0xE000ED00: "SCB",
}


def rng(a):
    if 0xE0000000 <= a <= 0xE00FFFFF:
        return "CORE(SCB/NVIC)"
    if 0x40000000 <= a <= 0x437FFFFF:
        return "PERIPH"
    return None


tally = {}
movw = {}
for ins in md.disasm(data, load):
    m = ins.mnemonic
    try:
        if m == "ldr" and len(ins.operands) == 2 and "pc" in ins.op_str:
            # literal pool load
            imm = ins.operands[1].mem.disp
            base = (ins.address + 4) & ~3
            off = base + imm - load
            if 0 <= off + 4 <= len(data):
                val = struct.unpack_from("<I", data, off)[0]
                if rng(val):
                    tally[val & ~0x0FFF] = tally.get(val & ~0x0FFF, 0) + 1
        elif m == "movw" and len(ins.operands) == 2:
            movw[ins.operands[0].reg] = ins.operands[1].imm
        elif m == "movt" and len(ins.operands) == 2:
            r = ins.operands[0].reg
            lo = movw.get(r)
            if lo is not None:
                val = (ins.operands[1].imm << 16) | lo
                if rng(val):
                    tally[val & ~0x0FFF] = tally.get(val & ~0x0FFF, 0) + 1
    except Exception:
        pass

print(f"{path} @0x{load:08x}: peripheral/core base references (page-aligned), by count\n")
for base, cnt in sorted(tally.items(), key=lambda kv: -kv[1]):
    label = KNOWN.get(base, KNOWN.get(base, ""))
    print(f"  0x{base:08x}  x{cnt:<4} {label}")
