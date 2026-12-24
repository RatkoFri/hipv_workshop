///////////////////////////////////////////////////////////////////////
// scratchpad
//
// Purpose: Book example for chapter 7. A small memory of 16 bytes with
//          one synchronous write port and one combinational read port.
///////////////////////////////////////////////////////////////////////

module scratchpad (input  logic       clk,
                   input  logic       We,
                   input  logic [3:0] WAddr, RAddr,
                   input  logic [7:0] WData,
                   output logic [7:0] RData);

  // ANCHOR: array
  logic [7:0] Mem[15:0];   // 16 entries of 8 bits
  // ANCHOR_END: array

  // ANCHOR: ports
  always_ff @(posedge clk)
    if (We) Mem[WAddr] <= WData;

  assign RData = Mem[RAddr];
  // ANCHOR_END: ports

endmodule
