# How the two processors talk to each other

The KX3 is a two-processor radio: a **PIC18F87K22 control MCU** and an **ADSP-21479 SHARC DSP**
(see [the overview](00-overview.md)). This note documents how they are wired together and how the
MCU drives the DSP, reconstructed from the readable MCU firmware and the schematic. The DSP image
itself is SHARC machine code we can't yet disassemble, so everything here is derived from the *MCU
side* of each link — which is enough to see the shape of the interconnect.

Confidence markers: **[Confirmed]** = read directly from firmware or schematic; **[Reasoned]** =
inferred from strong but indirect evidence; **[Open]** = not yet traced.

## The three links between MCU and DSP

| Link | MCU pins | DSP pins | Purpose |
| --- | --- | --- | --- |
| **Runtime handshake / data** | DSPDATA = RE1, DSPBUSY = RE0 | DSPDATA → DAI_P18/SP5_DB, DSPBUSY → DAI_P16/SP4_DB | mode/parameter traffic while running |
| **SPI (boot + storage)** | MSSP, SCK/MOSI/MISO + nCS0 (LATD.3) | SPI flash + BOOTSPI (DPI_P08/SPI_FLG3) | DSP boot image; also 25LC512 EEPROM |
| **(host CAT, for reference)** | USART1 (TX1=RC6, RX1=RC7) | — | PC / PX3 serial — not a DSP link |

### 1. The runtime handshake: DSPDATA + DSPBUSY  **[Confirmed]**

The DSP's runtime interface to the MCU is a **two-wire scheme**: a data line (**DSPDATA**, MCU pin
RE1) and a busy/handshake line (**DSPBUSY**, MCU pin RE0). On the DSP these land on **DAI serial-port
pins** (SP5_DB and SP4_DB) — i.e. the DSP receives this traffic through a SPORT routed via its
Digital Audio Interface, not through a general register.

The MCU treats **DSPBUSY (RE0) as a polled input**. The wait-for-ready primitive is
`FUN_CODE_002be8`:

```c
// waits while the DSP holds BUSY high, with a 16-bit timeout counter
do {
    FUN_CODE_0197e8(2);              // short delay
    counter++;                       // DAT_06b4/06b5, 16-bit
    ...                              // tracks worst-case wait in 06b6/06b7
} while ((PORTE & 1) != 0);          // RE0 == DSPBUSY
return 0;
```

So the MCU **spins on RE0 until the DSP drops BUSY**, bounded by a timeout, before proceeding with a
transfer. The data line itself (RE1/DSPDATA) is **not GPIO-bit-banged** — there are no RE1 port
writes anywhere in the image — which is consistent with it being clocked out by a hardware serial
peripheral into the DSP's SPORT rather than toggled by software. **[Confirmed** no RE1 bit-ops;
**Reasoned** it is peripheral-clocked.]

The exact peripheral that carries DSPDATA and the **byte-level command framing** (opcodes/parameters
the MCU sends per mode change) are **[Open]** — they weren't isolable to a single opcode table from
the MCU side alone. A live `DL3` MCU↔DSP trace on the bench would capture the framing directly.

### 2. SPI: DSP boot image and storage  **[Confirmed]**

The MCU reaches the DSP's **boot flash (M25PX16)** and the **25LC512 EEPROM** over an MSSP SPI bus,
with chip-selects on PORTD (e.g. **nCS0 = LATD.3**). The byte primitive is `FUN_CODE_0019ca`:

```c
LATD &= 0xf7;              // assert nCS0 (RD3 low)
FUN_CODE_00b93a();         // MSSP SPI transfer engine (clears SSPCON1 WCOL in a retry loop)
uVar1 = SSPBUF;            // read the exchanged byte
LATD |= 8;                 // deassert nCS0
return uVar1;
```

`FUN_CODE_00b93a` is the SPI engine proper — it drives the exchange through `SSPBUF` and clears the
`SSPCON1` write-collision bit on retry. The same bus carries the 25LC512 EEPROM traffic documented
in [stored settings](03-stored-settings.md).

#### DSP boot modes (the reflash path)  **[Confirmed — schematic]**

The schematic states the DSP's two boot modes explicitly, selected by **BOOTSPI** (DSP
DPI_P08/SPI_FLG3) and reset:

- **`nRST = 0 → 1`, `BOOTSPI = 1`: SPI *master* boot from Flash** — normal power-up; the DSP reads
  its own image from the M25PX16.
- **`nRST = 0`, `BOOTSPI = 0`: Load SPI Flash *from the MCU*** — the MCU holds the DSP in reset and
  drives the flash itself.

This is the confirmed mechanism behind the earlier finding that the MCU can erase and reprogram the
DSP boot flash: the MCU asserts BOOTSPI low, holds the DSP in reset, and programs the M25PX16 over
the same SPI bus. It is how a DSP firmware update reaches the part.

### 3. Host serial is not a DSP link  **[Confirmed]**

For completeness: **USART1** (TX1=RC6, RX1=RC7) is the host CAT/ACC serial port — it emits the
`K X 3` identification bytes (`0x4B 0x58 0x33`) and carries the command set in
[the command map](01-command-and-menu-map.md). **USART2's transmitter is unused** in this image.
Neither is involved in MCU↔DSP traffic.

## Summary

- The MCU drives the DSP over a **two-wire DSPDATA/DSPBUSY link** (DSP-side on a SPORT), polling
  **DSPBUSY = RE0** for readiness via `FUN_CODE_002be8`.
- The DSP **boot image** lives in an SPI flash the MCU can reprogram, gated by **BOOTSPI** — the
  documented path for a DSP firmware update.
- What remains **[Open]** is the runtime **command framing** on DSPDATA; reading it needs either a
  SHARC disassembler (to read the DSP's receive side) or a live `DL3` trace on the bench.
