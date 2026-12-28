# DSP & open questions

> **Status:** The SHARC DSP image (`fdsp0152.hex`, v01.52) is identified but essentially
> un-analyzed. This doc records what is known, why it resists static analysis, and the
> prioritized list of unresolved items across both processors.

## The SHARC DSP image

The signal chain — I/Q sampling, filtering, demodulation, AGC, noise reduction — runs on
the **Analog Devices ADSP-21479 SHARC**, a 32-bit floating-point DSP, from
`fdsp0152.hex`. From the schematic this is the part wired to the codec and the receive
front end; the control MCU talks to it over a control link.

**Why it's opaque.** There is no mainstream, freely-available disassembler for the
ADSP-2147x SHARC instruction set. General-purpose tools (Ghidra, rizin, objdump) have no
SHARC processor module, and the REA toolkit's loaders don't cover it either. In practice
Analog Devices' **CrossCore Embedded Studio / VisualDSP++** is the only toolchain that
understands the ISA, and it's a development environment, not a reverse-engineering suite.
Until a SHARC disassembler is in hand, this half of the radio can only be described
structurally, not read.

**What would open it.** A SHARC disassembler (even a partial one driven from the
ADSP-2147x programming reference), or runtime observation — a logic-analyzer capture of
the MCU↔DSP control link to learn the command vocabulary the MCU uses to drive the DSP.
That link is the seam between the mapped half and the opaque half.

## Open questions

### Control MCU (PIC18F87K22) — mostly tractable statically

- **Command → handler dispatch.** The two-letter CAT codes at `0x1DA53` are matched, but
  the handler bodies are reached through a computed `TBLPTR` (loaded from `0x0980`/`0x0981`
  via the flash-read helper at `CODE:000548`), not a static pointer table. Tracing the
  dispatch comparison logic would bind each command to its handler.
- **The rest of the CAT set.** ~65 published CAT commands are not in the `0x1DA53` table.
  Are they a second table, or a comparison tree?
- **Attribute/offset tables.** Pin the meaning of each `0x1DA86` attribute bit and each
  `0x1DAA0` offset.
- **Settings store.** Mapped at the device level in [Stored settings](03-stored-settings.md):
  an I2C 24LC16 EEPROM, an SPI 25LC512 EEPROM, and an SPI M25PX16 flash. The remaining
  bench-tier item is the per-offset layout (which byte holds which setting).
- **Firmware update.** The MCU's loader framing and any integrity check (checksum vs.
  signature) are unanalyzed. On the PX3 this turned out to be a plain additive checksum
  with no signature; whether the KX3 is similar is **unknown** and should not be assumed.

### DSP (ADSP-21479) — needs tooling or bench truth

- The entire signal chain: filter design, demod, AGC, NR algorithms.
- The MCU↔DSP control protocol.
- Firmware-update path for the DSP image — the SHARC boots from the M25PX16 SPI flash, which the MCU can erase/reprogram (see [Stored settings](03-stored-settings.md)); the command sequence and any image verification are still to be traced.

## How to help

The two most leveraged contributions:

1. **A SHARC disassembler setup** for the ADSP-2147x — opens the DSP half wholesale.
2. **A `DL3` serial trace** of the MCU↔DSP link (the MCU echoes every DSP command to the serial port — see [Reading settings over CAT](04-reading-settings-over-cat.md)), or a **logic-analyzer capture** of that link, or a serial capture of CAT
   exchanges — turns the computed-pointer dispatch and the DSP command vocabulary from
   guesswork into observation.

See [CONTRIBUTING.md](../CONTRIBUTING.md) for the workflow and the verification standard.

---

*[Back to README](../README.md)*

## See also

- [How the two processors talk to each other](06-processor-interconnect.md) — the MCU↔DSP handshake, the SPI boot/reflash path, and the host-serial link.
