#!/usr/bin/env python3
# KX3/K3 CAT settings dump & diff tool.
# Copyright (C) 2026 KW9D <https://github.com/ssamjung2>
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version. See the LICENSE file in this directory for the full text.
#
# Reads the KX3's menu settings over CAT (MN/MP/MQ) to produce a JSON snapshot,
# diffs two snapshots, and offers a READ-ONLY ER probe to help decode the raw
# EEPROM command format. Needs pyserial:  pip install pyserial
#
# Set the radio's serial rate in MENU:RS232 and pass the same --baud here
# (4800/9600/19200/38400). The KX3's CAT port is ACC1 (KXUSB/KXSER cable).

import argparse, json, sys, time, datetime

# label -> (MN number, access) ; access: "mp", "mq", or "ro" (read via DS/UP-DN only).
# Sourced from menu_cat_map.csv (Pgmrs Ref G5 Table 6). Sweep still covers 0..147.
MENU = {
    "ALARM":(0,"mp"),"CW IAMB":(1,"mp"),"MSG RPT":(5,"mp"),"RPT OFS":(7,"mp"),
    "RX EQ":(8,"ro"),"TX EQ":(9,"ro"),"VOX GN":(10,"mp"),"CW WGHT":(12,"mp"),
    "2 TONE":(13,"ro"),"TX DLY":(16,"mp"),"FM MODE":(18,"mp"),"FM DEV":(21,"mp"),
    "ATU MD":(23,"mp"),"BAT MIN":(24,"mp"),"SER NUM":(26,"ro"),"FW REVS":(28,"ro"),
    "AUTOINF":(45,"mp"),"AF LIM":(47,"mp"),"LCD TST":(52,"ro"),"RS232":(57,"ro"),
    "TUN PWR":(58,"mp"),"SMTR MD":(60,"mp"),"REF CAL":(62,"ro"),"SW TEST":(70,"ro"),
    "SW TONE":(71,"mp"),"TECH MD":(72,"mp"),"TIME":(73,"ro"),"AGC THR":(74,"mp"),
    "BND MAP":(76,"mp"),"MIC BTN":(82,"mp"),"VFO CTS":(84,"mp"),"VFO OFS":(87,"mp"),
    "WATTMTR":(88,"mp"),"XV? ON":(89,"ro"),"XV? RF":(90,"ro"),"XV? IF":(91,"ro"),
    "XV? PWR":(92,"ro"),"XV? OFS":(93,"ro"),"XV? ADR":(94,"ro"),"TX ESSB":(96,"mp"),
    "TX GATE":(101,"mp"),"VFO CRS":(104,"mp"),"AFX MD":(105,"mp"),"MACRO x":(110,"ro"),
    "ATU DATA":(112,"mp"),"VFO NR":(119,"mp"),"CW KEY1":(120,"mp"),"CW KEY2":(121,"mp"),
    "VOX INH":(122,"mp"),"RX I/Q":(123,"mp"),"RX ISO":(124,"mp"),"RXSBNUL":(125,"mp"),
    "AM MODE":(126,"mp"),"TXSBNUL":(127,"mp"),"AGC MD":(128,"mp"),"AGC SPD":(129,"mp"),
    "TX BIAS":(130,"ro"),"TX GAIN":(131,"ro"),"TXCRNUL":(132,"mq"),"AUTOOFF":(133,"mp"),
    "RX XFIL":(134,"mp"),"MICBIAS":(135,"mp"),"PREAMP":(136,"mp"),"BAT CHG":(137,"mp"),
    "BKLIGHT":(138,"mp"),"COR LVL":(139,"mp"),"DUAL RX":(140,"mp"),"ACC2 IO":(141,"mp"),
    "RX SHFT":(142,"mp"),"RX NR":(143,"mp"),"PBT SSB":(144,"mp"),"LED BRT":(145,"mp"),
    "PA MODE":(146,"mp"),"2M MODE":(147,"mp"),
}
MN_TO_LABEL = {mn: lbl for lbl, (mn, _) in MENU.items()}
# Context GETs captured alongside the menu sweep (identity / revisions / state).
CONTEXT = ["ID;", "OM;", "RVM;", "RVD;", "RVA;", "RVR;", "RVF;", "IF;", "DT;"]


def open_port(port, baud, timeout=0.4):
    try:
        import serial
    except ImportError:
        sys.exit("pyserial not installed:  pip install pyserial")
    return serial.Serial(port, baud, timeout=timeout)


def xfer(ser, cmd, settle=0.05, read_timeout=0.4):
    """Send a CAT command, return the response up to and including ';' (or '' )."""
    ser.reset_input_buffer()
    ser.write(cmd.encode("ascii"))
    time.sleep(settle)
    buf = b""
    deadline = time.time() + read_timeout
    while time.time() < deadline:
        n = ser.read(64)
        if n:
            buf += n
            if b";" in buf:
                break
            deadline = time.time() + read_timeout
    return buf.decode("ascii", "replace").strip()


def cmd_snapshot(args):
    ser = open_port(args.port, args.baud)
    meta = {"tool": "kx3_cat.py", "when": datetime.datetime.now().isoformat(timespec="seconds"),
            "port": args.port, "baud": args.baud}
    ident = xfer(ser, "ID;")
    meta["id"] = ident
    print(f"connected: ID -> {ident!r}", file=sys.stderr)
    context = {c: xfer(ser, c) for c in CONTEXT}
    settings = {}
    try:
        for mn in range(0, 148):
            lbl = MN_TO_LABEL.get(mn, f"MN{mn:03d}")
            acc = MENU.get(lbl, (mn, "mp"))[1]
            xfer(ser, f"MN{mn:03d};")                 # select entry (SET, no response)
            getcmd = "MQ;" if acc == "mq" else "MP;"
            resp = xfer(ser, getcmd)
            settings[lbl] = {"mn": mn, "resp": resp}
            flag = "" if resp and resp != "?;" else "  (no MP)"
            print(f"  MN{mn:03d} {lbl:<9} {resp!r}{flag}", file=sys.stderr)
    finally:
        xfer(ser, "MN255;")                           # exit menu
        ser.close()
    out = {"meta": meta, "context": context, "settings": settings}
    path = args.out or f"kx3-snapshot-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {path}  ({sum(1 for s in settings.values() if s['resp'] and s['resp']!='?;')} values read)")


def cmd_diff(args):
    a = json.load(open(args.file_a)); b = json.load(open(args.file_b))
    sa, sb = a["settings"], b["settings"]
    print(f"A: {a['meta'].get('when')}   B: {b['meta'].get('when')}\n")
    changed = 0
    for lbl in sorted(set(sa) | set(sb)):
        va = sa.get(lbl, {}).get("resp"); vb = sb.get(lbl, {}).get("resp")
        if va != vb:
            mn = (sb.get(lbl) or sa.get(lbl)).get("mn")
            print(f"  {lbl:<9} MN{mn:03d}:  {va!r}  ->  {vb!r}")
            changed += 1
    ca, cb = a.get("context", {}), b.get("context", {})
    for k in sorted(set(ca) | set(cb)):
        if ca.get(k) != cb.get(k):
            print(f"  [ctx] {k:<5}  {ca.get(k)!r}  ->  {cb.get(k)!r}")
    print(f"\n{changed} menu value(s) changed.")


def cmd_er_probe(args):
    print("=" * 70)
    print("ER PROBE  —  READ-ONLY.  This sends only 'ER' (read) variants, never 'EW'")
    print("(write), so it cannot modify the radio. Still: take an MN/MP snapshot first")
    print("as a backup, and stop if the radio behaves oddly.")
    print("=" * 70)
    if input("Type 'yes' to proceed: ").strip().lower() != "yes":
        sys.exit("aborted.")
    ser = open_port(args.port, args.baud, timeout=0.6)
    # Candidate ER read formats to characterise the response. Addresses kept low
    # and small counts only. Adjust/extend once the first responses reveal the shape.
    probes = [
        "ER;", "ER0;", "ER00;", "ER000;",
        "ER0000;", "ER00000;",
        "ER0000001;",            # addr(?) + len(?) styles
        "ER00000001;",
        "ER 0;", "ER 0000;",
        "ERR;",                  # sanity: malformed -> expect '?;'
    ]
    log = []
    for p in probes:
        r = xfer(ser, p, settle=0.08, read_timeout=0.6)
        log.append({"cmd": p, "resp": r})
        print(f"  {p:<14} -> {r!r}")
    ser.close()
    path = args.out or f"kx3-er-probe-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    json.dump(log, open(path, "w"), indent=2)
    print(f"\nwrote {path} — send this back to decode the ER format.")


def cmd_raw(args):
    ser = open_port(args.port, args.baud)
    print(repr(xfer(ser, args.cmd)))
    ser.close()


def main():
    ap = argparse.ArgumentParser(description="KX3/K3 CAT settings dump & diff tool")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("snapshot", "er-probe"):
        p = sub.add_parser(name)
        p.add_argument("--port", required=True, help="serial device, e.g. /dev/tty.usbserial-XXXX or COM3")
        p.add_argument("--baud", type=int, default=38400, help="must match MENU:RS232 (default 38400)")
        p.add_argument("--out", help="output file (default: timestamped)")
    d = sub.add_parser("diff"); d.add_argument("file_a"); d.add_argument("file_b")
    r = sub.add_parser("raw")
    r.add_argument("--port", required=True); r.add_argument("--baud", type=int, default=38400)
    r.add_argument("--cmd", required=True, help='single CAT command incl. ";", e.g. "RVM;"')
    args = ap.parse_args()
    {"snapshot": cmd_snapshot, "diff": cmd_diff, "er-probe": cmd_er_probe, "raw": cmd_raw}[args.cmd](args)


if __name__ == "__main__":
    main()
