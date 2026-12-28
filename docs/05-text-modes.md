# Text modes: CW, RTTY, and PSK31

> **Status:** The **character-encoding tables for all three text modes are confirmed in the
> control-MCU image** (`fmcu0302.hex`, v03.02) and decoded below. The **symbol-level
> modulation/demodulation** (tone detection, FSK discrimination, BPSK phase recovery) runs on
> the **DSP** and is not statically readable (no SHARC disassembler) — see
> [DSP & open questions](02-dsp-and-open-questions.md).

The KX3 decodes and sends CW, RTTY, and PSK31 itself (it hands decoded *text* to an attached
PX3, and accepts text to transmit). The work splits cleanly across the two processors:

- The **DSP** does the signal-level job: detecting CW tone on/off, discriminating the two RTTY
  FSK tones, and recovering BPSK phase/bits for PSK31 (and generating those on transmit).
- The **control MCU** does the **symbol ↔ character** mapping, using the three tables below,
  and runs the CW keyer timing and the operator text buffers.

So each mode is "a modem in the DSP, a codec table in the MCU." The tables are the part this
project can read directly.

## CW (Morse)

| | Where | Notes |
| --- | --- | --- |
| **Decode tree** | `0x1D82B` | Received dit/dah → character. Length-indexed blocks (2^L entries per length L); within a block the index is the code read **little-endian** (first element = bit 0, dit = 0 / dah = 1). |
| **Send / alphabet** | `0x1D919` | `-ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789*+/@_` — the character set on the send side. |
| **Prosigns** | `0x1D814` | Decoded-char → prosign name: `=`→BT, `*`→SK, `(`→KN, `+`→AR, `%`→AS, `!`→VE, `_`→AA. |

The full decode map (50 codes) is in
[`reverse-engineering/morse_table.csv`](../reverse-engineering/morse_table.csv). Keyer behaviour
is set from the menu — `CW IAMB` (iambic A/B), `CW WGHT` (weight), `CW KEY1`/`CW KEY2` (paddle /
hand-key, tip = dot/dash) — see the [command & menu map](01-command-and-menu-map.md).

## RTTY (Baudot / ITA2)

RTTY uses 5-bit **ITA2 (Baudot)** in the US-TTY variant, with two shift states selected by the
**FIGS** (`0x80`) and **LTRS** (`0x81`) codes:

- **Letters table** at `0x1D8A2` — `E A S I U D R J N F C K T Z L W H Y P Q O B G M X V` plus
  LF/CR/space and the shift codes.
- **Figures table** at `0x1D8C2` — the shifted set: digits and `- ' # , @ : ( + ) $ ? * . / =`.

Full table in [`reverse-engineering/baudot_table.csv`](../reverse-engineering/baudot_table.csv).
The RTTY sub-modes (`FSK D`, `AFSK A`) are selected with the `DT` CAT command / the DATA menu;
`TTY LTR` is a related menu item.

## PSK31 (Varicode)

PSK31 uses **Varicode** — variable-length, self-synchronising bit strings separated by `00`,
with the most common characters shortest. The KX3 stores a standard Varicode table
**ASCII-indexed as 16-bit words at `0x1CA82`** (verified: space = `1`, e = `11`, t = `101`,
a = `1011`). Examples:

| char | varicode | char | varicode |
| --- | --- | --- | --- |
| space | `1` | e | `11` |
| t | `101` | a | `1011` |
| o | `111` | n | `1111` |
| `!` | `111111111` | `=` | `1010101` |

Full table (printable ASCII) in
[`reverse-engineering/varicode_table.csv`](../reverse-engineering/varicode_table.csv). The PSK
sub-mode (`PSK D`) is selected with `DT` / the DATA menu.

## The operator-text plumbing (CAT)

The text buffers and mode state are reachable over CAT, so the MCU side can be exercised without
touching the DSP:

- **`KY`** — send text (CW / RTTY / PSK, per the current mode), 0–24 chars; `KYW` waits.
- **`TB` / `TBX`** — read decoded **receive** text (and TX character count) / read the TX buffer.
- **`TT`** — route decoded text to the terminal (PC).
- **`DT`** — data sub-mode: `0` DATA A, `1` AFSK A, `2` FSK D, `3` PSK D.
- The `IC` / `DS` status bytes carry the mode/CW-DATA flags (full-QSK, dual-tone FSK, sync, etc.).

See [reading settings over CAT](04-reading-settings-over-cat.md) and the
[command & menu map](01-command-and-menu-map.md).

## Method & open questions

- **Confirmed (read from the image):** the Morse decode tree + send table + prosigns, the ITA2
  letters/figures tables, and the PSK31 Varicode table — all in the control MCU, all decoded
  into CSVs here.
- **Not statically readable (DSP):** the actual demod/mod — CW tone detection, RTTY FSK
  discrimination, PSK31 BPSK phase recovery and its Varicode framing on the wire — runs on the
  ADSP-21479 and needs a SHARC disassembler or a bench capture.
- **The hand-off** between the DSP (symbols) and the MCU (these tables) isn't traced: how detected
  dits/dahs, 5-bit Baudot codes, and Varicode bits cross from the DSP to the MCU's decoders. A
  `DL3` DSP-command trace (see doc 04) would show that boundary.

---

*[Back to README](../README.md)*
