///////////////////////////////////////////////////////////////////////
// k16imm
//
// Purpose: Book example for chapter 7. Immediate extension for K16, a
//          made-up 16-bit instruction set with two immediate formats:
//            I: imm[7:0] = Instr[7:0]             (sign bit Instr[7])
//            S: imm[3:0] = Instr[11:8]            (sign bit Instr[11])
//          Both are sign-extended to 16 bits.
///////////////////////////////////////////////////////////////////////

module k16imm (input  logic [15:0] Instr,
               input  logic        ImmSel,    // 0: I format, 1: S format
               output logic [15:0] ImmExt);

  // ANCHOR: extend
  always_comb
    case (ImmSel)
      1'b0:    ImmExt = {{8{Instr[7]}}, Instr[7:0]};     // I: 8 bits
      default: ImmExt = {{12{Instr[11]}}, Instr[11:8]};  // S: 4 bits
    endcase
  // ANCHOR_END: extend

endmodule
