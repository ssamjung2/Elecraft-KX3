# Contributing

Thanks for taking an interest. This repo is a set of **static-analysis** notes on the
Elecraft KX3 firmware — nothing here has been verified on hardware, so corrections,
confirmations, and bench measurements are all genuinely useful. The KX3 is a
**two-processor** radio and the two halves are at very different depths: the PIC18 control
MCU is substantially mapped, while the SHARC DSP is barely opened. This file explains how
the analysis was done and how to contribute changes.

> **Ground rule:** every load-bearing claim must be backed by a firmware address and what
> is actually there. "I think it works like X" belongs in an issue; "the table at
> `0x1DA53` holds 25 two-letter CAT codes" belongs in a doc. If you can't point to the
> bytes, mark it clearly as a hypothesis.

---

## How this was analyzed

The control-MCU analysis was done with **Ghidra** plus small export scripts.

### The targets

- **Control MCU:** Microchip PIC18F87K22 — 8-bit, Harvard, banked data memory (`BSR`),
  FSR-indirect data access, flash tables read via `TBLPTR`. In Ghidra terms the
  `PIC-18:LE:24:PIC-18` processor. Image `fmcu0302.hex` (v03.02).
- **DSP:** Analog Devices ADSP-21479 (SHARC), 32-bit float. Image `fdsp0152.hex` (v01.52).
  **No mainstream disassembler exists** for this ISA — see the DSP doc.

Both images are standard Intel HEX; the decoded flat images the disassembler sees are
`reverse-engineering/fmcu.bin` and `fdsp.bin`.

### The PIC18 wrinkle that shapes everything

Because data memory is banked and much of it is FSR-indirect, and because flash constant
tables are read byte-by-byte through `TBLPTR`, **the decompiler records no absolute
cross-references** to computed data addresses or flash-table bases. So tables are found by
their *contents* — the readable menu/command/Morse/status text in the `0x1D4xx`–`0x1F2xx`
region — not by xref. That's why the command and menu maps came together while the
per-command *handler* dispatch (a computed `TBLPTR`) is still open.

### The loop

1. **Orient.** Identify the reset/interrupt vectors and the overall flash layout.
2. **Locate.** Find code and tables by readable strings (the KX3's menu and help text is a
   goldmine), then by the few xrefs that do exist.
3. **Read the code.** Pull disassembly and pseudocode, follow callers/callees, name things
   as their purpose becomes clear.
4. **Verify.** Re-read the raw bytes at the address before writing anything down.
5. **Write it up** with the address, so the next person can check it in seconds.

### Reproducing

- **Ghidra** with the PIC-18 processor. The scripts in `reverse-engineering/scripts/`
  regenerate the listing/decompilation/function table committed here from the HEX image.
- **rizin / objdump** for spot-checking.
- You supply your own `fmcu0302.hex` / `fdsp0152.hex` (see *Legal* — they are **not** in
  this repo).

The committed `reverse-engineering/` artifacts (`listing.txt`, `decomp.c`, `funcs.tsv`,
the decoded tables) let you grep and cross-reference without re-running anything.

---

## Ways to contribute

The two most leveraged, both bench/tooling:

- **A SHARC disassembler** for the ADSP-2147x ISA — opens the entire DSP half.
- **A logic-analyzer capture** of the MCU↔DSP control link, or a serial capture of CAT
  exchanges — turns the computed-pointer dispatch and the DSP command vocabulary into
  observation instead of guesswork.

On the static side:

- **Trace the command → handler dispatch** (the computed `TBLPTR` path) and bind each CAT
  command to its handler.
- **Map the settings/EEPROM store** (the PX3 project is a model for this).
- **Analyze the firmware-update framing** and any integrity check — do not assume it
  matches the PX3's (plain additive checksum, no signature) without checking.
- **Confirm or correct a claim.** Confirmations are as valuable as corrections.
- **Improve the docs** — clearer diagrams, fixed cross-references, better explanations.

## Standards for a change

- **Cite the firmware.** New or changed technical claims need an address and a one-line
  note on what's there. Keep the existing hex style (`0x1DA53`). Say which processor.
- **Separate fact from hypothesis.** If something is inferred rather than confirmed, say
  so — don't let a maybe read as a fact.
- **Note your method.** "Confirmed on hardware (KX3, …)" vs. "static only."
- **Version matters.** This is MCU **03.02** / DSP **01.52**. If you analyze a different
  version, label it — addresses will not match.

## Submitting

1. Open an **issue** first for anything substantial.
2. Fork, make your change on a branch, and open a **pull request** describing what you
   verified and how.
3. For a pure data contribution (a capture, an EEPROM dump, a scope photo), an issue with
   the file attached is fine.

## Legal

Please read the copyright note in the [README](README.md) before contributing. In short:

- **Licensing of your contributions.** Docs, diagrams, and analysis are **CC BY 4.0**; the
  Ghidra scripts in `reverse-engineering/scripts/` are **GPL-3.0-or-later**. By
  contributing, you agree your changes are offered under whichever of these covers the
  file you touched. Keep the SPDX header on each script.
- **Do not** commit the original `fmcu0302.hex` / `fdsp0152.hex` or any full firmware
  image. They're Elecraft's copyrighted work and are `.gitignore`d here.
- The write-ups, diagrams, and decoded tables are original analysis. The **raw
  disassembly/decompilation and decoded binaries** are derivative works of that firmware;
  if you're unsure about including more of them, don't.
- This project is independent and **not affiliated with or endorsed by Elecraft**.
  "Elecraft," "KX3," and "PX3" are their marks, used here only to say what the project is
  about.

---

*Questions about the approach? Open an issue.*
