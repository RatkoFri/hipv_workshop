///////////////////////////////////////////////////////////////////////
// extend
//
// Purpose: Immediate extension unit. Assembles and sign-extends the
//          immediate from the instruction word for the five RV32I
//          formats (I, S, B, U, J), selected by ImmSrcD.
//          Exercise 2, Step 1: complete the S, B, J and U formats.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module extend (input  logic [31:7] InstrD,
               input  logic [2:0]  ImmSrcD,
               output logic [31:0] ImmExtD);

  import hipv_pkg::*;

  // Step 1: one case item per format, from the immediate table in the README
  //   I (given): imm[11:0] is in the top 12 bits; sign-extend from bit 31
  //   S: imm[11:5] and imm[4:0] are in two separate fields
  //   B: like S, but the bits are shuffled and imm[0] is always 0
  //   J: 20 bits, shuffled, imm[0] is always 0
  //   U: the top 20 bits, the low 12 bits are 0 (no sign extension needed)
  // TODO: add the case items for IMM_S, IMM_B, IMM_J and IMM_U
  always_comb
    case (ImmSrcD)
      IMM_I:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:20]};
      default: ImmExtD = 32'b0;
    endcase

endmodule
