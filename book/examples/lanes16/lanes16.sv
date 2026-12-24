///////////////////////////////////////////////////////////////////////
// lanes16
//
// Purpose: Book example for chapter 9. Byte lanes on a 16-bit bus with
//          two lanes: lane 0 = bits 7:0 (even address), lane 1 = bits 15:8
//          (odd address).
//            Store: move the data to its lane and set the byte enables.
//            Load:  move the addressed byte down to lane 0 and extend it.
//          Half = 1 means a 16-bit access, which must be at an even address.
///////////////////////////////////////////////////////////////////////

module lanes16 (input  logic        Addr0,     // byte offset in the word
                input  logic        Half,      // 1: 16-bit access, 0: byte
                input  logic        Unsigned,  // loads: 1 zero-extend, 0 sign-extend
                // store side
                input  logic [15:0] StoreData,
                output logic [1:0]  Be,
                output logic [15:0] WData,
                // load side
                input  logic [15:0] RawWord,
                output logic [15:0] LoadData);

  logic [15:0] Shifted;

  // ANCHOR: store
  assign WData = StoreData << {Addr0, 3'b000};       // shift by 0 or 8 bits
  assign Be    = Half ? 2'b11 : (2'b01 << Addr0);    // one or both lanes
  // ANCHOR_END: store

  // ANCHOR: load
  assign Shifted = RawWord >> {Addr0, 3'b000};       // addressed byte to lane 0

  always_comb
    if (Half)          LoadData = Shifted;
    else if (Unsigned) LoadData = {8'b0, Shifted[7:0]};
    else               LoadData = {{8{Shifted[7]}}, Shifted[7:0]};
  // ANCHOR_END: load

endmodule
