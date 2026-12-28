# Reading the settings over CAT (no hardware)

> **Status:** Based on the K3S/K3/KX3/KX2 Programmer's Reference (Rev G5) cross-checked
> against the firmware. The `MN`/`MP`/`MQ` paths are **documented and confirmed**; the
> `ER`/`EW` raw-EEPROM path is **documented as existing but its data format is "internal
> use only"** (undocumented) and not yet decoded.

The big practical result of the [stored-settings](03-stored-settings.md) work: you don't
need a chip reader to dump the KX3's configuration. The config is reachable over the
serial port (ACC1 / KXUSB / KXSER) with ordinary CAT commands, through the K3/KX3 Utility's
Command Tester or any terminal. Two paths, plus a bonus DSP-trace tool.

## Path 1 — `MN` / `MP` / `MQ` (menu parameters; documented)

Every front-panel menu entry has a stable **menu number** (`MN`), and most can be read or
set directly with `MP` (8-bit) or `MQ` (16-bit):

- `MNnnn;` selects the menu entry (see the map below). `MN255;` exits the menu.
- `MP;` reads the current value; `MPnnn;` sets it. `MQ;` / `MQnnnnn;` for the 16-bit case
  (only `TXCRNUL` at present).
- Entries that don't support `MP` return `?;` — use `UP`/`DN` to change and `DS` to read
  the VFO-A display instead.
- **Tech-mode entries unlock automatically over CAT.** At the radio, tech-mode menu items
  are locked, but `MN`/`MP`/`MQ` access them directly (`TECH MD` is `MN072`).
- `MP` does little range checking, and some values are **bit-fields** — e.g. `CW IAMB`
  bit 7 is iambic A/B, `PREAMP` bits 0/1 are 10/20 dB. The decode is in the map.

This firmware's menu label table (`0x1D47B`, see
[menu_labels.txt](../reverse-engineering/menu_labels.txt)) maps one-to-one onto the
Programmer's Reference menu numbers. The decoded join is in
**[`reverse-engineering/menu_cat_map.csv`](../reverse-engineering/menu_cat_map.csv)** —
74 entries of `menu_label, mn, mp_access, mp_bits_or_notes`. A few:

| Menu label | `MN` | `MP` | Notes |
| --- | --- | --- | --- |
| `AGC THR` | 074 | yes | |
| `AGC MD` | 128 | yes | bit0 = on/off |
| `CW IAMB` | 001 | yes | bit7 = mode A/B |
| `PREAMP` | 136 | yes | bit0 = 10 dB, bit1 = 20 dB, both = 30 dB |
| `RPT OFS` | 007 | yes | |
| `TECH MD` | 072 | yes | bit2 = off/on |
| `XV? ADR` | 094 | no | transverter address (use UP/DN + DS) |

**To snapshot all settings:** sweep `MN000;MP;` … `MN147;MP;` (plus `MN132;MQ;`), logging
each response. Do it once as a baseline, change one setting at the radio, sweep again, and
diff — that isolates exactly which menu value changed, no chip access required.

## Path 2 — `ER` / `EW` (raw EEPROM; internal use only)

`ER` and `EW` appear in the command table as **"Internal use only"** — the KX3 equivalent
of the PX3's `#ER` / `#EW`, which read and write the config EEPROM by raw address. This is
the path to the bytes `MP` can't reach: messages, macros, calibration tables, and the
on-disk layout itself. The data format is undocumented; it is **not** in the firmware's
table-driven command set (the 25 commands at `0x1DA53`), so it's handled separately. The
format can be recovered either by a short live experiment (issue `ER` with trial
address/length arguments and observe) or by tracing its handler in the MCU image — a good
next step if you want the true byte-level map to pair with the
[stored-settings](03-stored-settings.md) analysis.

Static tracing did **not** isolate the `ER` handler: `ER`/`EW` are not in the firmware's
command-code table, and the non-tabled commands use computed dispatch (no plain
character-compare immediates to grep) — the same wall as the handler dispatch. So the
practical route is empirical: the `er-probe` mode of
[`kx3_cat.py`](../reverse-engineering/scripts/kx3_cat.py) sends **read-only** `ER` variants
and logs the responses, from which the address/length/response framing can be inferred.
The probe never sends `EW`, so it cannot modify the radio.

## Bonus — `DL` (DSP command trace)

`DL3;` turns on DSP command debugging: the MCU echoes **every command it sends to the
SHARC DSP** to the serial port (`DL2;` turns it off; the DVR icon flashes as a reminder).
That is a live window into the otherwise-opaque [MCU↔DSP link](02-dsp-and-open-questions.md)
— capturing a `DL3` trace while operating the radio would reveal the DSP control vocabulary
without a logic analyzer.

Related: `RVM;` / `RVD;` report the MCU and DSP firmware revisions; `BR` notes that the
firmware-download utility forces 38400 baud for transfers.

## Method & open questions

- **Confirmed:** `MN`/`MP`/`MQ` menu access and the full KX3 menu-number map (Programmer's
  Reference Table 6); the label↔MN join against the firmware table; `DL3` DSP trace; `ER`/
  `EW` exist as internal EEPROM commands.
- **Not yet done:** the `ER`/`EW` wire format (address/length/response framing); a captured
  `DL3` trace to decode the DSP vocabulary; binding `MP` bit-field values back to specific
  EEPROM offsets (needs an `ER` dump or a chip read, per
  [stored-settings](03-stored-settings.md)).

---

*[Back to README](../README.md)*
