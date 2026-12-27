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
public class Kx3Disp extends GhidraScript{
 AddressSpace ds;
 void refs(long a) throws Exception{
  println("--- xrefs to data 0x"+Long.toHexString(a)+" ---");
  ReferenceIterator ri=currentProgram.getReferenceManager().getReferencesTo(ds.getAddress(a));
  int n=0;
  while(ri.hasNext()){Reference r=ri.next();Address fa=r.getFromAddress();Function fn=getFunctionContaining(fa);
   Instruction ins=getInstructionAt(fa);
   println("  "+fa+" "+(ins!=null?ins.toString():"")+" ["+r.getReferenceType()+"] in "+(fn!=null?fn.getEntryPoint().toString():"?")); n++;}
  if(n==0) println("  (none)");
 }
 public void run() throws Exception{
  for(AddressSpace s:currentProgram.getAddressFactory().getAddressSpaces()) println("SPACE "+s.getName());
  ds=currentProgram.getAddressFactory().getAddressSpace("DATA");
  if(ds==null) ds=currentProgram.getAddressFactory().getAddressSpace("RAM");
  if(ds==null){ for(AddressSpace s:currentProgram.getAddressFactory().getAddressSpaces()){ if(s.isMemorySpace() && !s.getName().equalsIgnoreCase("CODE")){ ds=s; break; } } }
  println("using: "+ds.getName());
  refs(0x4f9L); refs(0xb00L); refs(0xb01L);
 }}
