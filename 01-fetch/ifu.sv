///////////////////////////////////////////////////////////////////////
// ifu
//
// Purpose: Instruction Fetch Unit for the HIPV core (F stage).
//          Fetches instructions from memory over an OBI master port
//          (read-only subset: Req/Gnt address phase, Rvalid/Rdata
//          response phase, as on the CV32E40P instruction interface).
//          Holds the PC, computes PC+4 and selects the next PC
//          between the sequential address and the branch/jump target
//          resolved in the Execute stage.
//          The stage output (InstrF, PCF, PCPlus4F) is qualified by a
//          valid/ready handshake: ValidF marks a valid fetched
//          instruction, ReadyD is the Decode stage accepting it.
//          Exercise 1, Step 4: complete the datapath.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module ifu (input  logic        clk, reset,
            // pipeline handshake and redirect
            input  logic        ReadyD,
            output logic        ValidF,
            input  logic        PCSrcE,
            input  logic [31:0] PCTargetE,
            // stage outputs to Decode
            output logic [31:0] InstrF,
            output logic [31:0] PCF, PCPlus4F,
            // OBI master port to instruction memory
            output logic        ObiReqF,
            input  logic        ObiGntF,
            output logic [31:0] ObiAddrF,
            input  logic        ObiRvalidF,
            input  logic [31:0] ObiRdataF);

  logic [31:0] PCNextF;
  logic        PCEnF, InstrEnF;

  // fetch control FSM (given)
  ifuctrl ctrl(.clk(clk), .reset(reset), .ObiGntF(ObiGntF), .ObiRvalidF(ObiRvalidF),
               .ReadyD(ReadyD), .PCSrcE(PCSrcE), .ObiReqF(ObiReqF), .PCEnF(PCEnF),
               .InstrEnF(InstrEnF), .ValidF(ValidF));

  // Step 4: datapath, from the generic blocks flopenr, mux2 and adder
  //   pcmux:    the next PC is the sequential PC, or the target on a redirect
  //   pcreg:    the PC register; 0 after reset, loads the next PC when PCEnF is high
  //   pcadd4:   the sequential PC, PCF + 4
  //   instrreg: the instruction register; loads the memory data when InstrEnF is high
  //   The OBI fetch address is the current PC.
  // TODO: instantiate the four blocks with named port connections and drive
  //       ObiAddrF, then delete the default assignments below
  assign PCNextF  = '0;
  assign PCF      = '0;
  assign PCPlus4F = '0;
  assign InstrF   = '0;
  assign ObiAddrF = '0;

endmodule
