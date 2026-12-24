///////////////////////////////////////////////////////////////////////
// addrgen
//
// Purpose: Book example for chapter 8. An address generator built from
//          generic blocks: Addr = (UsePC ? PC : Base) + (UseOff ? Off : Index).
//          Fire is a one-cycle event: a valid request with Hit that is
//          accepted (Ready) in this cycle.
///////////////////////////////////////////////////////////////////////

module addrgen (input  logic [15:0] PC, Base, Off, Index,
                input  logic        UsePC, UseOff,
                input  logic        Valid, Ready, Hit,
                output logic [15:0] Addr,
                output logic        Fire);

  logic [15:0] SrcA, SrcB;

  // ANCHOR: datapath
  mux2  #(16) srcamux(.D0(Base), .D1(PC), .S(UsePC), .Y(SrcA));
  mux2  #(16) srcbmux(.D0(Index), .D1(Off), .S(UseOff), .Y(SrcB));
  adder #(16) addradd(.A(SrcA), .B(SrcB), .Y(Addr));
  // ANCHOR_END: datapath

  // ANCHOR: fire
  assign Fire = Valid & Ready & Hit;
  // ANCHOR_END: fire

endmodule
