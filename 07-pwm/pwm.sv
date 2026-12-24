///////////////////////////////////////////////////////////////////////
// pwm
//
// Purpose: Pulse-width modulation peripheral, OBI slave.
//          Register map (byte offsets within the region):
//            0x00 CTRL    bit 0 EN
//            0x04 PERIOD  period in clock cycles
//            0x08 DUTY    high time in clock cycles
//          While EN is 1, Count runs 0 ... PERIOD-1 and starts again.
//          PwmOut = EN & (Count < DUTY): DUTY = 0 gives constant 0,
//          DUTY >= PERIOD constant 1, PERIOD = 0 constant 0. EN = 0
//          clears Count. Writing PERIOD below the current Count wraps
//          Count to 0 at the next edge.
//          Word-only registers: ObiBe is ignored. Every access takes one
//          cycle: Gnt is always high, Rvalid follows one cycle later.
//          Exercise 7: the OBI slave part is given (from
//          hipv/docs/ADDING_A_SLAVE.md); you write the function part.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////
// ObiAddr, ObiBe and CTRL are only partly used: registers sit at word offsets
// below 0x80, are written as whole words, and CTRL has a single bit.
/* verilator lint_off UNUSEDSIGNAL */
module pwm (input  logic        clk, reset,
            // OBI slave port
            input  logic        ObiReq,
            output logic        ObiGnt,
            input  logic [31:0] ObiAddr,
            input  logic        ObiWe,
            input  logic [3:0]  ObiBe,
            input  logic [31:0] ObiWdata,
            output logic        ObiRvalid,
            output logic [31:0] ObiRdata,
            // function side
            output logic        PwmOut);

  // register word indices (ObiAddr[6:2])
  localparam logic [4:0] CTRL = 5'd0, PERIOD = 5'd1, DUTY = 5'd2;

  logic        Accept, WeQ;
  logic [4:0]  AddrQ;
  logic        WrCtrl, WrPeriod, WrDuty;
  logic [31:0] Ctrl, Period, Duty;
  /* verilator lint_on UNUSEDSIGNAL */

  // ---------------------------------------------------------------
  // OBI slave interface
  // ---------------------------------------------------------------
  // Every access completes in one cycle, so a new request can always
  // be accepted. Gnt does not depend on Req.
  assign ObiGnt = 1'b1;
  assign Accept = ObiReq & ObiGnt;

  // the response follows the accepted request one cycle later
  flopenr #(1) validreg(.clk(clk), .reset(reset), .en(1'b1),   .D(Accept),       .Q(ObiRvalid));
  flopenr #(1) wereg   (.clk(clk), .reset(reset), .en(Accept), .D(ObiWe),        .Q(WeQ));
  flopenr #(5) addrreg (.clk(clk), .reset(reset), .en(Accept), .D(ObiAddr[6:2]), .Q(AddrQ));

  // ---------------------------------------------------------------
  // write: decoded in the address phase
  // ---------------------------------------------------------------
  assign WrCtrl   = Accept & ObiWe & (ObiAddr[6:2] == CTRL);
  assign WrPeriod = Accept & ObiWe & (ObiAddr[6:2] == PERIOD);
  assign WrDuty   = Accept & ObiWe & (ObiAddr[6:2] == DUTY);

  flopenr #(32) ctrlreg  (.clk(clk), .reset(reset), .en(WrCtrl),   .D(ObiWdata), .Q(Ctrl));
  flopenr #(32) periodreg(.clk(clk), .reset(reset), .en(WrPeriod), .D(ObiWdata), .Q(Period));
  flopenr #(32) dutyreg  (.clk(clk), .reset(reset), .en(WrDuty),   .D(ObiWdata), .Q(Duty));

  // ---------------------------------------------------------------
  // read: selected in the response phase
  // ---------------------------------------------------------------
  always_comb begin
    ObiRdata = '0;
    if (ObiRvalid & ~WeQ)
      case (AddrQ)
        CTRL:    ObiRdata = Ctrl;
        PERIOD:  ObiRdata = Period;
        DUTY:    ObiRdata = Duty;
        default: ObiRdata = '0;
      endcase
  end

  // ---------------------------------------------------------------
  // function: counter and comparator
  // ---------------------------------------------------------------
  // Step 2: the counter Count and the output PwmOut, from your model
  //   - EN is bit 0 of CTRL
  //   - while EN is 1, Count runs 0 ... PERIOD-1 and starts again at 0
  //   - while EN is 0, Count is 0
  //   - PwmOut = EN & (Count < DUTY)
  // Step 4: the corner cases of the specification
  //   - PERIOD = 0 gives a constant 0
  //   - writing PERIOD below the current Count must not let Count run on to 2^32
  // TODO: replace the constant
  assign PwmOut = 1'b0;

endmodule
