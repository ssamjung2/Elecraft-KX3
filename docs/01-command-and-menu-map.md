# Command & menu map

> **Status:** Static analysis of the control MCU image `fmcu0302.hex` (v03.02). The
> tables below were read directly from flash; the serial-parser addresses are confirmed
> from disassembly. The per-command *handler* bodies are **not** yet mapped (see
> [Method & open questions](#method--open-questions)).

Everything the operator drives — CAT commands from a PC or the PX3, and the front-panel
MENU — is handled on the PIC18 control MCU. This doc maps the parser, the command-code
table, and the large block of human-readable tables in flash (`0x1D4xx`–`0x1F2xx`).

## At a glance

```mermaid
flowchart TD
    RX[Serial bytes in] --> TOK[CAT tokenizer<br/>FUN_CODE_000BC0 / ~0x000EAE]
    TOK -->|buffers at ~0x0B00<br/>count 0x04F9| TERM{terminator?<br/>; | ! @}
    TERM -->|yes| LOOK[Match 2-letter code<br/>against table 0x1DA53]
    LOOK --> ATTR[Attribute bits<br/>0x1DA86]
    LOOK --> OFS[Text/format offset<br/>0x1DAA0]
    LOOK --> DISP[Handler<br/>reached via computed TBLPTR<br/>· not yet traced]
    MENU[Front panel MENU] --> LBL[MENU label table<br/>0x1D47B]
    LBL --> HELP[Menu help text<br/>0x1E30D+]
```

## The CAT serial parser

The KX3 speaks the shared Elecraft CAT protocol (the K3/KX3 command set; commands are
two letters, often with a value, terminated by `;`). On the MCU:

- **Tokenizer:** `FUN_CODE_000BC0`, with the terminator/dispatch logic around
  `~0x000EAE`.
- **Input buffer:** approximately `0x0B00` in data RAM; a running character count is kept
  at `0x04F9`.
- **Terminators:** the parser breaks on `;` `|` `!` `@`. The `;` is the standard CAT
  terminator; `@` also appears as the terminator entry at the end of the command-code
  table (below) and is associated with the DSP/passthrough path.

## The command-code table

At **`0x1DA53`** is a packed table of **25 two-letter CAT command codes**, followed by an
`@` terminator byte:

```
IF FA FB FR FT PA RA AN GT NB KS PC FW AG RG IS DT MG CP LN SB RT RO MD BW
```

These are a coherent subset of the full K3/KX3 CAT set — frequency/VFO (`FA` `FB` `FR`
`FT`), mode and bandwidth (`MD` `BW`), gain and AGC (`AG` `RG` `GT`), the `IF`
information response, preamp/attenuator (`PA` `RA`), noise blanker (`NB`), and so on. The
remaining ~65 published CAT commands are handled elsewhere (not in this table).

Two **parallel tables** are aligned with the command codes:

| Table | Address | Width | Apparent role |
| --- | --- | --- | --- |
| Command codes | `0x1DA53` | 2 bytes | The two-letter ASCII code. |
| Attribute bitmask | `0x1DA86` | 1 byte | Per-command attribute/flags bits (recurring pattern `80 20 10 01 02 08 04 40`). **Reasoned.** |
| Offset table | `0x1DAA0` | 2 bytes (LE) | Per-command offset into a descriptor/handler region; values climb steadily (`0x029E`, `0x02B5`, `0x02CF`, …, deltas ~23–52 bytes). **Reasoned.** |

The exact targets of the offset table and the precise meaning of each attribute bit are
not yet pinned down — see the open questions.

## The MENU label table

At **`0x1D47B`** is the front-panel MENU, stored as a packed block of fixed-field labels
— the entries a KX3 owner sees when scrolling the menu. The full set (≈73 entries):

```
ACC2 IO   AF LIM    AFX MD    AGC MD    AGC SPD   AGC THR   ALARM     AM MODE
ATU       DATA      ATU MD    AUTOINF   AUTOOFF   BAT CHG   BAT MIN   BKLIGHT
BND MAP   COR LVL   CW IAMB   CW KEY1   CW KEY2   CW WGHT   DUAL RX   FM DEV
FM MODE   FW REVS   LCDTEST   LED BRT   MACRO 1   MICBIAS   MIC BTN   MSG RPT
PA MODE   PBT SSB   PREAMP    REF CAL   RPT OFS   RS232     RX EQ     RX I/Q
RX ISO    RX NR     RXSBNUL   RX SHFT   RX XFIL   SER NUM   SMTR MD   SW TEST
SW TONE   TECH MD   TIME      TUN PWR   TX BIAS   TXCRNUL   TX DLY    TX EQ
TX ESSB   TX GAIN   TX GATE   TXSBNUL   VFO CRS   VFO CTS   VFO NR    VFO OFS
VOX GN    VOX INH   WATTMTR   XV? ON    XV? RF    XV? IF    XV? PWR   XV? OFS
XV? ADR
```

The `XV? …` block is the transverter sub-menu. `TECH MD` is the hidden technician/service
menu (compare the PX3's "tech mode").

## Menu help text

Each menu item has descriptive help text, concatenated in flash from about **`0x1E30D`**
onward. These are the one-line descriptions the radio shows. A few read directly from the
image (illustrative, confirmed bytes):

- `(600) RPTR OFFSET, KHZ (ALT SELECTS +/-/OFF)` — repeater offset
- `(FUNC) ASSIGNS PF1-PF2 TO MACROS SET UP USING KX3 UTILITY`
- `(HAND) SELECT KXPD3'S LEFT PADDLE FUNC, OR HANDKEY`
- `(NOT INST) TO START CHARGE, SELECT TIME; REQUIRES NIMH BATT AND KXBC3`
- `SET XVTR ADDR (FOR KX3-2M, USE 'INT TRN0')`
- `KX3 SERIAL #`

## The Morse character table

At **`0x1D812`** is the keyer/CW character table. The ordering is the classic Morse
binary-tree layout — reading by increasing dit/dah length gives
`E T I N A M S D R G U K W O H B L Z F C P …` — alongside the full alphabet block at
`0x1D919` (`-ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789*+/@_`) and the prosigns `BT` `SK` `KN`
`AR` `AS` `VE` `AA`. This is both the CW **decode** lookup and the **send** source for
canned messages.

## Status & fault strings

At **`0x1F008`** is a block of 7–8 character status/fault labels shown on the display:

| String | Meaning (reasoned) |
| --- | --- |
| `RX THR1` | Receive threshold / state |
| `TX ONLY` | Transmit-only condition |
| `DEC OFF` | Decoder off |
| `BAT@ERR` | Battery error |
| `SYS@FLT` | System fault |
| `LO@SPPLY` | Low supply voltage |
| `NQT0>40C` | Temperature warning (not > 40 °C) |

Immediately after are the transmit **power-level** labels `320 240 160 080 040 020 010
005` (deci-watts: 32.0 W down to 0.5 W).

## Method & open questions

**Confirmed (read from the image):**
- The two-letter command-code table at `0x1DA53` (25 codes + `@`).
- The MENU label block at `0x1D47B`.
- The Morse table at `0x1D812` and the status strings at `0x1F008`.
- The CAT tokenizer at `FUN_CODE_000BC0` / `~0x000EAE`, buffer `~0x0B00`, count `0x04F9`,
  terminators `; | ! @`.

**Reasoned (structure, not watertight):**
- `0x1DA86` as a per-command attribute bitmask and `0x1DAA0` as a per-command
  offset table. Their alignment with the command codes is clear; their exact targets are
  not.

**Not yet traced / bench-tier:**
- **The command → handler dispatch.** The MCU loads the table pointer into `TBLPTR` from a
  RAM pointer pair (`0x0980`/`0x0981`) via a generic flash-read helper (seen at
  `CODE:000548`/`00054C`), i.e. the table address is *computed at runtime*, not a static
  pointer table. Mapping each command to its handler body needs the dispatch comparison
  logic traced through PIC18 computed pointers.
- Whether the ~65 CAT commands **not** in the `0x1DA53` table are handled by a second
  table or a comparison tree.
- Binding each `0x1DA86` attribute bit and each `0x1DAA0` offset to a concrete meaning.

---

*Next: [DSP & open questions →](02-dsp-and-open-questions.md) · [Back to README](../README.md)*
