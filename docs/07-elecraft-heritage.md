# Shared Elecraft heritage: KX3 and PX3

The [KX3](00-overview.md) and the [PX3 panadapter](https://github.com/ssamjung2/Elecraft-PX3) are
built on **different processors** — the KX3 on an 8-bit PIC18 control MCU (plus a SHARC DSP), the PX3
on a 16-bit dsPIC33EP. So there is **no instruction-level code to diff**: a byte- or function-level
binary comparison across those two architectures is meaningless. What the two firmwares share is at
the **design and protocol level**, and that heritage is clearly visible. Confidence: everything below
is **[Confirmed]** from strings/tables in both images unless noted.

## 1. The same CAT dialect

The PX3 speaks the KX3's CAT protocol natively — it is, after all, a client of the radio. The PX3
image carries the same two-letter command tokens the KX3 implements, including the high-traffic set
the KX3 keeps in its [25-command fast table](01-command-and-menu-map.md): `IF`, `FA`, `FB`, `FW`,
`IS`, `NB`, `PC` all appear in both. The PX3 [bridge](https://github.com/ssamjung2/Elecraft-PX3)
parses the KX3's `IF` response field-by-field — the same `IF` record the KX3 generates.

Most telling is the **raw-EEPROM access pair `ER`/`EW`**: both images carry these. On the KX3 they are
the [memory read/write CAT commands](04-reading-settings-over-cat.md); the PX3 carries the same
tokens. The two radios share not just the documented command catalogue but the low-level service
idioms around it.

## 2. The same version-string convention

Both firmwares report their version as a bare **`NN.NN`** pair — the PX3 as `01.48` ("Firmware
version 01.48"), the KX3 as `03.02` (MCU) and `01.52` (DSP). Same two-digit major/minor format, same
in-image placement next to the sign-on text.

## 3. The same packed menu-label idiom

Both use a **menu system backed by a packed fixed-width label table** rather than per-item strings.
The KX3's label blob (`VFO TRK`, `AGC MD`, `CW WGHT`, `RTC ADJ`, …) and the PX3's menu entries
(`MSD menu`, `Text menu`, …) are the same design: short fixed-width labels indexed by menu number.
The KX3 menu-label table is documented in [the command & menu map](01-command-and-menu-map.md).

## 4. A shared macro system — and a bridge between them

Both radios have a user-macro facility (the KX3 exposes `MACRO n`; the PX3 stores macros in
`px3macro.txt`). The PX3 goes further and explicitly **bridges both**: its keyboard help offers
"Edit KX3/PX3 Macros," and it distinguishes its own commands with a `#` prefix (e.g. `#SPN`) so KX3
and PX3 commands can share one input stream. This is the clearest evidence that the PX3 was designed
as a first-class companion to the KX3's command model, not a bolt-on.

## 5. The same timekeeping and settings architecture

Two design choices recur in both:

- **An EEPROM-backed *software* calendar clock.** Neither radio relies on a hardware RTC for its base
  timekeeping: the PX3 keeps a [software clock in RAM, backed to EEPROM](https://github.com/ssamjung2/Elecraft-PX3)
  (it persists across power-off but drifts while off); the KX3 keeps a software clock too, with a
  hardware RTC only as an *option* (the `RTC ADJ` menu item; the KXIO2 / KXBC3 modules). Same base
  pattern — software clock, EEPROM-backed, drifts while powered down.
- **Settings in an I²C serial EEPROM at device address `0x50`.** Both store their persistent
  parameters in an external I²C EEPROM at the same bus address (KX3: the 24LC16; PX3: its config
  EEPROM). Both expose that store over CAT via `ER`/`EW`.

## Summary

| Shared trait | KX3 | PX3 |
| --- | --- | --- |
| CAT dialect incl. `ER`/`EW`, `IF` fields | implements | speaks / parses |
| Version format | `03.02` / `01.52` | `01.48` |
| Packed menu-label table | yes | yes |
| User macros | `MACRO n` | `px3macro.txt`, `#`-prefixed, bridges KX3 |
| Software clock, EEPROM-backed | yes (HW RTC optional) | yes (no HW RTC) |
| Settings in I²C EEPROM @ `0x50` | 24LC16 | config EEPROM |

The takeaway: the PX3 is not a generic panadapter that happens to attach to a KX3 — the two firmwares
are cut from the same Elecraft cloth (same CAT lineage, same service idioms, same menu/macro/clock/
storage patterns), re-expressed on each radio's own processor.
