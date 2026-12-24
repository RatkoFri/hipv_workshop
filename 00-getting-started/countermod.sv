///////////////////////////////////////////////////////////////////////
// countermod
//
// Purpose: Modulo-N up-counter with synchronous reset and enable.
//          Count runs 0, 1, ..., MAX-1 and then starts again at 0.
//          Exercise 0, Challenge.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module countermod #(parameter WIDTH = 8, MAX = 10) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  // Challenge: like counterbeh, but after MAX-1 the next value is 0
  // TODO: write the counter, then delete the default assignment below
  assign Count = '0;

endmodule
