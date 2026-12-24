///////////////////////////////////////////////////////////////////////
// obiwriter
//
// Purpose: Book example for chapter 6. Writes one 32-bit word to an
//          OBI slave for every Start pulse:
//            IDLE - wait for Start, capture Addr and Data
//            ADDR - address phase: drive ObiReq until ObiGnt
//            RESP - response phase: wait for ObiRvalid
//          Busy is high from the cycle after Start until the write
//          has completed. Start while Busy is ignored.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module obiwriter (input  logic        clk, reset,
                  // command
                  input  logic        Start,
                  input  logic [31:0] Addr, Data,
                  output logic        Busy,
                  // OBI master port
                  output logic        ObiReq,
                  input  logic        ObiGnt,
                  output logic [31:0] ObiAddr, ObiWdata,
                  output logic        ObiWe,
                  output logic [3:0]  ObiBe,
                  input  logic        ObiRvalid);

  // ANCHOR: state
  typedef enum logic [1:0] {IDLE, ADDR, RESP} statetype;

  statetype State, NextState;
  logic     LoadEn;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= IDLE;
    else       State <= NextState;
  // ANCHOR_END: state

  // ANCHOR: next
  // next-state logic
  always_comb begin
    NextState = State;  // default: hold
    case (State)
      IDLE:    if (Start)     NextState = ADDR;
      ADDR:    if (ObiGnt)    NextState = RESP;
      RESP:    if (ObiRvalid) NextState = IDLE;
      default: NextState = IDLE;
    endcase
  end
  // ANCHOR_END: next

  // ANCHOR: outputs
  // outputs
  assign ObiReq = (State == ADDR);            // Moore: state only
  assign Busy   = (State != IDLE);            // Moore
  assign LoadEn = (State == IDLE) & Start;    // Mealy: state and input
  // ANCHOR_END: outputs

  // ANCHOR: datapath
  // datapath: address and data registers, loaded when a write starts
  flopenr #(32) addrreg(.clk(clk), .reset(reset), .en(LoadEn), .D(Addr), .Q(ObiAddr));
  flopenr #(32) datareg(.clk(clk), .reset(reset), .en(LoadEn), .D(Data), .Q(ObiWdata));

  assign ObiWe = 1'b1;    // this master only writes
  assign ObiBe = 4'hF;    // always a whole word
  // ANCHOR_END: datapath

endmodule
