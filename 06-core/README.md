# Exercise 6 — The core

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this exercise you put the processor together. `hipv_core` instantiates the five
stages and the hazard unit. The forward path through the pipeline, each stage's
valid/ready handshake with the next, is given. You connect the three **backward paths**:
the register file write port, the redirect, and forwarding. Then the core runs RV32I
programs, built from **your own modules** of Exercises 1–5.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core:  IFU → IDU → IEU → LSU → WBU   ◄── this   │
 │              ▲      ▲  ▲      │      │       exercise │
 │              └──────┴──┴──────┴──────┘                │
 │                  backward paths                       │
 │  ┌─────────────────────────────────────────────────┐  │
 │  │                   obi_xbar                      │  │
 │  └──┬──────────┬──────────┬──────────┬──────────┬──┘  │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 └───────────────────────────────────────────────────────┘
```

About 40 minutes for Steps 1–4. The Challenge is optional.

> Read [§3 *Hierarchy and valid/ready*](../book/src/modelling/hierarchy.md) and
> [§5 *RV32I and the five-stage pipeline*](../book/src/processor/pipeline.md) before you start.

---

## What you'll practise

- Building a design from **instances** with named port connections.
- Telling the **forward path** of a pipeline (valid/ready, stage to stage) from its
  **backward paths** (to an earlier stage).
- Tracing a signal from the instance that drives it to every instance that reads it.
- Debugging a system by replacing one module at a time with a known-good reference.

---

## Background

Each signal in `hipv_core` is declared once and connected to one output port, which
drives it, and to one or more input ports, which read it. Most signals go forward, from
one stage to the next. Three groups go backward:

| Path | What it does | Exercise |
|---|---|---|
| Register write | Writeback writes the result into the register file in Decode | 2, 4 |
| Redirect | Execute tells Fetch to continue at a jump or branch target, and Decode to drop its instruction | 1, 3 |
| Forwarding | The hazard unit selects a newer operand from Memory or Writeback for Execute | 3, 5 |

A backward path that is not connected does not cause a compile error. The design still
builds, but programs give wrong results. That is why every step here has a program test.

**Your modules or the reference.** `make` builds the core from your files in
`01-fetch` to `05-hazards`. If one of them is not finished, replace it with the reference:

```sh
make USE_REF="ifuctrl lsuctrl"    # these modules from hipv/rtl, the rest yours
make USE_REF=earlier              # all modules of Exercises 1-5 from hipv/rtl
make USE_REF=all                  # everything from hipv/rtl, also hipv_core
```

Each choice builds in its own folder, so you can switch freely.

## Interface

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk`, `reset` | in | 1 | Clock, synchronous reset |
| `ObiIReq`, `ObiIAddr` | out | 1, 32 | Instruction fetch request and address |
| `ObiIGnt`, `ObiIRvalid`, `ObiIRdata` | in | 1, 1, 32 | Grant, response, instruction |
| `ObiDReq`, `ObiDAddr`, `ObiDWe`, `ObiDBe`, `ObiDWdata` | out | 1, 32, 1, 4, 32 | Data request |
| `ObiDGnt`, `ObiDRvalid`, `ObiDRdata` | in | 1, 1, 32 | Grant, response, read data |

---

## Model it first

Draw the block diagram of `hipv_core`: five boxes for `ifu`, `idu`, `ieu`, `lsu` and
`wbu`, and one for `hazard`. Draw the handshakes between the stages. Then draw every
backward path and fill in the table. Use `instance.port` names. The port lists are at
the top of each module's file.

| Signal | Driven by | Read by |
|---|---|---|
| `RegWriteW`, `RdW` | | |
| `ResultW` | | |
| `PCSrcE` | | |
| `PCTargetE` | | |
| `ForwardDataM` | | |
| `ForwardAE`, `ForwardBE` | | |
| `Rs1E`, `Rs2E` | | |
| `RdM`, `RegWriteM` | | |

<details>
<summary><strong>Show the model</strong></summary>

```text
            ValidF/ReadyD   ValidD/ReadyE   ValidE/ReadyM   ValidM/ReadyW
   ┌─────┐ ──────────► ┌─────┐ ──────► ┌─────┐ ──────► ┌─────┐ ──────► ┌─────┐
   │ ifu │             │ idu │         │ ieu │         │ lsu │         │ wbu │
   └─────┘             └─────┘         └─────┘         └─────┘         └─────┘
      ▲                 ▲  ▲   PCSrcE    │ ▲ ▲  ForwardDataM │  RdM,       │
      └── PCSrcE, ──────┼──┼─────────────┘ │ └───────────────┤  RegWriteM  │
          PCTargetE     │  │               │ ForwardAE/BE    ▼             │
                        │  │             ┌─┴──────┐ ◄── Rs1E, Rs2E        │
                        │  │             │ hazard │ ◄── RdW, RegWriteW ───┤
                        │  │             └────────┘                       │
                        │  └─ RegWriteW, RdW, ResultW ────────────────────┘
                        │     (and ResultW also to ieu)
```

| Signal | Driven by | Read by |
|---|---|---|
| `RegWriteW`, `RdW` | `wbu.RegWriteW`, `wbu.RdW` | `idu` (register file), `hz` |
| `ResultW` | `wbu.ResultW` | `idu` (register file), `ieu` (forwarding) |
| `PCSrcE` | `ieu.PCSrcE` | `ifu` (next PC), `idu` (flush) |
| `PCTargetE` | `ieu.PCTargetE` | `ifu` |
| `ForwardDataM` | `lsu.ForwardDataM` | `ieu` |
| `ForwardAE`, `ForwardBE` | `hz.ForwardAE`, `hz.ForwardBE` | `ieu` |
| `Rs1E`, `Rs2E` | `ieu.Rs1E`, `ieu.Rs2E` | `hz` |
| `RdM`, `RegWriteM` | `lsu.RdM`, `lsu.RegWriteM` | `wbu`, `hz` |

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 06-core
make USE_REF=earlier
```

This tests your `hipv_core.sv` with the reference modules. Every program fails: nothing
is written to the register file yet. Use `USE_REF=earlier` for Steps 1–3, then switch
to your own modules in Step 4.

### Step 1 — The register write port

In `hipv_core.sv`, connect the write port of `idu` (`RegWriteW`, `RdW`, `ResultW`) to
the Writeback stage. Replace the constants in the `idu` instance.

```sh
make USE_REF=earlier COCOTB_TESTCASE=test_arith_forwarding,test_branch_not_taken,test_lui_auipc,test_byte_half_access
```

Expected: `hipv_core  PASS  4/4`. These programs have no taken jumps. Instructions are
three cycles apart, so they need no forwarding either.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 hipv_core.sv -->
```systemverilog
          .RegWriteW(RegWriteW), .RdW(RdW), .ResultW(ResultW),
```

</details>

### Step 2 — The redirect

Connect `PCSrcE` and `PCTargetE` to `ifu`, and `PCSrcE` to `idu`.

```sh
make USE_REF=earlier COCOTB_TESTCASE=test_branch_loop,test_call_return,test_slow_memories,test_redirect_flushes_decode
```

Expected: `hipv_core  PASS  4/4`. `test_redirect_flushes_decode` fails if only `ifu` gets
`PCSrcE`. In that test the `jal` waits in Execute behind a slow load. Meanwhile the next
instruction, which must not execute, has reached Decode.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 hipv_core.sv -->
```systemverilog
          .PCSrcE(PCSrcE), .PCTargetE(PCTargetE),
          ...
          .PCSrcE(PCSrcE),
```

</details>

### Step 3 — Forwarding

Connect `ForwardDataM` and `ResultW` to `ieu`. Instantiate `hazard` as `hz`, and delete
the two defaults.

```sh
make USE_REF=earlier COCOTB_TESTCASE=test_load_use,test_forward_while_stalled
```

Expected: `hipv_core  PASS  5/5` (`test_forward_while_stalled` runs with four memory
speeds). A plain `make USE_REF=earlier` now passes every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 hipv_core.sv -->
```systemverilog
          .ForwardDataM(ForwardDataM), .ResultW(ResultW),
          ...
  hazard hz(.Rs1E(Rs1E), .Rs2E(Rs2E), .RdM(RdM), .RdW(RdW),
            .RegWriteM(RegWriteM), .RegWriteW(RegWriteW),
            .ForwardAE(ForwardAE), .ForwardBE(ForwardBE));
```

</details>

### Step 4 — Your own processor

Now build the core from your own modules:

```sh
make
```

If all tests pass, the processor is yours from fetch to writeback. If a test fails,
find the module: replace your modules with the reference one exercise at a time, and
see when the failure goes away.

```sh
make USE_REF="ifuctrl ifu"                 # Exercise 1 from the reference
make USE_REF="extend idudec regfile"       # Exercise 2 from the reference
make USE_REF="alu branchcmp ieu"           # Exercise 3 from the reference
make USE_REF="lsuctrl lsu wbu"             # Exercise 4 from the reference
make USE_REF=hazard                        # Exercise 5 from the reference
```

Then go back to that exercise and run its own tests: they point to the step.

> **Warning.** A module test can pass while the core still fails, because a module test
> checks only the cases its author thought of. If your module passes its tests but fails
> in the core, write down which program fails. That is a missing test.

---

## Checkpoints

- [ ] `make USE_REF=earlier` passes every test.
- [ ] `make` passes every test, or you know which of your modules fails, and why.
- [ ] Your block diagram shows every signal of the table, with its driver and its readers.
- [ ] You can explain why a missing backward connection compiles but gives wrong results.
- [ ] You can explain why Decode must be flushed on a redirect, although Fetch is
      redirected too.

---

## Challenge

Write your own program test, `test_fibonacci`, in `test_hipv_core.py`. Compute the first ten Fibonacci
numbers in a loop and store them to `mem[0x00]` … `mem[0x24]`. The encoders are in
[`hipv/tb/common/rv32i.py`](../hipv/tb/common/rv32i.py); copy the structure of
`test_branch_loop`.

1. Run it with `make COCOTB_TESTCASE=test_fibonacci` on your own modules.
2. Run it again with `make WAVES=1 COCOTB_TESTCASE=test_fibonacci` and count the cycles
   per loop iteration. Which stage limits the speed?

---

## Solution

Try all the steps yourself first. This is the reference file from
[`hipv/rtl/core/`](../hipv/rtl/core/).

<details>
<summary><strong>Show the full solution: <code>hipv_core.sv</code></strong></summary>

<!-- check: solution hipv_core.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// hipv_core
//
// Purpose: HIPV top level: 5-stage pipelined RV32I core.
//          Connects the pipeline stages (ifu, idu, ieu, lsu, wbu) via
//          valid/ready handshakes and the hazard unit (forwarding).
//          Two OBI master ports: instruction fetch (read-only) and
//          data (read/write).
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module hipv_core (input  logic        clk, reset,
                  // OBI instruction port
                  output logic        ObiIReq,
                  input  logic        ObiIGnt,
                  output logic [31:0] ObiIAddr,
                  input  logic        ObiIRvalid,
                  input  logic [31:0] ObiIRdata,
                  // OBI data port
                  output logic        ObiDReq,
                  input  logic        ObiDGnt,
                  output logic [31:0] ObiDAddr,
                  output logic        ObiDWe,
                  output logic [3:0]  ObiDBe,
                  output logic [31:0] ObiDWdata,
                  input  logic        ObiDRvalid,
                  input  logic [31:0] ObiDRdata);

  // F <-> D
  logic        ValidF, ReadyD;
  logic [31:0] InstrF, PCF, PCPlus4F;
  // D <-> E
  logic        ValidD, ReadyE;
  logic [31:0] RD1D, RD2D, ImmExtD, PCD, PCPlus4D;
  logic [4:0]  Rs1D, Rs2D, RdD;
  logic [2:0]  Funct3D;
  logic        RegWriteD, MemWriteD, BranchD, JumpD, JalrD, ALUSrcBD;
  logic [1:0]  ResultSrcD, ALUSrcAD;
  logic [3:0]  ALUControlD;
  // E <-> M
  logic        ValidE, ReadyM;
  logic [31:0] ALUResultE, WriteDataE, PCPlus4E;
  logic [4:0]  RdE, Rs1E, Rs2E;
  logic [2:0]  Funct3E;
  logic        RegWriteE, MemWriteE;
  logic [1:0]  ResultSrcE;
  // redirect
  logic        PCSrcE;
  logic [31:0] PCTargetE;
  // M <-> W
  logic        ValidM, ReadyW;
  logic [31:0] ALUResultM, ReadDataM, PCPlus4M, ForwardDataM;
  logic [4:0]  RdM;
  logic        RegWriteM;
  logic [1:0]  ResultSrcM;
  // W outputs. ValidW marks instruction retirement: nothing in the core
  // consumes it (RegWriteW is already valid-qualified), but it is kept
  // as a retirement marker for waveform debugging and as the hook for a
  // future trace/RVFI port.
  /* verilator lint_off UNUSEDSIGNAL */
  logic        ValidW;
  /* verilator lint_on UNUSEDSIGNAL */
  logic        RegWriteW;
  logic [4:0]  RdW;
  logic [31:0] ResultW;
  // forwarding
  logic [1:0]  ForwardAE, ForwardBE;

  // Fetch
  ifu ifu(.clk(clk), .reset(reset),
          .ReadyD(ReadyD), .ValidF(ValidF),
          .PCSrcE(PCSrcE), .PCTargetE(PCTargetE),
          .InstrF(InstrF), .PCF(PCF), .PCPlus4F(PCPlus4F),
          .ObiReqF(ObiIReq), .ObiGntF(ObiIGnt), .ObiAddrF(ObiIAddr),
          .ObiRvalidF(ObiIRvalid), .ObiRdataF(ObiIRdata));

  // Decode
  idu idu(.clk(clk), .reset(reset),
          .ValidF(ValidF), .ReadyD(ReadyD),
          .InstrF(InstrF), .PCF(PCF), .PCPlus4F(PCPlus4F),
          .PCSrcE(PCSrcE),
          .ValidD(ValidD), .ReadyE(ReadyE),
          .RegWriteW(RegWriteW), .RdW(RdW), .ResultW(ResultW),
          .RD1D(RD1D), .RD2D(RD2D), .ImmExtD(ImmExtD), .PCD(PCD), .PCPlus4D(PCPlus4D),
          .Rs1D(Rs1D), .Rs2D(Rs2D), .RdD(RdD), .Funct3D(Funct3D),
          .RegWriteD(RegWriteD), .MemWriteD(MemWriteD), .BranchD(BranchD),
          .JumpD(JumpD), .JalrD(JalrD), .ResultSrcD(ResultSrcD),
          .ALUSrcAD(ALUSrcAD), .ALUSrcBD(ALUSrcBD), .ALUControlD(ALUControlD));

  // Execute
  ieu ieu(.clk(clk), .reset(reset),
          .ValidD(ValidD), .ReadyE(ReadyE),
          .RD1D(RD1D), .RD2D(RD2D), .ImmExtD(ImmExtD), .PCD(PCD), .PCPlus4D(PCPlus4D),
          .Rs1D(Rs1D), .Rs2D(Rs2D), .RdD(RdD), .Funct3D(Funct3D),
          .RegWriteD(RegWriteD), .MemWriteD(MemWriteD), .BranchD(BranchD),
          .JumpD(JumpD), .JalrD(JalrD), .ResultSrcD(ResultSrcD),
          .ALUSrcAD(ALUSrcAD), .ALUSrcBD(ALUSrcBD), .ALUControlD(ALUControlD),
          .ForwardAE(ForwardAE), .ForwardBE(ForwardBE),
          .ForwardDataM(ForwardDataM), .ResultW(ResultW),
          .PCSrcE(PCSrcE), .PCTargetE(PCTargetE),
          .ValidE(ValidE), .ReadyM(ReadyM),
          .ALUResultE(ALUResultE), .WriteDataE(WriteDataE), .PCPlus4E(PCPlus4E),
          .RdE(RdE), .Rs1E(Rs1E), .Rs2E(Rs2E), .Funct3E(Funct3E),
          .RegWriteE(RegWriteE), .MemWriteE(MemWriteE), .ResultSrcE(ResultSrcE));

  // Memory
  lsu lsu(.clk(clk), .reset(reset),
          .ValidE(ValidE), .ReadyM(ReadyM),
          .ALUResultE(ALUResultE), .WriteDataE(WriteDataE), .PCPlus4E(PCPlus4E),
          .RdE(RdE), .Funct3E(Funct3E),
          .RegWriteE(RegWriteE), .MemWriteE(MemWriteE), .ResultSrcE(ResultSrcE),
          .ValidM(ValidM), .ReadyW(ReadyW),
          .ALUResultM(ALUResultM), .ReadDataM(ReadDataM), .PCPlus4M(PCPlus4M),
          .RdM(RdM), .RegWriteM(RegWriteM), .ResultSrcM(ResultSrcM),
          .ForwardDataM(ForwardDataM),
          .ObiReqM(ObiDReq), .ObiGntM(ObiDGnt), .ObiAddrM(ObiDAddr),
          .ObiWeM(ObiDWe), .ObiBeM(ObiDBe), .ObiWdataM(ObiDWdata),
          .ObiRvalidM(ObiDRvalid), .ObiRdataM(ObiDRdata));

  // Writeback
  wbu wbu(.clk(clk), .reset(reset),
          .ValidM(ValidM), .ReadyW(ReadyW),
          .ALUResultM(ALUResultM), .ReadDataM(ReadDataM), .PCPlus4M(PCPlus4M),
          .RdM(RdM), .RegWriteM(RegWriteM), .ResultSrcM(ResultSrcM),
          .ValidW(ValidW), .RegWriteW(RegWriteW), .RdW(RdW), .ResultW(ResultW));

  // Hazard unit (forwarding)
  hazard hz(.Rs1E(Rs1E), .Rs2E(Rs2E), .RdM(RdM), .RdW(RdW),
            .RegWriteM(RegWriteM), .RegWriteW(RegWriteW),
            .ForwardAE(ForwardAE), .ForwardBE(ForwardBE));

endmodule
```

</details>

---

## What's next

In [**Exercise 7 — A PWM peripheral**](../07-pwm/README.md) you leave the processor and write a peripheral of your own,
from a specification.
