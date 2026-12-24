///////////////////////////////////////////////////////////////////////
// sevenseg
//
// Purpose: Book example for chapter 1. Shows a hex digit on a seven-
//          segment display. Segments {g,f,e,d,c,b,a}, 1 = lit. With
//          Blank = 1 all segments are off. Dot lights the decimal point
//          for digits above 9, as a reminder that the digit is hex.
///////////////////////////////////////////////////////////////////////

module sevenseg (input  logic [3:0] Digit,
                 input  logic       Blank,
                 output logic [6:0] Seg,
                 output logic       Dot);

  // ANCHOR: table
  always_comb begin
    Seg = 7'b0000000;                // default: all off
    if (!Blank)
      case (Digit)
        4'h0: Seg = 7'b0111111;
        4'h1: Seg = 7'b0000110;
        4'h2: Seg = 7'b1011011;
        4'h3: Seg = 7'b1001111;
        4'h4: Seg = 7'b1100110;
        4'h5: Seg = 7'b1101101;
        4'h6: Seg = 7'b1111101;
        4'h7: Seg = 7'b0000111;
        4'h8: Seg = 7'b1111111;
        4'h9: Seg = 7'b1101111;
        4'hA: Seg = 7'b1110111;
        4'hB: Seg = 7'b1111100;
        4'hC: Seg = 7'b0111001;
        4'hD: Seg = 7'b1011110;
        4'hE: Seg = 7'b1111001;
        4'hF: Seg = 7'b1110001;
        default: Seg = 7'b0000000;
      endcase
  end
  // ANCHOR_END: table

  // ANCHOR: dot
  assign Dot = ~Blank & (Digit > 4'd9);
  // ANCHOR_END: dot

endmodule
