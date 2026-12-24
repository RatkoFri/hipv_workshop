///////////////////////////////////////////////////////////////////////
// pipe3
//
// Purpose: Book example for chapter 3. Three pipestage instances in a
//          row. Purely structural: only signal declarations and instances.
///////////////////////////////////////////////////////////////////////

module pipe3 #(parameter WIDTH = 8)
              (input  logic             clk, reset,
               input  logic             ValidIn,
               output logic             ReadyOut,
               input  logic [WIDTH-1:0] DataIn,
               output logic             ValidOut,
               input  logic             ReadyIn,
               output logic [WIDTH-1:0] DataOut);

  // ANCHOR: wires
  // between stage 0 and 1, and between stage 1 and 2
  logic             Valid01, Ready01, Valid12, Ready12;
  logic [WIDTH-1:0] Data01, Data12;
  // ANCHOR_END: wires

  // ANCHOR: instances
  pipestage #(WIDTH) s0(.clk(clk), .reset(reset),
                        .ValidIn(ValidIn), .ReadyOut(ReadyOut), .DataIn(DataIn),
                        .ValidOut(Valid01), .ReadyIn(Ready01), .DataOut(Data01));
  pipestage #(WIDTH) s1(.clk(clk), .reset(reset),
                        .ValidIn(Valid01), .ReadyOut(Ready01), .DataIn(Data01),
                        .ValidOut(Valid12), .ReadyIn(Ready12), .DataOut(Data12));
  pipestage #(WIDTH) s2(.clk(clk), .reset(reset),
                        .ValidIn(Valid12), .ReadyOut(Ready12), .DataIn(Data12),
                        .ValidOut(ValidOut), .ReadyIn(ReadyIn), .DataOut(DataOut));
  // ANCHOR_END: instances

endmodule
