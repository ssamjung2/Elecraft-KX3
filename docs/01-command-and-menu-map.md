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
    TOK -->|buffers at ~0x0B00<br/>count 0x04F9| TERM{"terminator?<br/>; #124; ! @"}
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
menu (compare the PX3's "tech mode"). Each label also maps to a CAT menu number (`MN`) and, for most, direct `MP`/`MQ` read/write — see [Reading settings over CAT](04-reading-settings-over-cat.md) and [`menu_cat_map.csv`](../reverse-engineering/menu_cat_map.csv).

## Menu help text

Every menu item has a one-line help/description string — the text the radio shows for that
item, prefixed by its default value in parentheses. These are concatenated in flash in the
block **`0x1E1F6`–`0x1EFB9`**, stored in **reverse-alphabetical** order (mirroring the
`0x1D47B` label table), with two late-added items (`2M/4M`, `TX 2-TONE`) appended out of
order at the end. 74 entries were recovered — the full set is in
[`reverse-engineering/menu_help.txt`](../reverse-engineering/menu_help.txt).

The help lines pair cleanly with the MENU labels. A representative sample:

| MENU label | Help text (default in parentheses) |
| --- | --- |
| `AF LIM` | `(NOR) AF LIMITER THR (AGC OFF)` |
| `AGC THR` | `(5) AGC THRESHOLD; TAP 1-6 FOR OTHER AGC PARAMS` |
| `BND MAP` | `(IN) OUT=BAND UP/DN SKIPS THIS BAND` |
| `CW IAMB` | `(A) IAMBIC MODE; B=INSERT ELEMENT ON SQUEEZE RELEASE` |
| `CW WGHT` | `(1.25) KEYING WEIGHT; TAP 5 TO ENABLE CW/SSB VFO OFS; SEE MANUAL` |
| `REF CAL` | `REF OSC FREQ; TAP RATE FOR 10/100 HZ STEPS; TAP SPOT TO ZERO-BEAT A REF SIGNAL` |
| `RPT OFS` | `(600) RPTR OFFSET, KHZ (ALT SELECTS +/-/OFF)` |
| `RX NR` | `TAP 1/2/3 TO SET UP RX NR; 1=BETA, 2=DECAY, 3=MIX (WET/DRY); HOLD CLR TO RESET` |
| `TXCRNUL` | `TAP XMIT, THEN TAP 1=TXI OR 2=TXQ AND NULL TX CARRIER USING VFO A ...; PER-BAND` |
| `XV? ADR` | `(TRNX) TAP 1-9; SET XVTR ADDR (FOR KX3-2M, USE 'INT TRN0')` |

The help text also names several options and accessories by part number (`KXFL3`, `KXBC3`,
`KXPA100`, `KXPD3`, `MH3`) — a useful cross-reference when tracing the code that reads
those settings.

## The Morse character table

The CW region at `0x1D812` holds three related tables.

**The decode tree (`0x1D82B`).** Received CW is decoded through a length-indexed tree: it is
split into blocks by code length L (2^L entries each), and within a block the entry index is
the code read **little-endian** — the first element is bit 0, with dit = 0 and dah = 1. So
`.`→E, `-`→T; `..`→I, `-.`→N, `.-`→A, `--`→M; `...`→S, `-..`→D, and so on. The full decoded
map (50 defined codes) is in
[`reverse-engineering/morse_table.csv`](../reverse-engineering/morse_table.csv) — standard
ITU Morse for letters, digits, and the usual punctuation.

**The prosign map (`0x1D814`).** Seven entries pair a decoded character with its prosign
name, for display: `=`→BT, `*`→SK, `(`→KN, `+`→AR, `%`→AS, `!`→VE, `_`→AA.

**The send/alphabet table (`0x1D919`).** `-ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789*+/@_` — the
character set used on the send side (keyer and canned messages), distinct from the decode
tree above.

## The KXPA100 amplifier link

When an Elecraft **KXPA100** 100 W amplifier is attached, the KX3 MCU controls and monitors it
over the control cable using the amplifier's own **`^`-prefixed** serial protocol (distinct
from the KX3's CAT commands). The firmware carries the command strings it sends; the confirmed
set — cross-checked against the KXPA100 Serial Command Reference — is in
[`reverse-engineering/kxpa100_commands.csv`](../reverse-engineering/kxpa100_commands.csv).

- **Monitoring:** `^PF` (forward power), `^TM` (heat-sink temperature), `^FL` (fault; `^FLC`
  clears the fault LED), `^TP` (tune poll), `^RV` (amp firmware revision).
- **Control:** `^OP0`/`^OP1` (standby/operate), `^BN` (band), `^AN1`/`^AN2` (antenna), `^AT`
  (attenuator), `^MD` (ATU mode: auto/bypass/manual), `^FT` (ATU full-search tune), `^TU` (ATU
  installed), `^EM` (erase ATU memory).

The amplifier's fault vocabulary also appears in the image (`PA ALC+`, `TXa 5V+`, `TX TMP+`,
`XFAULT`, `LO SPPLY`, `HI CUR` …), so the KX3 surfaces KXPA100 faults on its own display. This
is the same pattern as the PX3 link — a short, documented inter-device command set over a
serial control line.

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

A separate block at **`0x1E0D2`–`0x1E178`** holds the **protection-action** strings — the
graduated responses to over-current and over-temperature: `TX HiCur->3W`, `TX HiCur->5W`,
`TX HiCur->Exit TX`, `RX HiCur->Pwr OFF`, `RX HiCur->AF Gain Drop`, `HiTemp->Pwr OFF`,
`HiTemp->5W`, `HiTemp->Exit TX`, with the short banners `HI CUR`, `HI TEMP`, and `PENDING`.
They show the KX3 folding back power, dropping gain, or shutting down as current or
temperature climbs.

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

## How CAT commands are dispatched: a 25-command fast path

The host serial port (USART1) feeds a CAT parser that accumulates a two-letter command, its
optional argument, and the `;` terminator. Dispatch is **two-tier**:

**Tier 1 — a 25-command fast table.** A table at `0x1DA53` in the MCU's data region holds 25
two-letter command codes as raw ASCII, back to back:

> `IF FA FB FR FT PA RA AN GT NB KS PC FW AG RG IS DT MG CP LN SB RT RO MD BW`

Immediately after the 50 bytes of command codes sits a **per-command bit-flag array** (`40 80 20 10
01 02 08 04 …`, single-bit masks in a fixed order) — one property bit per command, packed eight to a
byte. Like the other MCU tables (Morse at `0x1D82B`, Varicode at `0x1CA82`), the parser reaches this
table through a 24-bit program-memory pointer built in scratch registers (`0x49`–`0x4D`) and read
with the table-pointer unit. Full list: [`cat_fast_table.csv`](../reverse-engineering/cat_fast_table.csv).

What stands out is *which* 25 commands these are: frequency and VFO (`IF FA FB FR FT`), mode and
filter (`MD BW FW IS DT`), the gains (`AG RG MG PC`), and the front-end/DSP controls (`PA RA AN GT
NB CP`), plus RIT and sub-RX. These are exactly the **real-time, frequently-polled operating
parameters** — the set a panadapter, logger, or contest macro reads or writes continuously. The
[PX3 serial bridge](https://github.com/ssamjung2/Elecraft-PX3) polls this same hot set (`IF`, `FA`,
`MD`, …). So the fast table is best understood as the firmware's **hot-command cache**, keeping the
high-traffic commands off the slower general path.

**Tier 2 — the general command set.** Every other CAT command is handled off the fast path. The
non-tabled commands dispatch through a **computed/index path** rather than a readable chain of
two-letter comparisons, so a clean 1:1 static enumeration of them from the decompile isn't
practical. The authoritative list of the full command set is Elecraft's *K3/KX3/KX2 Programmer's
Reference* — this project doesn't reproduce it; it documents the firmware's **dispatch structure**,
not the command catalogue.

(For contrast: the front-panel key/event handler, `FUN_CODE_00fdaa`, *is* a large explicit
switch — but it dispatches key and tap/hold **event codes**, e.g. `0x10`/`0x1C`/`0x1D`, not CAT
commands. It's a separate mechanism and shouldn't be mistaken for the CAT parser.)
