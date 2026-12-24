///////////////////////////////////////////////////////////////////////
// pipestage
//
// Purpose: Book example for chapter 3. One elastic pipeline stage: a
//          register for the data and a valid bit, with a valid/ready
//          handshake on both sides. It accepts a new item when it is
//          empty or when its item leaves in the same cycle.
///////////////////////////////////////////////////////////////////////

module pipestage #(parameter WIDTH = 8)
                  (input  logic             clk, reset,
                   // input side, from the previous stage
                   input  logic             ValidIn,
                   output logic             ReadyOut,
                   input  logic [WIDTH-1:0] DataIn,
                   // output side, to the next stage
                   output logic             ValidOut,
                   input  logic             ReadyIn,
                   output logic [WIDTH-1:0] DataOut);

  logic ValidReg, En;

  // ANCHOR: skeleton
  assign ReadyOut = ~ValidReg | ReadyIn;   // empty, or my item leaves now
  assign En       = ValidIn & ReadyOut;    // a transfer into this stage

  always_ff @(posedge clk)                 // the valid bit travels with the data
    if (reset)         ValidReg <= 1'b0;
    else if (ReadyOut) ValidReg <= ValidIn;

  flopenr #(WIDTH) datareg(.clk(clk), .reset(reset), .en(En), .D(DataIn), .Q(DataOut));

  assign ValidOut = ValidReg;
  // ANCHOR_END: skeleton

endmodule
