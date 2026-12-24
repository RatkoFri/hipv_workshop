///////////////////////////////////////////////////////////////////////
// lsuctrl
//
// Purpose: Control FSM for the Load/Store Unit.
//          One OBI transaction per memory instruction, at most one
//          outstanding:
//            IDLE      - a memory instruction in M drives ObiReqM
//                        and waits for ObiGntM
//            WAIT_RESP - wait for ObiRvalidM, capture the read data
//            DONE      - present the result (DoneM) until the
//                        Writeback stage takes it (ReadyW)
//          Non-memory instructions never leave IDLE.
//          ObiReqM is a Mealy output in IDLE, so the request goes out
//          in the first cycle the instruction is in M.
// Author:  Ratko Pilipovic
// Date:    3 November 2026
///////////////////////////////////////////////////////////////////////

module lsuctrl (input  logic clk, reset,
                input  logic MemReqM,               // valid load/store in M
                input  logic ObiGntM, ObiRvalidM,   // From OBI memory
                input  logic ReadyW,                // From Writeback
                output logic ObiReqM, CaptureM, DoneM);

  // Exercise 4, Step 1: write this module from the specification above.
  //   - a state type with the three states, a state register with synchronous
  //     reset to IDLE, next-state logic and output logic
  //   - ObiReqM depends on the state and on MemReqM (Mealy)
  //   - CaptureM is high in the cycle the read data must be stored
  //   - DoneM is high while the result is presented to Writeback
  // TODO: replace the three constants
  assign ObiReqM  = 1'b0;
  assign CaptureM = 1'b0;
  assign DoneM    = 1'b0;

endmodule
