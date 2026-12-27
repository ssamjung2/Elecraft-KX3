/*
 * KX3 firmware reverse-engineering: Ghidra analysis script.
 * Copyright (C) 2026 KW9D <https://github.com/ssamjung2>
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * This program is free software: you can redistribute it and/or modify it
 * under the terms of the GNU General Public License as published by the Free
 * Software Foundation, either version 3 of the License, or (at your option)
 * any later version. See the LICENSE file in this directory for the full text.
 */

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.listing.*;
public class Kx3Disp2 extends GhidraScript{
 AddressSpace cs;
 void refs(long a,String nm) throws Exception{
  println("--- xrefs to CODE 0x"+Long.toHexString(a)+" ("+nm+") ---");
  ReferenceIterator ri=currentProgram.getReferenceManager().getReferencesTo(cs.getAddress(a));
  int n=0; while(ri.hasNext()){Reference r=ri.next();Address fa=r.getFromAddress();Function fn=getFunctionContaining(fa);
   println("  "+fa+" ["+r.getReferenceType()+"] in "+(fn!=null?fn.getEntryPoint().toString():"?")); n++;}
  if(n==0) println("  (none)");
 }
 public void run() throws Exception{
  cs=currentProgram.getAddressFactory().getAddressSpace("CODE");
  for(long a: new long[]{0x1da52L,0x1da50L,0x1da86L,0x1daa0L,0x1d47bL,0x1d812L}) refs(a,"table");
  // also: any instruction that loads immediate 0xda (TBLPTRH for 0x1daXX) near a 0x1d/0x52
  println("=== listing lines with TBLPTR or 0xda immediate (sample) ===");
 }}
