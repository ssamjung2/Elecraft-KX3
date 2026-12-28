# Glossary

Terms and abbreviations used throughout these notes.

| Term | Meaning |
| --- | --- |
| **PIC18F87K22** | The Microchip 8-bit control MCU the KX3 uses for the front panel, menu, CAT parser, and keyer. 128 KB flash. Firmware `fmcu0302.hex`. |
| **ADSP-21479 / SHARC** | The Analog Devices 32-bit floating-point DSP that runs the KX3's signal chain (I/Q, filtering, demod, AGC, NR). Firmware `fdsp0152.hex`. |
| **Control MCU** | Shorthand for the PIC18F87K22 — "the operator's radio." |
| **DSP** | Shorthand for the ADSP-21479 — "the radio's radio." |
| **CAT** | Computer Aided Transceiver — Elecraft's serial control protocol (shared K3/KX3 command set). Two-letter commands, usually with a value, terminated by `;`. |
| **`fmcu0302.hex`** | The control-MCU firmware image, version 03.02. |
| **`fdsp0152.hex`** | The DSP firmware image, version 01.52. |
| **BSR** | Bank Select Register — on the PIC18, selects which 256-byte bank of data RAM an instruction addresses. Makes data accesses bank-relative rather than absolute. |
| **FSR** | File Select Register — a PIC18 pointer register for indirect (computed) data access. Indirect access leaves **no absolute cross-reference** for the disassembler. |
| **TBLPTR** | Table Pointer — the PIC18 register used to read program-memory (flash) constants byte-by-byte via the `TBLRD` instruction. Flash tables read this way leave no xref to the table base. |
| **Reset vector** | Execution start. On this MCU, `GOTO 0x324`. |
| **Hi-ISR** | High-priority interrupt handler, entered via `GOTO 0x820`. |
| **MENU label table** | The packed block of front-panel menu names at `0x1D47B` (`AF LIM`, `AGC MD`, `XV? ADR`, …). |
| **Command-code table** | The 25 two-letter CAT codes at `0x1DA53` (`IF FA FB … MD BW`), with parallel attribute (`0x1DA86`) and offset (`0x1DAA0`) tables. |
| **Morse table** | The keyer/CW character lookup at `0x1D812`, in the classic dit/dah binary-tree order. |
| **TECH MD** | The hidden technician/service menu entry. |
| **XV? …** | The transverter sub-menu (`XV? ON/RF/IF/PWR/OFS/ADR`). |
| **24LC16** | The external Microchip I2C serial EEPROM (2 KB) at bus address `0x50` — the KX3's config/calibration store. |
| **25LC512** | An external Microchip SPI serial EEPROM (64 KB) on the MCU — the likely home of messages, macros, and bulk per-band data. |
| **M25PX16** | An external Micron SPI NOR flash (2 MB) that the SHARC DSP boots from; the MCU can erase/reprogram it (the DSP firmware-update path). |
| **MSSP** | Master Synchronous Serial Port — the PIC18 peripheral that implements the I2C (to the 24LC16) and SPI (to the 25LC512 / M25PX16) buses. |
| **MN / MP / MQ** | CAT menu-parameter commands. `MN` selects a menu entry by number; `MP` reads/sets its 8-bit value, `MQ` the 16-bit value. The documented way to read/set settings over the serial port. |
| **ER / EW** | Undocumented ("internal use only") CAT commands that read/write the config EEPROM by raw address — the KX3 analogue of the PX3's `#ER`/`#EW`. |
| **DL** | CAT command that echoes every MCU→DSP command to the serial port (`DL3` on, `DL2` off) — a trace of the otherwise-opaque DSP link. |
| **Intel HEX** | The text firmware-file format (`.hex`) Elecraft distributes. Decoded here into flat `.bin` images for the disassembler. |
| **Ghidra** | The reverse-engineering suite used here (with its PIC-18 processor module) to disassemble and decompile the control-MCU firmware. |
| **SHARC disassembler** | What's *missing* — there is no mainstream disassembler for the ADSP-2147x ISA, which is why the DSP image is unanalyzed. |

---

*[Back to README](README.md)*
