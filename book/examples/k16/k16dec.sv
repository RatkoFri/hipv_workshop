///////////////////////////////////////////////////////////////////////
// k16dec
//
// Purpose: Book example for chapter 7. Control decoder for K16, a
//          made-up 16-bit instruction set with four instructions:
//            0000 add  rd, rs1, rs2    R format
//            0001 addi rd, imm8        I format
//            0010 ld   rd, imm8        I format, rd = mem[imm8]
//            0011 st   rs2, imm4(rs1)  S format, mem[rs1 + imm4] = rs2
//          Every other opcode decodes as a nop.
///////////////////////////////////////////////////////////////////////

module k16dec (input  logic [3:0] Op,
               output logic       RegWrite, ImmSel, SrcB, MemWrite, ResultSel);

  logic [4:0] Controls;

  // ANCHOR: table
  assign {RegWrite, ImmSel, SrcB, MemWrite, ResultSel} = Controls;

  //                         RegWr ImmSel SrcB  MemWr Result
  always_comb
    case (Op)
      4'b0000: Controls = {1'b1, 1'b0, 1'b0, 1'b0, 1'b0};  // add
      4'b0001: Controls = {1'b1, 1'b0, 1'b1, 1'b0, 1'b0};  // addi
      4'b0010: Controls = {1'b1, 1'b0, 1'b1, 1'b0, 1'b1};  // ld
      4'b0011: Controls = {1'b0, 1'b1, 1'b1, 1'b1, 1'b0};  // st
      default: Controls = 5'b0;                            // nop
    endcase
  // ANCHOR_END: table

endmodule
