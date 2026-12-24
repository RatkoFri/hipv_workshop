///////////////////////////////////////////////////////////////////////
// ifuctrl
//
// Purpose: Control FSM for the Instruction Fetch Unit.
//          One OBI transaction is outstanding at a time:
//            REQUEST   - drive ObiReqF, wait for ObiGntF
//            WAIT_RESP - wait for ObiRvalidF, capture the instruction
//            DONE      - present the instruction (ValidF) until the
//                        Decode stage takes it (ReadyD)
//          Exercise 1: complete the next-state logic and the outputs.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module ifuctrl (input  logic clk, reset,
                input  logic ObiGntF, ObiRvalidF, // From OBI memory
                input  logic ReadyD, PCSrcE,  // From Decode and Execute
                output logic ObiReqF, PCEnF, InstrEnF, ValidF);

  typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;

  statetype State, NextState;
  logic     DiscardF, NextDiscardF;  // Challenge: the response in flight is stale

  // state register (given)
  always_ff @(posedge clk)
    if (reset) begin
      State    <= REQUEST;
      DiscardF <= 1'b0;
    end else begin
      State    <= NextState;
      DiscardF <= NextDiscardF;
    end

  // next-state logic
  //   Step 1: REQUEST   -> WAIT_RESP when the memory grants the request
  //           WAIT_RESP -> DONE      when the response arrives
  //           DONE      -> REQUEST   when Decode accepts the instruction
  //           in every other case the FSM stays where it is
  //   Step 3: a redirect in DONE drops the instruction and starts a new fetch
  //   Challenge: a redirect while a response is still on its way, see the README
  always_comb begin
    NextState    = State;     // default: hold
    NextDiscardF = DiscardF;  // default: hold
    case (State)
      REQUEST:   if (ObiGntF)    NextState = WAIT_RESP;
      WAIT_RESP: if (ObiRvalidF) NextState = DONE;
      DONE:      if (PCSrcE | ReadyD) NextState = REQUEST;
      default:   NextState = REQUEST;
    endcase
  end

  // outputs
  //   Step 2: ObiReqF  - ask the memory for an instruction while in REQUEST
  //           InstrEnF - capture the instruction in the cycle the response arrives
  //           ValidF   - offer the instruction to Decode while in DONE
  //           PCEnF    - advance the PC in the cycle Decode takes the instruction
  //   Step 3: on a redirect, load the PC at once, in any state, and never offer
  //           an instruction to Decode in that cycle
  //   Challenge: never capture a stale response
  assign ObiReqF  = (State == REQUEST);
  assign PCEnF    = PCSrcE | ((State == DONE) & ReadyD);
  assign InstrEnF = (State == WAIT_RESP) & ObiRvalidF;
  assign ValidF   = (State == DONE) & ~PCSrcE;

endmodule
