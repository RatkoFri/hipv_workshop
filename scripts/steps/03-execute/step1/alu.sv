///////////////////////////////////////////////////////////////////////
// alu
//
// Purpose: Arithmetic-logic unit for the HIPV core. Implements the
//          ten RV32I integer operations selected by ALUControl
//          (encoding in hipv_pkg). Shift amount is B[4:0].
//          Exercise 3, Steps 1 and 2: ADD and SUB are given.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module alu (input  logic [31:0] A, B,
            input  logic [3:0]  ALUControl,
            output logic [31:0] Y);

  import hipv_pkg::*;

  // Step 1: AND, OR, XOR and the logical shifts SLL, SRL
  //   the shift amount is the low five bits of B
  // Step 2: SLT, SLTU (1 if A < B, else 0) and SRA (arithmetic shift right):
  //   SLT and SRA treat the operands as signed, SLTU as unsigned
  // TODO: add one case item per operation (names in hipv/config/hipv_pkg.sv)
  always_comb
    case (ALUControl)
      ALU_ADD:  Y = A + B;
      ALU_SUB:  Y = A - B;
      ALU_SLL:  Y = A << B[4:0];
      ALU_XOR:  Y = A ^ B;
      ALU_SRL:  Y = A >> B[4:0];
      ALU_OR:   Y = A | B;
      ALU_AND:  Y = A & B;
      default:  Y = 32'b0;
    endcase

endmodule
