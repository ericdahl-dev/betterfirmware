#!/usr/bin/env python3
"""Raw 32-bit word scan: tally values that fall in Cortex-M peripheral/core
ranges, grouped by 4KB page base. Robust inventory regardless of how the base
is loaded. Usage: wordscan.py <bin> [<bin> ...]"""
import sys, struct

# i.MX RT family-fingerprint + common peripheral bases (best-effort labels)
KNOWN = {
    0x400FC000: "CCM (RT105x/106x)", 0x400D8000: "CCM_ANALOG/PMU (RT106x)",
    0x400D4000: "XTALOSC/ANADIG", 0x401F8000: "IOMUXC",
    0x400AC000: "ANADIG(RT101x)", 0x400FC000b: "CCM",
    0x401B8000: "GPIO1", 0x401BC000: "GPIO2", 0x401C0000: "GPIO3",
    0x401C4000: "GPIO4", 0x400C0000: "GPIO5",
    0x40184000: "LPUART1", 0x40188000: "LPUART2", 0x4018C000: "LPUART3",
    0x403A0000: "LPI2C1", 0x403A4000: "LPI2C2",
    0x40394000: "LPSPI1", 0x40398000: "LPSPI2", 0x4039C000: "LPSPI3",
    0x401AC000: "FLEXIO1", 0x401B0000: "FLEXIO2",
    0x402B8000: "eLCDIF (parallel LCD)", 0x402A8000: "FlexSPI",
    0x402E0000: "USB1 (OTG1)",
    0x40400000: "ADC1", 0x40404000: "ADC2",
    0x401E0000: "FlexPWM1", 0x401E4000: "FlexPWM2", 0x401E8000: "FlexPWM3",
    0x401EC000: "FlexPWM4", 0x401F0000: "XBARA1/ENC",
    0x40020000: "eDMA", 0x400E4000: "GPT1", 0x400E8000: "GPT2",
    0x40034000: "SNVS_HP", 0x40038000: "SNVS_LP",
    0xE000E000: "SCS(NVIC/SysTick)", 0xE000ED00: "SCB", 0xE0001000: "DWT",
}


def rng(a):
    if 0xE0000000 <= a <= 0xE00FFFFF:
        return "CORE"
    if 0x40000000 <= a <= 0x437FFFFF:
        return "PERIPH"
    return None


tally = {}
for path in sys.argv[1:]:
    d = open(path, "rb").read()
    for o in range(0, len(d) - 3, 4):
        v = struct.unpack_from("<I", d, o)[0]
        if rng(v):
            page = v & ~0x0FFF
            tally[page] = tally.get(page, 0) + 1

print("peripheral/core page bases by reference count (>=3):\n")
for base, cnt in sorted(tally.items(), key=lambda kv: -kv[1]):
    if cnt < 3:
        continue
    print(f"  0x{base:08x}  x{cnt:<4} {KNOWN.get(base, '')}")
