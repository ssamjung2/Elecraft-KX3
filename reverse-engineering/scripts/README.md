# Ghidra scripts

These scripts reproduce the disassembly and decompilation artifacts in the parent folder
from the Elecraft KX3 **control-MCU** firmware HEX image (`fmcu0302.hex`, v03.02). Run
them from Ghidra's Script Manager against a project set up for the PIC-18 processor
(`PIC-18:LE:24:PIC-18`).

- **`Kx3Post.java`** — post-analysis export: dumps the memory-block map, then writes the
  function table (`funcs.tsv`), instruction listing (`listing.txt`), and decompilation
  (`decomp.c`).
- **`Kx3Disp.java`** — lists cross-references to data addresses (the CAT input buffer and
  character count), used while tracing the serial parser.
- **`Kx3Disp2.java`** — lists cross-references to the flash table addresses (command,
  menu, Morse tables), used to find who reads them.

## CAT tool (Python)

- **`kx3_cat.py`** — reads the KX3's menu settings over the serial port (CAT `MN`/`MP`/`MQ`)
  into a JSON **snapshot**, **diff**s two snapshots, and offers a **read-only `ER` probe**
  to help decode the raw-EEPROM command format. Needs `pyserial` (`pip install pyserial`).
  Not a Ghidra script; run it from a normal shell. See
  [docs/04-reading-settings-over-cat.md](../../docs/04-reading-settings-over-cat.md).
  Example: `python3 kx3_cat.py snapshot --port /dev/tty.usbserial-XXXX --baud 38400`

> Note: because the PIC18 uses banked/FSR-indirect data access and reads flash tables via
> `TBLPTR`, many of these xref queries legitimately return "(none)" — that absence is the
> finding, not a bug (see the [contributing guide](../../CONTRIBUTING.md)).

Output paths are hard-coded to the author's working directory; adjust them for your setup.

## License

**The code in this folder is licensed under the GNU General Public License v3.0 or later
([GPL-3.0-or-later](LICENSE)).** This is separate from the rest of the repository: the
documentation, diagrams, and original analysis (one level up and in `docs/`) are under
CC BY 4.0. See the repository [README](../../README.md) for the full picture.
