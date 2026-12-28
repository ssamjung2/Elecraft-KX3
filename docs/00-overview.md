# Overview & architecture

> **Status:** Static analysis of firmware `fmcu0302.hex` (control MCU, v03.02) and
> `fdsp0152.hex` (DSP, v01.52), cross-checked against the KX3 schematic (Dec 2012) and
> the K3S/K3/KX3/KX2 Programmer's Reference. Not verified on hardware.

The KX3 is a software-defined, direct-conversion HF/6 m transceiver. Where the PX3
panadapter is one microcontroller driving a screen, the KX3 splits its work across **two
processors** with very different jobs — and very different accessibility to analysis.

## At a glance

```mermaid
flowchart LR
    subgraph Front[Operator / host]
        FP[Front panel:<br/>knobs, keys, VFO]
        PC[PC / PX3<br/>CAT serial]
    end
    subgraph MCU[PIC18F87K22 — control MCU · fmcu0302.hex]
        PARSE[CAT command parser]
        MENU[Menu system +<br/>MENU label table]
        KEYER[Keyer / Morse table]
        STATE[Radio state,<br/>settings in EEPROM]
    end
    subgraph DSP[ADSP-21479 SHARC — DSP · fdsp0152.hex]
        IQ[I/Q sampling]
        FILT[Filtering / demod /<br/>AGC / NR]
    end
    FP --> MENU
    PC --> PARSE
    PARSE --> STATE
    MENU --> STATE
    STATE <-->|control link| DSP
    IQ --> FILT
    FILT -->|audio| OUT[Speaker / line / data]
```

## The two processors

| | Control MCU | DSP |
| --- | --- | --- |
| **Part** | Microchip PIC18F87K22 | Analog Devices ADSP-21479 (SHARC) |
| **Class** | 8-bit, banked, Harvard | 32-bit floating-point DSP |
| **Firmware** | `fmcu0302.hex` (v03.02) | `fdsp0152.hex` (v01.52) |
| **Owns** | Front panel, menu, CAT parser, keyer, settings | I/Q, filtering, demodulation, AGC, noise reduction |
| **Analysis state** | **Substantially mapped** — 1,572 functions | **Barely opened** — no mainstream disassembler |

The division is the key orientation fact: **the MCU is the operator's radio, the DSP is
the radio's radio.** Anything the user *touches* — a menu entry, a CAT command, the keyer
— lives in the PIC18 image and is readable. Anything in the *signal path* — the actual
receive/transmit DSP — lives in the SHARC image and is, for now, opaque. Knowing which
processor owns a feature saves a lot of fruitless searching.

## Control MCU (PIC18F87K22)

- **Core.** 8-bit PIC18, Harvard, with the usual PIC18 wrinkles that shape the analysis:
  data memory is **banked** (selected by the `BSR` register) and much of it is reached
  **FSR-indirect** (computed pointers), while program-memory constant tables are read
  **byte-by-byte through `TBLPTR`**. The practical consequence: the decompiler records
  **no absolute cross-references** to computed data addresses or to flash-table bases, so
  tables have to be found by their *contents* (readable strings) rather than by xref.
- **Disassembler target.** The PIC18 instruction set — in Ghidra terms the
  `PIC-18:LE:24:PIC-18` processor.
- **Entry points.** Reset vector `GOTO 0x324`; the high-priority interrupt handler
  `GOTO 0x820`.
- **Flash.** 128 KB. 1,572 functions were recovered after auto-analysis plus a link-sweep
  pass; the rich constant region (`0x1D4xx`–`0x1F2xx`) holds the menu, command, Morse,
  and status tables documented in the [command & menu map](01-command-and-menu-map.md).

## DSP (ADSP-21479 SHARC)

The DSP image (`fdsp0152.hex`) is a 32-bit floating-point SHARC program. There is **no
mainstream disassembler** for the ADSP-2147x SHARC instruction set — Analog Devices'
CrossCore / VisualDSP++ toolchain is effectively the only option, and it is a development
environment rather than a reverse-engineering tool. As a result this half of the radio is
documented only at the level of "here is the image and what it must be doing." See
[DSP & open questions](02-dsp-and-open-questions.md).

## Hardware building blocks

From the KX3 schematic, the main ICs and their roles — a functional summary (not a reproduction
of the schematic), included because the hardware explains a lot of the firmware:

| Part | Role |
| --- | --- |
| **PIC18F87K22** | 8-bit control MCU — front panel, menu, CAT, keyer |
| **ADSP-21479 (SHARC)** | 32-bit floating-point DSP — the signal chain |
| **TLV320AIC3105** | stereo audio codec (ADC + DAC) — links analog audio / baseband to the DSP |
| **PCM1803 / PCM1773** | stereo ADC / DAC (additional audio conversion) |
| **24LC16** | I2C config EEPROM (2 KB) |
| **25LC512** | SPI EEPROM (64 KB) |
| **M25PX16** | SPI NOR flash (2 MB) — the DSP boot image |
| **MCP23xxx** | I2C GPIO expander |
| **MCP4661** | I2C dual digital pot + EEPROM |
| **MCP120** | reset / voltage supervisor |
| **LT1965 / LT6230 / LM20** | LDO regulator / low-noise op-amp / temperature sensor |
| **FST3253, FST3257, 74CBT3257** | analog switches — signal-path muxing |

Two things worth carrying into the firmware reading: the SHARC boots from the **M25PX16** flash
(which the MCU can reprogram — see [stored settings](03-stored-settings.md)), and the two extra
I2C peripherals (MCP23xxx, MCP4661) share the bus with the 24LC16 config EEPROM, which is why
the [I2C driver](01-command-and-menu-map.md) addresses more than one device.

## Firmware images

| Image | Processor | Version | Role |
| --- | --- | --- | --- |
| `fmcu0302.hex` | PIC18F87K22 | 03.02 | Control MCU — front panel, menu, CAT, keyer |
| `fdsp0152.hex` | ADSP-21479 | 01.52 | DSP — the signal chain |

Both are standard Intel HEX. The decoded flat images used by the disassembler are
`reverse-engineering/fmcu.bin` and `fdsp.bin`. The original `.hex` files are **not** in
this repo (they're Elecraft's copyrighted firmware) — supply your own.

---

## The KX3 in the station

The KX3's control MCU is the hub of a small ecosystem — a PC (or none), a PX3 panadapter, and a
KXPA100 amplifier can all be attached, and inside the radio the MCU drives the DSP and the
storage. Each link is reverse-engineered in these notes (the PX3 side lives in the companion
[PX3 project](https://github.com/ssamjung2/Elecraft-PX3)).

```mermaid
flowchart LR
    PC["PC / CAT software"]
    PX3["PX3 panadapter<br/>snoops CAT, draws spectrum"]
    AMP["KXPA100<br/>amplifier + ATU"]
    subgraph KX3["KX3 transceiver"]
      MCU["PIC18 control MCU<br/>front panel, CAT, text codecs"]
      DSP["ADSP-21479 DSP<br/>RX/TX signal chain"]
      FL["M25PX16 flash<br/>DSP boot image"]
      EE["24LC16 + 25LC512<br/>config / messages"]
    end
    PC <-->|CAT| PX3
    PX3 <-->|CAT| MCU
    MCU <-->|control + codec| DSP
    DSP --> FL
    MCU --> EE
    MCU -->|amp control| AMP
```

## External interfaces

Beyond the two processors, the control MCU talks to the outside world over three kinds of
serial/bus link — each mapped elsewhere in these notes:

- **Host / PC CAT** — the standard K3/KX3 command set over the serial port (ACC1 / KXUSB /
  KXSER); see the [command & menu map](01-command-and-menu-map.md) and
  [reading settings over CAT](04-reading-settings-over-cat.md). A connected **PX3** panadapter
  sits inline on this link and *snoops* the KX3's responses to drive its display (documented
  from the PX3 side in the companion
  [PX3 project](https://github.com/ssamjung2/Elecraft-PX3)).
- **KXPA100 amplifier** — when the 100 W amp is attached, the MCU controls and monitors it with
  the amp's `^`-prefixed protocol over the control cable (see
  [the KXPA100 amplifier link](01-command-and-menu-map.md#the-kxpa100-amplifier-link)).
- **Non-volatile storage** — an I2C config EEPROM (24LC16) plus two SPI devices, a 25LC512
  EEPROM and the M25PX16 flash the DSP boots from (see [stored settings](03-stored-settings.md)).

---

*Next: [Command & menu map →](01-command-and-menu-map.md) · [Back to README](../README.md)*

> See also: [Shared Elecraft heritage: KX3 and PX3](07-elecraft-heritage.md) — the design and protocol lineage common to both radios.
