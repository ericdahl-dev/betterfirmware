# BeatStep Pro firmware internals (static analysis of 2.0.1.6)

Static analysis of the BeatStep Pro application image, extracted from the
official `BeatStepPro_Firmware_Update_2_0_1_6.led` with
`tools/arturia/arturia_led.py`. This is the "what is the device actually
running" map, the same kind of pass as `apc64-firmware-internals.md`, done with
small capstone scripts instead of Ghidra. Container format, checksums, the
update path and the MCC parameter map are in `arturia-beatstep-pro.md`; this doc
does not repeat them.

> No vendor firmware is committed. Supply your own `.led` from Arturia's
> downloads page or MIDI Control Center. Nothing here was sent to a device, and
> no patched image is part of this work.

Confidence marks used in every table: **C** confirmed (the code shows it
directly, or it matches the manual or MCC JSON exactly), **L** likely (strong
circumstantial evidence), **G** guess (a lead, not a finding).

## Toolchain correction: ARM Compiler (Keil MDK), not IAR

The existing write-up guessed IAR from the `SIGPVFN: Pure virtual fn called`
and `SIGRTMEM: Out of heap memory` strings. Those strings are in the **ARM C
library** too, and the startup code settles it (**C**):

- Reset (`0x0800321C`) jumps to `__main` at `0x08003130`, which calls
  `__scatterload` (`0x08003138`): `ADR r0` + `LDM.W r0,{r10,r11}` + relative
  add over a table of `{load, exec, size, handler}` entries. That is the
  ARM Compiler 5 (armcc) scatter-load sequence, not IAR's `__iar_data_init3`.
- Handlers: `__decompress1` at `0x0800316C` (ARM's LZ-style RW compression) and
  `__scatterload_zeroinit` at `0x080031C8`.
- `__rt_entry` / `main` call: `0x0802EFE0` calls `main` at `0x0800A61C`.

So C++ built with armcc, with RW data compressed in flash. Consequence for
patching: initial values of RAM globals are **not** plain bytes in flash; a
"default value" that lives in RW data needs the compressed stream rebuilt.
Constants in code (immediates, literal pools) are plain and patchable.

### Scatter-load table (`tools/arturia/armscatter.py`)

| version | table | RW (decompressed) | ZI |
|---|---|---|---|
| 2.0.1.6 | `0x08031634` | `0x08031670`-`0x080317B8` (328 B) -> `0x20000000`, 0x5E8 B | `0x200005E8`, 0xBA18 B (to `0x2000C000`) |
| 2.0.1.0 | `0x080314B4` | -> `0x20000000`, 0x5E8 B | `0x200005E8`, 0xBA18 B |
| 2.0.0.2 | `0x080304B8` | -> `0x20000000`, 0x5D0 B | `0x200005D0` |
| 1.4.0.20 | `0x0802BC90` | -> `0x20000000`, 0x49C B | `0x2000049C` |

ZI runs to the top of the 48 KB SRAM, so heap and stack sit inside it. No RTOS
was found (no PendSV context switch; PendSV `0x080052CE` and SVC are stubs):
the firmware is a bare-metal super-loop plus timer interrupts (**L**).

## Image map (2.0.1.6)

| range | content | conf |
|---|---|---|
| `0x08003000`-`0x0800312F` | vector table (76 entries, all distinct; unused IRQs point at 2-byte `bx lr`/loop stubs) | C |
| `0x08003130`-`0x080031FF` | `__main`, `__scatterload`, `__decompress1`, `__scatterload_zeroinit` | C |
| `0x08003200`-`0x08003AFF` | C library (heap, signal handlers with the `SIG*` strings at `0x080035B4`-`0x08003844`) | C |
| `0x08003AC0`-`0x08007FFF` | ST STM32F10x Standard Peripheral Library drivers (RCC, GPIO, EXTI, DMA, DAC, SPI, USART, TIM, FLASH, NVIC) and the IRQ handlers | L |
| `0x080079EC`-`0x08008000` | ST USB-FS Device Library core (`USB_Istr`, endpoint handling) | L |
| `0x08008000`-`0x0803039F` | application (C++): MIDI, SysEx, UI, sequencer engine, storage | C |
| `0x08030480`-`0x080306AF` | USB descriptors (device, config, strings) | C |
| `0x08030D44`... | small const tables (per-track pointer tables used by the swing code) | C |
| `0x08031634`-`0x080317B7` | scatter table + compressed RW init data | C |
| `0x080317B8`-`0x0803AFFD` | erased (0xFF) | C |
| `0x0803AFFE` | whole-image u16 sum | C |

Function recovery (`tools/arturia/thumbre.py`, recursive descent from the vectors,
BL targets and code pointers in data): **1,145 functions, 176,588 bytes of
decoded Thumb-2**; the 46 remaining gaps over 64 bytes are literal pools and
jump tables.

### USB (confirmed from the descriptors)

Device descriptor at `0x08030480`: `12 01 00 02 00 00 00 40 75 1C 87 02 00 01
01 02 00 01` = USB 2.0, EP0 64 bytes, **VID `0x1C75` PID `0x0287`**,
bcdDevice 1.00 (**C**; matches the MCC JSON). Config descriptor at
`0x08030492` (0x85 bytes): 2 interfaces (Audio Control + MIDI Streaming),
bus powered, 500 mA, bulk **EP `0x02` OUT and EP `0x81` IN, 64 bytes** (**C**).
The descriptor pointer/length table is in RW data at `0x200003B8` (**C**).
Callback tables at `0x2000030C` and `0x20000390` (arrays of
`EPx_IN/OUT_Callback`, unused ones pointing at the stub `0x08005098`) and the
`Device_Property` table at `0x20000364` follow the ST USB-FS Device Library
layout (**L**).

### Vector table and IRQ handlers

Real handlers (non-stub). Handler address = vector & ~1.

| vector | handler | what it does | conf |
|---|---|---|---|
| Reset | `0x0800321C` | -> `__main` -> `__scatterload` -> `main` | C |
| HardFault / NMI / MemManage / BusFault / UsageFault | `0x08004FCC` / `0x08005096` / ... | infinite loops | C |
| SysTick | `0x08005FAC` | calls `0x080097C8` (housekeeping tick: timeouts, external-clock loss check against 30000 ticks) | L |
| EXTI0 | `0x08004618` | edge input that drives the transport object (`0x20000278`) and the clock path (`0x08015C34`, `0x080159F2`); most likely the **CLOCK IN** jack | L |
| EXTI3 | `0x080049C0` | second edge input, also calls transport methods; possibly **RESET/sync** input or the footswitch-style transport | G |
| ADC1_2 | stub | pads/encoders are sampled by **DMA** (ADC1 + DMA1 ch1, set up in `0x08027A24`), not per-conversion IRQ | L |
| USB_LP_CAN_RX0 | `0x08007AE8` | -> `0x080079EC`, ST `USB_Istr` | L |
| TIM2 | `0x080060DC` | sequencer timing for SEQ1 (calls `GetEffectiveSwing` with track 0, gate/step scheduling) | L |
| TIM3 | `0x080064F4` | same for SEQ2 (track 1) | L |
| TIM4 | `0x080068EC` | same for the DRUM sequencer (track 2) | L |
| TIM1_UP | `0x08006040` | master tempo tick: TIM1's auto-reload is set by `SetTempo` | L |
| TIM7 | `0x08006E84` | periodic service: USB-MIDI receive poll (`0x08025C80`), MIDI input parse (`0x08025CE2`), USB-MIDI transmit flush (`0x0802A820`) | L |
| TIM8 BRK/UP/TRG/CC | `0x08006FA0`... | stubs; TIM8 is used as a PWM timer (`0x08027658`-`0x08027788`), likely velocity CV / LED dimming | G |
| USART1 | `0x08007494` | DIN MIDI: RXNE -> byte handler `0x0800807C`; TXE -> pops the realtime FIFO first, then the normal FIFO (`0x0803031C`) | C |
| DMA1 ch5 | `0x08003E44` | end of an SPI2 DMA transfer (LED / display refresh) | L |
| DMA2 ch1 | `0x08003E8C` | SPI3 / DMA2 transfer handling (serial flash) | L |

Peripherals used by the application: USART1 (DIN MIDI, the only UART
actually used). The "UART5 x17" count in the earlier scan is a false positive:
`0x40005000` is loaded by the ST USB library as `base + 4 x ep + 0xC00`, i.e.
the USB `EPnR` registers at `0x40005C00` (for example `0x08003C16`-`0x08003CCE`)
(**C**). Also: SPI2 + DMA1 (display/LEDs), SPI3 + DMA2
(serial flash), DAC ch1/ch2 (`0x08003D50`-`0x08003E10`, CV pitch outputs, **L**),
ADC1 + DMA1 (pads, encoders and touch strip, **L**), TIM1-4/6/7/8.

## Function inventory (identified)

Addresses are 2.0.1.6. Names are ours.

| address | name | evidence | conf |
|---|---|---|---|
| `0x0800321C` | `Reset_Handler` | vector 1 | C |
| `0x08003130` | `__main` | calls `__scatterload`, then `__rt_entry` | C |
| `0x08003138` | `__scatterload` | ADR/LDM table walk | C |
| `0x0800316C` | `__decompress1` | LZ literal/back-reference loop | C |
| `0x080031C8` | `__scatterload_zeroinit` | STM of zeros | C |
| `0x0800A61C` | `main` | called from `0x0802EFE0`; 8.3 KB; builds big objects on a 0x3340-byte stack frame, inits peripherals (GPIO `0x0800A528`, NVIC `0x0800A5D4`, ADC/DMA `0x08027A24`, SPI `0x08028674`), validates project tempo, runs the loop | C |
| `0x0800A5D4` | `NVIC_Setup` | priority group + `NVIC_SetVectorTable(0x08000000, 0x3000)` (app relocated to `0x08003000`) | C |
| `0x0800A528` | `GPIO_Setup` | RCC enable + GPIOA-E `GPIO_Init` calls | C |
| `0x08004DBC` | `GPIO_Init` (ST) | called with GPIO bases and init structs | L |
| `0x0800758C` | `USART_ITConfig` (ST) | called with `USART1`, `0x0727` (USART_IT_TXE), 1 | C |
| `0x08007494` | `USART1_IRQHandler` | vector 53; RXNE/TXE paths | C |
| `0x0800807C` | `DinMidi_RxByte` | called from the USART1 RX path; feeds the MIDI parser | L |
| `0x0800A484` | `DinMidi_Write(buf, len)` | single-byte `F8/FA/FB/FC` (and anything while a SysEx is being sent) go to the realtime FIFO `*0x20000298`; other bytes to the normal FIFO `*0x20000294` (512 bytes) if there is room; then enables TXE | C |
| `0x0802F266` | `Fifo_PushRealtime` | called by `DinMidi_Write` | L |
| `0x0802F2B2` | `Fifo_Push` | same | L |
| `0x0803031C` | `Fifo_Pop` | called by the USART1 TXE path | L |
| `0x0802A79C` | `Midi_SendShort(msg)` | length by status (`8x/9x/Ax/Bx/Ex` = 3, `Cx/Dx/F1/F3` = 2, `F2` = 3, else 1), then `DinMidi_Write`; 21 callers across the app | C |
| `0x0802A784` | `Midi_Send` (both ports) | called after building CC/note messages | L |
| `0x0802EC20` | `Midi_MsgLength(msg)` | same length table, returns length | C |
| `0x0802B2AC` | `SysEx_OutByte` | per-destination flags: bit1 -> DIN (sets the SysEx-active flag `0x20000170`), bit0 -> builds USB-MIDI packets, CIN 4 for 3 bytes, CIN 7 at `F7` | C |
| `0x0802AEA8` | `UsbMidi_QueuePacket` | called by `SysEx_OutByte` with a 4-byte USB-MIDI event | L |
| `0x0801B14A` | `MidiParser::Byte(b)` | running-status parser: data bytes collected by state at `+0xE4`, `F0` starts the SysEx sub-parser at `+0x28`, `F8`-`FF` dispatched by a TBB jump table without disturbing running status | C |
| `0x0801EB04` | `SysExParser::Byte(b)` | 35-state machine (state at `+0x3C`): `F0`, then `00 20 6B` (Arturia), device id (`+0x44` or `7F`), `42`, command byte (`+0x4A`); `7E` goes to the universal (identity) branch; commands `0B`/`0C` go to a separate state (`0x15`) | C (header), L (command meanings) |
| `0x0801EF88` | `SysExParser::Expect(ok, next, len)` | advance-or-abort helper | L |
| `0x0801EFE6` | `SysExParser::Abort(reason)` | sets error state | L |
| `0x0801AF30` | `SysEx_SendHeader` | loads `0x6B` (Arturia id) and emits the `F0 00 20 6B ...` header | L |
| `0x080087D8` | `SysEx_ParamReply` (one big switch) | 3.3 KB, called from `main`, calls `SysEx_SendHeader` 41 times and reads the settings block; changed in 2.0.1.6 | L |
| `0x080196C0` | `Settings_Dispatch` | changed in 2.0.1.6; calls `ParamIdMap` | L |
| `0x08019BA0` | `ParamIdMap(item)` | 49-case switch mapping an internal item index (`+0x10`) to an MCC `globalParamId` (`0x10`-`0x1E`, `0x30`-`0x3F`, `0x50`-`0x5D`, `0x61`/`0x63`/`0x65`/`0x67`) | L |
| `0x080216C4` / `0x08021900` / `0x080212EE` | project-parameter SysEx set path | compares `0x6B`; `0x080212EE` clamps swing through `ClampSwing` | L |
| `0x08025F78` | SysEx identity / version reply | loads `0x6B`; changed in 2.0.1.6 | G |
| `0x0800FA40` | `Midi_RealtimeIn` | external sync: `FA` start, `FB` continue, `FC` stop, `F2` song position, `F8` clock, each into the transport object | C |
| `0x08015B8C` | `Transport::SetTempo(bpm_x100)` | stores tempo at `+0x6AE` and `0x200000EE`; TIM1 ARR = 3,600,000,000 / (bpm_x100 x 48) - 1 (= 750000/BPM: 6249 at 120 BPM); derived value 4,000,000 / (period x 167) to `0x20000049` | C |
| `0x0800DA50` | `Project_ApplyParams` | tempo valid if 3000..30000 else 12000 (120.00 BPM), then swing clamp 50..75 | C |
| `0x0802BEE4` | `Ui_TempoEncoder` | coarse step rounds to whole BPM and adds 100, fine step +1 (0.01 BPM), stops at 30000 | C |
| `0x08010C98` | `Transport::TapOrMeasuredTempo` | clamps a measured tempo to 3000..30000 | L |
| `0x08025A5C` | `ExtClock_EstimateTempo` | divides by the clock-in PPQ setting (`0x20001A34+0x3E`), clamps 3000..30000 | L |
| `0x0802F0AE` | `ClampSwing(v)` | `min(max(v, 50), 75)` | C |
| `0x08012654` | `Transport::GetEffectiveSwing(track)` | project swing (`+0x242E`) + current-track swing - 50, capped at 75; exactly the rule in manual section 3.3.7.1 ("can never exceed 75") | C |
| `0x080134CC` | `Seq::SwingRandomOffset(...)` | offset = step_len x 2 x swing / 100 - step_len (swing part) + step_len x random / 100, clamped to step_len - 1 | C |
| `0x080126D0` | `Transport::IsTrackSwingOn(track)` | queried before applying swing | L |
| `0x080125C0` | `Roller::SetMode(n)` | stores mode at `+0x2444`, maps 0..8 to 0/25/50/75/100 and sends it as a CC (channel `0x20001A34+0x54`, CC number `+0x32`) | L |
| `0x0800E9B8` | `Roller::OnCC` | incoming CC value ranges (50-74, 75-99, ...) to roller modes | G |
| `0x0802E916` | `Midi_MakeCC(ch, cc, val)` | builds a CC message | L |
| `0x08015C34` | `Transport::State()` | returns byte `+0x288` (30 callers: play/stop checks) | L |
| `0x08022A50` | `SerialFlash_Read(addr, buf, len)` | command `03` + 24-bit address over SPI3 with DMA, len <= 0x400, after a busy poll | C (command shape) |
| `0x08022998` | `SerialFlash_WaitReady` | polls status bit 0 up to 1024 times | C |
| `0x08022978` | `SerialFlash_WriteEnable` | command `06` | C |
| `0x08022AE0` / `0x08022B38` | `SerialFlash_PageErase` / `SerialFlash_PageWrite` | commands `DB` and `0A`: the page-erase / page-write opcodes of the Micron (Numonyx) **M25PE** family | L (family), C (opcodes) |
| `0x080285A8` | `Spi3_DmaTransfer` | DMA2 + SPI3 | L |
| `0x08028674` | `Spi_Setup` | SPI2 + DMA1 ch5 and SPI3 + DMA2 init | L |
| `0x08027A24` | `Adc_Setup` | ADC1 scan + DMA1 ch1 | L |
| `0x08003D50`-`0x08003E10` | ST DAC driver (`DAC_Cmd`, `DAC_SetChannelxData`, ...) | DAC register access | L |
| `0x08004BA0`-`0x08004CE8` | ST FLASH driver | FLASH register access; used for global settings in internal flash | L (driver), G (use) |
| `0x080097C8` | `SysTick_Work` | timeouts incl. a 30000-tick external clock loss check at `0x0800983A`; changed in 2.0.1.6 | L |
| `0x0800FFA8` | `Assert(cond, line)` | called with a condition and a small constant before risky operations | G |

The full recovered list (1,145 entries, size and caller/callee counts) is
reproduced with `python -I tools/arturia/thumbre.py IMAGE.bin funcs`.

## Data structures

### RAM (2.0.1.6)

| address | what | conf |
|---|---|---|
| `0x200000EE` | tempo, u16, BPM x 100 (default 12000, range 3000-30000); all 25 reads are `LDRH` (unsigned) | C |
| `0x20000170` | "SysEx output in progress" flag (set by `SysEx_OutByte`, cleared on `F7`) | C |
| `0x20000294` / `0x20000298` | pointers to the DIN MIDI normal and realtime TX FIFOs | C |
| `0x20000278` | pointer to the main transport/sequencer object; fields `+0x6AE` tempo, `+0x288` state, `+0x242E` project swing, `+0x2444` roller mode | L |
| `0x200002A0` | pointer to the external-clock object (`ExtClock_*`) | L |
| `0x20001A34` | global settings block (fields used: `+0x32`, `+0x3C`, `+0x3E` clock PPQ divisor, `+0x40`, `+0x54`, `+0xA9`) | L |
| `0x2000002E` (RW init) | 16 bytes `3D 3F 00 42 44 46 00 00 3C 3E 40 41 43 45 47 48`: a pad-to-note keyboard layout (top row sharps, bottom row C4-C5) | G |
| `0x200003B8` (RW init) | USB descriptor pointer/length table | C |

The sequencer objects are large (the transport object reaches past `+0x2444`)
and live in ZI. The exact step layout (note, velocity, gate, tie per step for
64 steps x 2 sequencers, 16 drum lanes) needs one more pass from
`GetEffectiveSwing`'s caller chain into the step-read functions; it was not
completed here.

### Storage

- **Projects and patterns:** almost certainly on the external **SPI serial
  flash** on SPI3 (opcodes `03`/`06`/`DB`/`0A`, 24-bit addresses). Callers of
  `SerialFlash_Read` include `main`, `SysEx_ParamReply` and
  `Project_ApplyParams`, which fits "load project from flash" (**L**). The
  16-project layout inside that chip is not mapped.
- **Global settings:** the ST FLASH driver is present; the 20 KB above the
  application slot (`0x0803B000`-`0x0803FFFF`, never written by updates)
  remains the likely place (**G**, unchanged from the earlier write-up).
- **MCC parameter map vs firmware:** MCC's swing is project param 100 with
  `minValue 50`, `maxValue 75`, matching `ClampSwing`; tempo is project params
  109-111 (three 7-bit parts), matching a u16 of BPM x 100 (**C** for swing,
  **L** for the tempo encoding).

## Version diff (`tools/arturia/funcdiff.py`)

Functions are matched by a fingerprint that masks moving addresses.

| old -> 2.0.1.6 | same | changed | new | gone |
|---|---|---|---|---|
| 2.0.1.0 | 1,127 funcs (155 KB) | 18 funcs (22 KB) | 0 | 0 |
| 1.4.0.20 | 586 funcs (35 KB) | 200 funcs (41 KB) | 359 funcs (100 KB) | 192 |

(The tool reports `0x080087D8` as "new" against 2.0.1.0 only because its
fingerprint changed; it is the same function at the same address, 3,332 vs
3,326 bytes.)

This corrects the earlier note that version diffs "will not isolate features
cheaply": the byte diff is large because code moved, but at function level
**2.0.1.0 -> 2.0.1.6 touched only 18 functions**, all in the SysEx/settings and
housekeeping area: `main`, `SysTick_Work` (`0x080097C8`), `SysEx_ParamReply`
(`0x080087D8`), `Settings_Dispatch` (`0x080196C0`), a 5.6 KB function at
`0x0801B800`, `0x0801D488`, the SysEx reply `0x08025F78`, and operand-only
changes in `0x0801A0F0`-`0x0801A820` (a run of small parameter accessors) and the
TIM7 service routine. Drivers, USB, the MIDI parser and the sequencer timing
are byte-for-byte the same code. That fits a maintenance release fixing MCC
communication; Arturia's own 2.0.1.6 release notes were not read.

1.4.0.20 -> 2.0 is the big feature release: about 100 KB of new functions.

## Candidate first patches

The patch descriptions are in [`tools/arturia/patches/`](../../tools/arturia/patches/).
All are for **2.0.1.6 only** (stock whole-image sum `0x5FD7`); old bytes are
checked by `tools/arturia/patchcheck.py`, which refuses a mismatch. All change the
image, so **all need the whole-image sum fixed** (`arturia_led.py --repack
... --fix-image-sum`). Each one was checked in scratch to repack with 0 bad
record checksums and a correct image sum; the scratch files were deleted. None
has been flashed.

Honest note on user requests: the requests the device write-up cites
(ratchets, scale quantize, more CC encoders) are new code in the sequencer,
not byte patches. The candidates below come from the write-up's own list of
small targets (range limits, defaults, timing constants) and from limits the
manual states. Neither swing past 75% nor tempo past 300 BPM is backed by a
request cited in the write-up; treat them as first, low-risk, audible tests,
not as answers to the cited requests.

### 1. `bsp-2.0.1.6-toolchain-probe.patch` (no behavior change)

```
0x0803AFF0 ffffffff 42463031
```

Writes `BF01` into erased padding in the last page the updater programs
(`0x0803A800`-`0x0803AFFF`). Nothing reads it. Purpose: prove patch -> repack
-> image sum -> MCC update -> boot, with nothing else changed. It must be in
that page: `arturia_led.py --repack` refuses non-FF bytes in the page-select-only
range `0x08031800`-`0x0803A7FF`. New image sum `0x62EA`.
**What could go wrong:** only what can go wrong with any update (the
bootloader rejecting a file it has not seen before). **Test:** the unit boots
and behaves normally; MCC still reads it. This is step 4.5 of the existing
"safe first experiments" list.

### 2. `bsp-2.0.1.6-swing-max-80.patch` (8 one-byte edits)

```
0x0800DB4C 4b28 5028   cmp r0, #0x4b  -> cmp r0, #0x50   (Project_ApplyParams)
0x0800DB50 4b20 5020   movs r0, #0x4b -> movs r0, #0x50
0x08012688 4b2b 502b   cmp r3, #0x4b  -> cmp r3, #0x50   (GetEffectiveSwing)
0x08012690 4b20 5020   movs r0, #0x4b -> movs r0, #0x50
0x080126B2 4b2b 502b   cmp r3, #0x4b  -> cmp r3, #0x50
0x080126BA 4b20 5020   movs r0, #0x4b -> movs r0, #0x50
0x0802F0B8 4b29 5029   cmp r1, #0x4b  -> cmp r1, #0x50   (ClampSwing)
0x0802F0BC 4b20 5020   movs r0, #0x4b -> movs r0, #0x50
```

**Why it is safe:** the only consumer found, `SwingRandomOffset`
(`0x080134CC`), computes `step_len x 2 x swing / 100 - step_len`, which is
0.5 step at 75 and 0.6 step at 80, and then clamps the total delay to
`step_len - 1`, so no value can push a note past the next step. There is no
table indexed by swing. These are all the `cmp #0x4b` swing sites in the
image; `0x0800EAE8` (also `cmp #0x4b`) is a roller CC range test and is left
alone. New image sum `0x5FAF`.
**What could go wrong:** the front-panel swing encoder's own limit was not
found, so the knob may still stop at 75 (the higher value would then be
reachable only through project data or the SysEx set path). MCC will show
75 for anything higher because its JSON says `maxValue 75`. **Test:** set
project swing to 80 with MCC's param 100 path or by encoder, play a 16th-note
pattern into a DAW at 120 BPM, and measure the offbeat delay (expect 0.6 of a
step = 75 ms instead of 62.5 ms); check that 75 and below sound unchanged.

### 3. `bsp-2.0.1.6-tempo-max-320.patch` (5 MOVW re-encodings)

```
0x0800B0FC 47f23051 47f60051   movw r1, #0x7530 -> movw r1, #0x7d00   (main: project tempo check)
0x0800DB0E 47f23051 47f60051   same, Project_ApplyParams
0x08010CB2 47f23050 47f60050   movw r0 ... (tap/measured tempo clamp)
0x08025AF0 47f23052 47f60052   movw r2 ... (external clock estimate clamp)
0x0802C048 47f23051 47f60051   movw r1 ... (front-panel encoder stop)
```

Raises the tempo ceiling from 300.00 to 320.00 BPM (30000 -> 32000 in BPM x 100).
**Why it is safe:** `SetTempo` gives TIM1 a period of 750000/BPM, 2,343 at 320
(well inside 16 bits); the derived byte at `0x20000049` stays >= 1; every read
of the tempo variable is unsigned `LDRH`, and 32000 also stays below 32768 in
case a signed path exists that was not found. The encoder rounds to whole BPM
before adding 100, so it lands exactly on 32000. The 3-digit display shows
"320". **Do not** patch `0x0800983A`: that `0x7530` is a 30000-tick timeout.
New image sum `0x60B3`.
**What could go wrong:** a tempo-dependent table or a gate-length calculation
that assumes >= some minimum period was not audited; MIDI clock out at 320 BPM
is 128 Hz, fine for DIN. MCC shows its own range. **Test:** turn tempo to
the top, confirm the display stops at 320, measure MIDI clock out (should be
24 x 320 / 60 = 128 pulses/s), check gates and the CV clock out at 300+.

### Not recommended

- **Swing below 50:** `SwingRandomOffset` stores its result through `UXTH`;
  a negative swing offset wraps to a large number and is then clamped to almost
  a full step, so "negative swing" would play wrong, not early.
- **Defaults that live in RW data** (for example the pad keyboard layout at
  `0x2000002E`): they are inside the compressed init stream, so a byte edit
  means re-encoding the stream; do code-constant patches first.
- **Tempo below 30 BPM:** the TIM1 period overflows 16 bits below about 11.5
  BPM; 20 BPM would fit, but the minimum was not chased through the external
  clock code.

## Tools (in `tools/arturia/`, standard library or capstone)

- `thumbre.py` - recursive-descent Thumb-2 disassembly, function recovery,
  literal and MOVW/MOVT constant xrefs, call graph, string xrefs.
- `armscatter.py` - decode the ARM Compiler scatter-load table and
  decompress the RW init data into a RAM image.
- `funcdiff.py` - match functions between two builds; same / changed / new.
- `patchcheck.py` - check a `ADDRESS OLD NEW` patch against an image, show
  before/after disassembly and the image sum it needs.

## Open questions (need dynamic analysis or hardware)

1. Front-panel swing encoder limit (not found statically; test on the unit).
2. The serial flash part number and the 16-project layout (read the chip
   marking; map by reading MCC backups against `SerialFlash_Read` addresses).
3. Step data layout for SEQ1/SEQ2/DRUM (one more static pass from the TIM2-4
   handlers into the step-read functions; Ghidra would speed this up).
4. SysEx command meanings beyond the header (`42` + command byte): compare a
   USB-MIDI capture of MCC traffic with the state machine at `0x0801EB04`.
5. Which input EXTI0 and EXTI3 are wired to (clock in, reset, footswitch).
6. Where global settings are stored (internal flash above the app slot or the
   serial flash).
7. Whether the bootloader accepts any modified image at all: patch 1 answers
   this.

## Provenance

- Firmware: `BeatStepPro_Firmware_Update_2_0_1_6.led`, `_2_0_1_0`, `_2_0_0_2`,
  `_1_4_0_20` from `https://dl.arturia.net/products/beatstep-pro/firmware/`
  (see `arturia-beatstep-pro.md` for the full list and hashes). Images
  extracted with `tools/arturia/arturia_led.py`; analysis copies kept outside
  the repository.
- MCC 1.11.1 `Resources/BeatStepPro.json` (swing param 100 range 50-75, tempo
  params 109-111, global param ids).
- BeatStep Pro manual 2.0 (EN), sections 3.3.7.1 (swing rule, "can never
  exceed 75") and the 30-300 BPM tempo range.
- DeckBridge patch-description format: `ericdahl-dev/deckbridge`
  `tools/lc6000-firmware/README.md`.
- Disassembly with capstone 5.0.7 through the scripts above (December 2026).
  No Ghidra; nothing run on or sent to a device.
