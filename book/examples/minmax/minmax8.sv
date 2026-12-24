///////////////////////////////////////////////////////////////////////
// minmax8
//
// Purpose: Book example for chapter 8. Minimum or maximum of two 8-bit
//          numbers, read as signed or as unsigned:
//            Op = 00: signed min    01: signed max
//                 10: unsigned min  11: unsigned max
///////////////////////////////////////////////////////////////////////

module minmax8 (input  logic [7:0] A, B,
                input  logic [1:0] Op,
                output logic [7:0] Y);

  // ANCHOR: compare
  logic LessS, LessU;

  assign LessS = $signed(A) < $signed(B);  // both operands signed
  assign LessU = A < B;                    // logic [7:0] is unsigned
  // ANCHOR_END: compare

  // ANCHOR: select
  always_comb
    case (Op)
      2'b00:   Y = LessS ? A : B;   // signed min
      2'b01:   Y = LessS ? B : A;   // signed max
      2'b10:   Y = LessU ? A : B;   // unsigned min
      default: Y = LessU ? B : A;   // unsigned max
    endcase
  // ANCHOR_END: select

endmodule
