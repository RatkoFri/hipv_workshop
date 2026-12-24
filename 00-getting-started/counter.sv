///////////////////////////////////////////////////////////////////////
// counter
//
// Purpose: Parameterized up-counter with synchronous reset and enable.
//          Count increments by one every cycle En is high and wraps
//          at 2^WIDTH. Built from flopenr and adder.
//          Exercise 0, Step 1: complete the structural description.
// Author:  Ratko Pilipovic
// Date:    24 November 2026
///////////////////////////////////////////////////////////////////////

module counter #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  logic [WIDTH-1:0] Next;

  // Step 1: structural counter, two blocks from hipv/rtl/generic
  //   incr:   combinational, computes the next value, Next = Count + 1
  //   cntreg: the register that holds Count; it loads Next on a rising clock
  //           edge while en is high, and clears to 0 on reset
  // TODO: instantiate both blocks with named port connections (.Port(Signal)),
  //       then delete the two default assignments below
  assign Next  = '0;
  assign Count = '0;

endmodule
