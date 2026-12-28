# Stored settings & non-volatile memory

> **Status:** Static analysis of the control MCU image `fmcu0302.hex` (v03.02),
> cross-checked against the KX3 schematic. The **devices and their buses are confirmed**
> (schematic + driver code); the **per-setting address layout is not** — mapping which
> byte holds which setting is bench-tier (needs a memory dump + diff). Addresses are MCU
> program addresses.

The KX3's settings, calibration, messages, and macros live **off the MCU**, in external
serial memory — the PIC18's own 1 KB data-EEPROM is *not* the config store (the one
`EECON1` routine found is a shutdown/sleep path). There are **three** external
non-volatile devices, on two different buses.

## At a glance

```mermaid
flowchart LR
    MCU[PIC18F87K22<br/>control MCU]
    DSP[ADSP-21479<br/>SHARC DSP]
    E1[24LC16<br/>I2C EEPROM · 2 KB @ 0x50]
    E2[25LC512<br/>SPI EEPROM · 64 KB]
    F1[M25PX16<br/>SPI NOR flash · 2 MB]
    MCU -->|I2C master MSSP| E1
    MCU -->|SPI| E2
    MCU -->|SPI: RDID / erase / program| F1
    F1 -->|SPI MASTER BOOT| DSP
    MCU -. "other I2C: MCP23xxx GPIO,<br/>MCP4661 pot/NVRAM" .-> E1
```

## The three devices

| Device | Bus | Size | Role | Confidence |
| --- | --- | --- | --- | --- |
| **Microchip 24LC16** | I2C @ `0x50` | 2 KB (16 Kbit) | Config / calibration EEPROM | **Confirmed** (schematic p18 + code) |
| **Microchip 25LC512** | SPI (MCU) | 64 KB (512 Kbit) | Bulk config: messages, macros, per-band data (likely) | Device **confirmed** (schematic p14); role reasoned |
| **Micron M25PX16** | SPI (shared) | 2 MB (16 Mbit) | **DSP boot image**; MCU can reprogram it | **Confirmed** (schematic p11 + flash opcodes in code) |

The schematic's boot note on the M25PX16 is explicit:
`nRST=0 then 1, BOOTSPI=1: SPI MASTER BOOT from Flash` and
`nRST=0, BOOTSPI=0: Load SPI Flash from MCU` — the SHARC boots from the M25PX16, and the
MCU can load/program that flash. That is the **DSP firmware-update path**.

## The I2C EEPROM driver (24LC16)

Confirmed from code. The MCU uses a hardware MSSP in **I2C master** mode to talk to the
24LC16 at bus address **`0x50`**:

- **Device-address send** `FUN_CODE_01AA9A` — issues `0x50`, then the 24LC16's
  block-select bits (the 24LC16 maps 8 × 256-byte blocks through the control byte, so the
  code sends `0x50` plus a block value rather than a single flat 16-bit address).
- **START / STOP** `FUN_CODE_01BED8` (sets `SEN`) / `FUN_CODE_01BF02` (sets `PEN`), each
  with a ~200-count bus-timeout.
- **Bus state / ACK wait** `FUN_CODE_01F4C0`.
- **Transactions** — single-byte read `FUN_CODE_01849E` → wrapper `FUN_CODE_019954`;
  single-byte write `FUN_CODE_018A4C` → wrapper `FUN_CODE_01AD60`; multi-byte **page
  write** `FUN_CODE_018A7A` → wrapper `FUN_CODE_019820`.
- A `LATD` bit is toggled around each transaction (cleared on entry, set on exit) — a
  write-protect / hold or bus-enable line.

The same I2C bus also carries other peripherals seen in the schematic — an **MCP23xxx**
GPIO expander and an **MCP4661** digital pot / NVRAM — so not every I2C transaction is an
EEPROM access.

## The SPI flash driver (M25PX16)

Confirmed from code: the MCU issues standard SPI NOR-flash commands, which only make
sense for the M25PX16 —

| Opcode | Command | Occurrences |
| --- | --- | --- |
| `0x9F` | RDID (read JEDEC ID) | 7 |
| `0xD8` | Sector erase | 11 |
| `0xC7` | Bulk erase | 2 |
| `0xAB` | Release from deep power-down / RES | 6 |
| `0xB9` | Deep power-down | 5 |

The byte-level SPI transfer primitives are `FUN_CODE_01F820` / `FUN_CODE_01F920` (read/write
`SSPBUF`, wait on the `SSP1IF` flag in `PIR1`), with a buffer-send loop at
`FUN_CODE_00B93A`. The presence of **erase** and **RDID** on the MCU side is what confirms
the MCU can reprogram the SHARC's boot flash, not merely read it.

The commands are issued through a structured **build-and-dispatch** mechanism rather than
inline bit-banging: a routine such as `FUN_CODE_0032E8` assembles a small command
descriptor — a header byte, the opcode (e.g. `0xD8`), a length, and the target address
(left-shifted to sector granularity) — and hands it to a dispatch helper. The erase, RDID,
and power-down paths are clear. The **page-program path and any image verification**
(read-back compare or checksum) could **not** be pinned down statically: the receive path
that takes a new DSP image over the serial link wasn't traced, and the PIC18's heavy reuse
of scratch registers obscures the program loop. Whether the MCU validates the image before
re-enabling `BOOTSPI` is therefore still open.

The on-wire command format is a short descriptor built on the software stack —
`[opcode, 0xE1, count]` — then dispatched (bulk-erase = `[0xC7, 0xE1, 0x01]`; sector-erase
uses `0xD8`); `0xE1` reads as a constant header/framing byte (reasoned). The DSP-load
sequence surfaces user-visible status banners — `DSP LOAD` (`0x1CBD6`), `ERASED`
(`0x1CF4C`), `DSPINFO` (`0x1D075`), plus `FL INI` / `EE INI` init messages — but **no**
`VERIFY` / `CRC` / `CHECKSUM` banner appears anywhere in the status-string blocks, weakly
suggesting there is no user-visible verification step. The serial receive/framing that
feeds a new image in is woven into a multi-purpose ~3.6 KB handler (`FUN_CODE_00A738`) and
is not cleanly separable by static analysis.

## The settings engine

The large consumers of the EEPROM read wrapper are `FUN_CODE_00FDAA` (~6.4 KB) and
`FUN_CODE_01192A` (~4.2 KB) — the menu/settings engine that ties the
[MENU label table](01-command-and-menu-map.md#the-menu-label-table) and its
[help text](01-command-and-menu-map.md#menu-help-text) to stored values. Each menu item
(e.g. `AGC THR`, `RPT OFS`, `XV? ADR`) has a stored value read at boot and written back on
change; messages and macros (set up via the KX3 Utility, per the `MACRO 1` help text) are
the bulk data that most plausibly live in the 64 KB 25LC512.

## Method & open questions

**Confirmed:**
- Three external NV devices: 24LC16 (I2C `0x50`), 25LC512 (SPI), M25PX16 (SPI) — schematic
  + driver code.
- The I2C EEPROM driver stack and device address.
- The SPI NOR-flash command set on the MCU (RDID + erase), hence the MCU→DSP-flash
  reprogramming path.

**Reasoned (not confirmed):**
- The *role split* — which settings live in the 24LC16 vs the 25LC512. The 2 KB 24LC16 is
  too small for 50 messages + 50 macros + all menu/cal data, so the bulk most likely sits
  in the 25LC512; this hasn't been pinned to code.

**Not yet traced / bench-tier:**
- **The per-setting address map** — which offset holds which menu value, calibration
  constant, message, or macro. The PIC18 decompilation is heavily obscured by the
  software-stack frame pointers, so the address arithmetic isn't readable statically. An
  EEPROM dump plus a diff across a single setting change (the method the PX3 project used)
  would resolve this far faster than more disassembly.
- The 25LC512's SPI command sequences (WREN/READ/WRITE/RDSR did not appear as plain
  immediates — likely table- or helper-driven) and its chip-select wiring.
- Whether the MCU verifies the DSP flash image (checksum/signature) when reprogramming it.

---

*[Back to README](../README.md)*
