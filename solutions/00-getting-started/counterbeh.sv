///////////////////////////////////////////////////////////////////////
// counterbeh
//
// Purpose: Parameterized up-counter with synchronous reset and enable,
//          written in behavioral style. Same ports and behavior as
//          counter, which is built structurally from flopenr and adder.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module counterbeh #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  always_ff @(posedge clk)
    if (reset)   Count <= '0;
    else if (en) Count <= Count + WIDTH'(1);

endmodule
