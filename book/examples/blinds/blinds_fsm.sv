///////////////////////////////////////////////////////////////////////
// blinds_fsm
//
// Purpose: Book example for chapter 2, from the course notes. Window-
//          blinds controller. A press of Button pushes the blinds down
//          when they are up, and pulls them up when they are down.
///////////////////////////////////////////////////////////////////////

module blinds_fsm (input  logic clk, reset,
                   input  logic Button,
                   output logic Pull, Push);

  // ANCHOR: state
  typedef enum logic {UP, DOWN} statetype;

  statetype State, NextState;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= UP;
    else       State <= NextState;
  // ANCHOR_END: state

  // ANCHOR: next
  // next-state logic
  always_comb begin
    NextState = State;                     // default: stay
    case (State)
      UP:      if (Button) NextState = DOWN;
      DOWN:    if (Button) NextState = UP;
      default: NextState = UP;
    endcase
  end
  // ANCHOR_END: next

  // ANCHOR: outputs
  // output logic (Mealy: depends on the state and the input)
  assign Push = (State == UP) & Button;
  assign Pull = (State == DOWN) & Button;
  // ANCHOR_END: outputs

endmodule
