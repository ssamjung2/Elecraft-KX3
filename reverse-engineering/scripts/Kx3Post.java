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
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import java.io.*;
public class Kx3Post extends GhidraScript{
 public void run() throws Exception{
  for(MemoryBlock b:currentProgram.getMemory().getBlocks())
    println("BLK "+b.getName()+" "+b.getStart()+".."+b.getEnd()+" size=0x"+Long.toHexString(b.getSize())+" x="+b.isExecute());
  PrintWriter f=new PrintWriter("/home/claude/kx3/funcs.tsv"),l=new PrintWriter("/home/claude/kx3/listing.txt"),c=new PrintWriter("/home/claude/kx3/decomp.c");
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);int n=0,bad=0;long cov=0;
  for(Function x:currentProgram.getFunctionManager().getFunctions(true)){n++;
   StringBuilder cs=new StringBuilder();for(Function y:x.getCalledFunctions(monitor))cs.append(y.getEntryPoint()).append(' ');
   int cr=x.getCallingFunctions(monitor).size();cov+=x.getBody().getNumAddresses();
   f.println(x.getEntryPoint()+"\t"+x.getName()+"\t"+x.getBody().getNumAddresses()+"\t"+cr+"\t"+cs);
   DecompileResults r=d.decompileFunction(x,30,monitor);
   if(r.getDecompiledFunction()!=null)c.println("// @"+x.getEntryPoint()+"\n"+r.getDecompiledFunction().getC());else bad++;}
  for(Instruction i:currentProgram.getListing().getInstructions(true))l.println(i.getAddress()+"\t"+i);
  f.close();l.close();c.close();
  println("RESULT functions="+n+" decompile_failed="+bad+" code_bytes="+cov);
 }}
