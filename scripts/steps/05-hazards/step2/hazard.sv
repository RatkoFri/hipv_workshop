///////////////////////////////////////////////////////////////////////
// hazard
//
// Purpose: Hazard unit for the HIPV core. Pure forwarding logic:
//          selects the Execute operands from the M stage (newest),
//          the W stage, or the D/E register (no dependency). x0 is
//          never forwarded.
//          No stall outputs are needed: the elastic valid/ready
//          handshake covers the classic load-use case. A load holds
//          the Memory stage (ReadyM = 0) until its data is available,
//          the dependent instruction waits in Execute, and
//          ForwardDataM then supplies the load data.
//          RegWriteM/RegWriteW inputs must already be qualified with
//          the stage valid bits (the LSU and WBU outputs are).
//          Exercise 5, Steps 1 to 3.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module hazard (input  logic [4:0] Rs1E, Rs2E,
               input  logic [4:0] RdM, RdW,
               input  logic       RegWriteM, RegWriteW,
               output logic [1:0] ForwardAE, ForwardBE);

  import hipv_pkg::*;

  // Step 1: forward from Memory when the instruction in M writes the register
  //   that Execute reads
  // Step 2: otherwise forward from Writeback, under the same condition;
  //   M holds the newer value, so it has priority
  // Step 3: x0 is never forwarded
  // Each operand (rs1 -> ForwardAE, rs2 -> ForwardBE) has its own logic.
  // FWD_RF, FWD_WB and FWD_MEM are in hipv_pkg.
  // TODO: replace the two defaults
  always_comb
    if (RegWriteM & (Rs1E == RdM)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW)) ForwardAE = FWD_WB;
    else ForwardAE = FWD_RF;

  always_comb
    if (RegWriteM & (Rs2E == RdM)) ForwardBE = FWD_MEM;
    else if (RegWriteW & (Rs2E == RdW)) ForwardBE = FWD_WB;
    else ForwardBE = FWD_RF;

endmodule
