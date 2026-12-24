///////////////////////////////////////////////////////////////////////
// countermod
//
// Purpose: Modulo-N up-counter with synchronous reset and enable.
//          Count runs 0, 1, ..., MAX-1 and then starts again at 0.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module countermod #(parameter WIDTH = 8, MAX = 10) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  logic Last;

  assign Last = (Count == WIDTH'(MAX - 1));

  always_ff @(posedge clk)
    if (reset)     Count <= '0;
    else if (en)
      if (Last)    Count <= '0;
      else         Count <= Count + WIDTH'(1);

endmodule
