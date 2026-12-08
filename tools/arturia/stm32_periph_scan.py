#!/usr/bin/env python3
"""Tally 32-bit little-endian literal words in a raw Cortex-M image that point at
STM32 peripheral space, and print family-distinguishing hints.
Usage: stm32_periph_scan.py image.bin"""
import sys, struct, collections
KNOWN = {
 # STM32F1
 0x40010800:'F1 GPIOA',0x40010C00:'F1 GPIOB',0x40011000:'F1 GPIOC',0x40011400:'F1 GPIOD',0x40011800:'F1 GPIOE',
 0x40021000:'F1 RCC',0x40022000:'F1 FLASH',0x40010000:'F1 AFIO',0x40010400:'F1 EXTI',0x40005C00:'F1 USB FS dev',
 0x40006000:'F1 USB PMA',0x40012400:'F1 ADC1',0x40012800:'F1 ADC2',0x40013800:'F1 USART1',0x40020000:'F1 DMA1 / F4 GPIOA',
 0x40020400:'F1 DMA2 / F4 GPIOB',0x40007400:'F1/F4 DAC',0x40013000:'SPI1',0x40003800:'SPI2',0x40003C00:'SPI3',
 0x40000000:'TIM2',0x40000400:'TIM3',0x40000800:'TIM4',0x40000C00:'TIM5',0x40001000:'TIM6',0x40001400:'TIM7',0x40012C00:'F1 TIM1',
 0x40004400:'USART2',0x40004800:'USART3',0x40004C00:'UART4',0x40005000:'UART5',0x40005400:'I2C1',0x40005800:'I2C2',
 0x40018000:'F1 SDIO',0xA0000000:'F1 FSMC regs',
 # STM32F4 / F2
 0x40023800:'F2/F4 RCC',0x40023C00:'F2/F4 FLASH',0x40020800:'F4 GPIOC',0x40026000:'F4 DMA1',0x40026400:'F4 DMA2',
 0x50000000:'F2/F4 USB OTG FS',0x40040000:'F4 USB OTG HS',0x40012000:'F4 ADC1',0x40011000:'F1 GPIOC / F4 USART1',
 # F0/F3/L4 style
 0x48000000:'F0/F3/L4 GPIOA',0x48000400:'F0/F3/L4 GPIOB',
 # core
 0xE000ED00:'SCB',0xE000E100:'NVIC',0xE000E010:'SysTick',0x1FFFF7E8:'F1 UID',0x1FFF7A10:'F4 UID',0x1FFFF7E0:'F1 flash size reg',0x1FFF7A22:'F4 flash size reg',
}
d = open(sys.argv[1],'rb').read()
c = collections.Counter()
for i in range(0, len(d)-3, 4):
    w = struct.unpack_from('<I', d, i)[0]
    if 0x40000000 <= w < 0x60000000 or 0xE0000000 <= w < 0xE0100000 or 0x1FFF0000 <= w < 0x20000000 or 0xA0000000<=w<0xA0001000:
        c[w & ~0x3FF if w < 0xE0000000 else w & ~0xF] += 1
print('known STM32/core bases referenced as literals (Thumb opcode pairs make unknown 0x4xxxxxxx words noisy, so only known bases are listed):')
for w, n in sorted(c.items()):
    if w in KNOWN: print('0x%08x x%-4d %s' % (w, n, KNOWN[w]))
