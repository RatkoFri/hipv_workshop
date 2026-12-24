///////////////////////////////////////////////////////////////////////
// counterbeh
//
// Purpose: Parameterized up-counter with synchronous reset and enable,
//          written in behavioral style. Same ports and behavior as
//          counter, which is built structurally from flopenr and adder.
//          Exercise 0, Step 2: write the behavioral description.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module counterbeh #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  // Step 2: one always_ff block that describes the same register
  //   on a rising clock edge: reset clears Count to 0; otherwise, while en is
  //   high, Count goes up by one; otherwise Count keeps its value
  // TODO: write the always_ff block, then delete the default assignment below
  assign Count = '0;

endmodule
