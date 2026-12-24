"""Typical mistakes, applied one at a time to the reference by check_all.py.

Each mistake must make at least one test fail. A mistake is
(name, own file, exact text in the reference, replacement).
"""

MUTATIONS = {
    "00-getting-started": [
        ("adder adds Count to itself", "counter.sv",
         ".B(WIDTH'(1))", ".B(Count)"),
        ("enable not connected", "counter.sv",
         ".en(en)", ".en(1'b1)"),
        ("asynchronous reset", "counterbeh.sv",
         "always_ff @(posedge clk)", "always_ff @(posedge clk or posedge reset)"),
        ("enable wins over reset", "counterbeh.sv",
         "    if (reset)   Count <= '0;\n    else if (en) Count <= Count + WIDTH'(1);",
         "    if (en)         Count <= Count + WIDTH'(1);\n    else if (reset) Count <= '0;"),
        ("modulo counter wraps one value too late", "countermod.sv",
         "WIDTH'(MAX - 1)", "WIDTH'(MAX)"),
    ],
    "01-fetch": [
        ("missing DiscardF in WAIT_RESP", "ifuctrl.sv",
         "(DiscardF | PCSrcE) ? REQUEST : DONE", "PCSrcE ? REQUEST : DONE"),
        ("DiscardF not set at the grant", "ifuctrl.sv",
         "NextDiscardF = ObiGntF & PCSrcE;", "NextDiscardF = 1'b0;"),
        ("stale response captured", "ifuctrl.sv",
         "& ObiRvalidF & ~DiscardF & ~PCSrcE", "& ObiRvalidF & ~PCSrcE"),
        ("ValidF not gated by a redirect", "ifuctrl.sv",
         "assign ValidF   = (State == DONE) & ~PCSrcE;", "assign ValidF   = (State == DONE);"),
        ("PC not loaded on a redirect", "ifuctrl.sv",
         "assign PCEnF    = PCSrcE | ((State == DONE) & ReadyD);",
         "assign PCEnF    = (State == DONE) & ReadyD;"),
        ("DONE ignores ReadyD", "ifuctrl.sv",
         "DONE:      if (PCSrcE | ReadyD) NextState = REQUEST;",
         "DONE:      NextState = REQUEST;"),
        ("pcmux inputs swapped", "ifu.sv",
         ".D0(PCPlus4F), .D1(PCTargetE)", ".D0(PCTargetE), .D1(PCPlus4F)"),
        ("fetch address is PC+4", "ifu.sv",
         "assign ObiAddrF = PCF;", "assign ObiAddrF = PCPlus4F;"),
    ],
}
