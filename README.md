# Elecraft KX3 — technical analysis

Technical analysis, documentation, and diagrams for the **Elecraft KX3** transceiver's
firmware. The goal is the same as the companion [PX3 project](https://github.com/ssamjung2/Elecraft-PX3):
make the KX3's design legible — enough that someone new can understand how it works and
how a firmware mod or hack could be built.

Unlike the PX3 (a single display processor), the KX3 is a **two-processor radio**:

- a Microchip **PIC18F87K22** 8-bit control MCU — the front panel, menu system, CAT
  command parser, keyer, and everything the operator touches. Firmware **`fmcu0302.hex`**
  (v03.02).
- an Analog Devices **ADSP-21479 SHARC** 32-bit floating-point DSP — the actual radio:
  I/Q, filtering, demodulation, AGC, noise reduction. Firmware **`fdsp0152.hex`** (v01.52).

Everything here was recovered by **static analysis** (Ghidra) of the two firmware images,
cross-checked against the KX3 schematic and the Programmer's Reference. **None of it has
been verified on hardware** — see [Status & confidence](#status--confidence).

---

## Start here

New to this? Read in this order:

1. **[Overview & architecture](docs/00-overview.md)** — the two processors, how they
   split the work, the firmware images, and the MCU flash memory map. Start here.
2. **[Command & menu map](docs/01-command-and-menu-map.md)** — the CAT serial parser, the
   command-code table, the full MENU label set, the menu help text, the Morse character
   table, and the status/fault strings.
3. **[Stored settings](docs/03-stored-settings.md)** — the non-volatile memory map: the I2C config EEPROM, the SPI EEPROM, and the SPI flash the DSP boots from (and the MCU can reprogram).
4. **[Reading settings over CAT](docs/04-reading-settings-over-cat.md)** — reading/setting every menu value over the serial port (`MN`/`MP`/`MQ`), the raw `ER`/`EW` EEPROM commands, and the `DL` DSP-command trace.
5. **[DSP & open questions](docs/02-dsp-and-open-questions.md)** — what's known about the
   SHARC DSP image, why it resists static analysis, and the prioritized list of what's
   still unresolved on both processors.

A [glossary](GLOSSARY.md) explains the recurring terms (SHARC, TBLPTR, BSR, CAT, …).

---

## What's in here

| Path | Contents |
| --- | --- |
| `README.md` | This page. |
| `docs/` | The write-ups above, with embedded Mermaid diagrams. |
| `GLOSSARY.md` | Terms and abbreviations. |
| `reverse-engineering/` | Raw working artifacts: MCU disassembly, decompilation, the decoded command/menu tables, strings, Ghidra scripts. **See the copyright note below before publishing these.** |

---

## Status & confidence

This is static analysis. Treat every claim as "best reading of the disassembly," not
ground truth. The recurring honesty markers:

- **Confirmed** — read directly and unambiguously from the code or the firmware bytes
  (the two processors from the schematic, the CAT command-code table, the MENU label
  block, the Morse table, the status strings).
- **Reasoned** — strongly implied by structure and cross-checked against the manual, but
  not watertight (e.g. which parallel table carries per-command attributes vs. text
  offsets).
- **Not yet traced / bench work** — the per-command *handler* bodies (the MCU reaches
  them through a computed `TBLPTR`, so the command→handler jump isn't a static pointer
  table), and essentially the entire **DSP** signal chain, for which no mainstream
  disassembler exists.

The two processors are at very different depths: the **PIC18 control MCU is
substantially mapped** (1,572 functions, the CAT parser, the command and menu tables),
while the **SHARC DSP is barely opened** — see
[DSP & open questions](docs/02-dsp-and-open-questions.md).

---

## Can I mod it?

Too early to say with the confidence the PX3 notes offer. The KX3 is a licensed
transmitter, so any change that touches on-air behavior is the operator's responsibility
to keep within their license and local regulations — treat this as study material, not a
flashing guide. What's mapped so far (the CAT command set and the menu system on the
control MCU) is the natural place to *understand* the radio; the firmware-update framing
and any integrity check have **not** yet been analyzed on the KX3.

---

## Caveats before you publish this repo

- **Copyright.** The write-ups, diagrams, and the decoded command/menu tables are
  original analysis — facts about how the device behaves, which reverse engineering for
  interoperability generally protects. The **raw disassembly and decompilation**
  (`reverse-engineering/listing.txt`, `decomp.c`) and the **decoded firmware binaries**
  (`fmcu.bin`, `fdsp.bin`) are *derivative works of Elecraft's copyrighted firmware*.
  Publishing those publicly is legally greyer than publishing the analysis. Consider
  keeping `reverse-engineering/` out of the public repo (a `.gitignore` entry) and
  shipping only the docs, diagrams, scripts, and the decoded tables — or ask Elecraft.
  **Do not** commit the original `fmcu0302.hex` / `fdsp0152.hex` images.
- **Not Elecraft.** This is independent, unofficial work. It is not endorsed by or
  affiliated with Elecraft. Firmware you build from it is yours; flashing it is at your
  own risk, and anything that changes on-air behavior is your responsibility to keep
  within your license and local regulations.

---

## Contributing

The highest-value additions are **bench-verifiable**: a logic-analyzer capture of the
MCU↔DSP link, a serial capture of a CAT exchange, or an EEPROM dump across a setting
change would settle several open items at once. On the static side, the biggest gap is
the SHARC DSP — a working ADSP-21479 disassembler setup would open the whole radio half.

See **[CONTRIBUTING.md](CONTRIBUTING.md)** for the analysis workflow, the verification
standard, and how to submit changes. The Ghidra scripts under
`reverse-engineering/scripts/` reproduce the MCU disassembly from the HEX image.

## License

This repository is dual-licensed:

- **Documentation, diagrams, and original analysis** (everything in `docs/`, this README,
  and the decoded command/menu tables) — **[CC BY 4.0](LICENSE)**. Use them for anything,
  including commercially, as long as you give credit.
- **The Ghidra scripts** in `reverse-engineering/scripts/` —
  **[GPL-3.0-or-later](reverse-engineering/scripts/LICENSE)**, since they're software.

The raw `reverse-engineering/` disassembly, decompilation, and decoded binaries are a
separate matter from either license: they are derivative works of Elecraft's firmware
(see the copyright note above) — redistribute them at your own discretion.

## References & further reading

This analysis is cross-checked against Elecraft's official KX3 documentation. Those
manuals are Elecraft's copyrighted works and are **not redistributed here** — download
them from Elecraft:

- [KX3 Owner's Manual (E740163, Rev C5)](https://ftp.elecraft.com/KX3/Manuals%20Downloads/E740163%20KX3%20Owner's%20man%20Rev%20C5.pdf)
- [All KX3 manuals (Elecraft)](https://elecraft.com/pages/kx3-high-perofrmance-portable-transceiver-manuals)
- [K3S/K3/KX3/KX2 Programmer's Reference](https://elecraft.com/pages/programmers-reference-manuals)

Local copies can be kept in `manuals/` for reference; the PDFs there are gitignored so
the copyrighted files stay out of the repo (see [`manuals/README.md`](manuals/README.md)).
