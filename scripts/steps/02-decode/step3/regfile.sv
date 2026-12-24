///////////////////////////////////////////////////////////////////////
// regfile
//
// Purpose: 32 x 32-bit register file. Two combinational read ports
//          (A1/RD1, A2/RD2), one synchronous write port (A3/WD3/WE3)
//          driven by the Writeback stage. x0 always reads as zero.
//          Read ports bypass a same-cycle write (write-first), so an
//          instruction in Decode sees the value being written back in
//          the same cycle without an extra forwarding path.
//          The register array is not reset; software must write a
//          register before reading it.
//          Exercise 2, Steps 3 and 4.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module regfile (input  logic        clk,
                input  logic        WE3,
                input  logic [4:0]  A1, A2, A3,
                input  logic [31:0] WD3,
                output logic [31:0] RD1, RD2);

  // Step 3: the storage, 32 registers of 32 bits
  //   write port: on a rising clock edge with WE3 = 1, register A3 takes WD3;
  //               a write to x0 is ignored
  //   read ports: RD1 shows register A1 and RD2 register A2 at once,
  //               without a clock; x0 always reads as 0
  // Step 4: a read of the register that is being written in this cycle
  //         returns the new value WD3 (write-first)
  logic [31:0] RF[31:0];

  // synchronous write port (writes to x0 are ignored)
  always_ff @(posedge clk)
    if (WE3 & (A3 != 5'b0)) RF[A3] <= WD3;

  // combinational read ports
  assign RD1 = (A1 == 5'b0) ? 32'b0 : RF[A1];
  assign RD2 = (A2 == 5'b0) ? 32'b0 : RF[A2];

endmodule
