///////////////////////////////////////////////////////////////////////
// branchcmp
//
// Purpose: Branch comparator. Evaluates the RV32I branch condition
//          selected by funct3 on the (forwarded) register operands,
//          independently of the ALU.
//          Exercise 3, Step 3.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module branchcmp (input  logic [31:0] A, B,
                  input  logic [2:0]  Funct3E,
                  output logic        TakenE);

  // Step 3: TakenE is 1 when the branch selected by funct3 is taken
  //   000 beq, 001 bne, 100 blt, 101 bge (signed), 110 bltu, 111 bgeu (unsigned);
  //   the other two encodings are reserved: never taken
  // TODO: replace the constant
  assign TakenE = 1'b0;

endmodule
