///////////////////////////////////////////////////////////////////////
// irqsel
//
// Purpose: Book example for chapter 10. Fixed-priority selection of one
//          of three interrupt sources. A source counts only when it is
//          pending and enabled, and nothing is selected while interrupts
//          are globally disabled. Source 1 has the highest priority.
//            Sel = 0: none, 1-3: the selected source
///////////////////////////////////////////////////////////////////////

module irqsel (input  logic       GlobalEn,
               input  logic [3:1] Pending, Enable,
               output logic [1:0] Sel);

  // ANCHOR: qualify
  logic [3:1] Active;

  assign Active = Pending & Enable & {3{GlobalEn}};
  // ANCHOR_END: qualify

  // ANCHOR: priority
  always_comb
    if (Active[1])      Sel = 2'd1;   // highest priority first
    else if (Active[2]) Sel = 2'd2;
    else if (Active[3]) Sel = 2'd3;
    else                Sel = 2'd0;   // default: none
  // ANCHOR_END: priority

endmodule
