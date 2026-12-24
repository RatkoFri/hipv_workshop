# Exercise 3 — Execute

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this exercise you build the arithmetic of the **Execute** stage (IEU): the **ALU**
`alu`, the **branch comparator** `branchcmp`, and the parts of `ieu` that choose the ALU
operands, compute the jump target and decide whether Fetch must be redirected. The
pipeline register, the handshake and the forwarding multiplexers of `ieu` are given.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core:  IFU → IDU → IEU → LSU → WBU              │
 │                           ▲ this exercise             │
 │                           │ ieu: alu, branchcmp,      │
 │                           │      operand and target   │
 │  ┌─────────────────────────────────────────────────┐  │
 │  │                   obi_xbar                      │  │
 │  └──┬──────────┬──────────┬──────────┬──────────┬──┘  │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 └───────────────────────────────────────────────────────┘
```

About 45 minutes for Steps 1–5.

> Read [§8 *Execute*](../book/src/processor/execute.md) before you start.

---

## What you'll practise

- Describing an ALU as a `case` over an operation code, with a default for unused codes.
- Telling **signed** from **unsigned** arithmetic in SystemVerilog, and when `$signed`
  is needed.
- Building a datapath **structurally** from generic blocks (`mux2`, `mux3`, `adder`).
- Qualifying a control output with **valid** and **ready**, so it fires exactly once.

---

## Background

**Signed and unsigned.** A `logic [31:0]` is unsigned. The same 32 bits can mean
`0xFFFFFFFB` (4 294 967 291) or −5, and only the operation decides which.
`<`, `>=` and `>>>` treat their operands as unsigned unless **both** are signed;
`$signed(x)` reinterprets `x` as a signed number without changing its bits.

> **Watch out.** `A >>> 4` on an unsigned `A` shifts in **zeros**, exactly like `>>`.
> Only `$signed(A) >>> 4` copies the sign bit. The same holds for `<`: `A < B` on two
> `logic [31:0]` is the unsigned comparison of `sltu` and `bltu`.

**The ALU operations.** The ALU decoder in Decode produces a 4-bit `ALUControl`. The names
are constants in [`hipv/config/hipv_pkg.sv`](../hipv/config/hipv_pkg.sv).

| `ALUControl` | `Y` | Used by |
|---|---|---|
| `ALU_ADD` | `A + B` | `add`, `addi`, loads, stores, `jalr`, `lui`, `auipc` |
| `ALU_SUB` | `A - B` | `sub` |
| `ALU_AND`, `ALU_OR`, `ALU_XOR` | bitwise | `and`, `andi`, … |
| `ALU_SLL`, `ALU_SRL` | `A` shifted left / right by `B[4:0]`, zeros in | `sll`, `slli`, `srl`, `srli` |
| `ALU_SRA` | `A` shifted right by `B[4:0]`, sign bit in | `sra`, `srai` |
| `ALU_SLT`, `ALU_SLTU` | 1 if `A < B` (signed / unsigned), else 0 | `slt`, `sltiu`, … |

**Branches** are decided by `branchcmp`, not by the ALU, so the ALU stays free to
compute the address for `jalr`. `funct3` selects the condition:

| `funct3` | 000 | 001 | 100 | 101 | 110 | 111 |
|---|---|---|---|---|---|---|
| Branch | `beq` | `bne` | `blt` | `bge` | `bltu` | `bgeu` |
| Taken when | `A == B` | `A != B` | `A < B` signed | `A >= B` signed | `A < B` unsigned | `A >= B` unsigned |

`010` and `011` are not branches: never taken.

**Redirect.** When a jump or a taken branch is in Execute, `PCSrcE` tells Fetch to
continue at `PCTargetE`. The redirect must fire exactly once: when the instruction is
valid (`ValidEReg`) **and** leaves Execute, which is when Memory accepts it (`ReadyM`).
While Memory stalls, a forwarded operand may not be final yet.

## Interface

| Module | Port | Dir | Width | Meaning |
|---|---|---|---|---|
| `alu` | `A`, `B` | in | 32 | Operands |
| | `ALUControl` | in | 4 | Operation |
| | `Y` | out | 32 | Result |
| `branchcmp` | `A`, `B` | in | 32 | rs1 and rs2 (after forwarding) |
| | `Funct3E` | in | 3 | Branch condition |
| | `TakenE` | out | 1 | The branch is taken |
| `ieu` (signals you drive) | `SrcAE`, `SrcBE` | internal | 32 | ALU operands |
| | `PCTargetBaseE`, `JalrTargetE` | internal | 32 | PC + immediate; jalr target |
| | `PCSrcE` | out | 1 | Redirect Fetch |
| | `PCTargetE` | out | 32 | Where to continue |

The rest of the `ieu` ports are listed at the top of `ieu.sv`. Signals you use:
`FwdAE` (rs1 after forwarding), `WriteDataE` (rs2 after forwarding), `PCE`, `ImmExtE`,
`ALUSrcAE`, `ALUSrcBE`, `ALUResultE`, `JumpE`, `JalrE`, `BranchE`, `TakenE`,
`ValidEReg` and `ReadyM`.

---

## Model it first

**1. Signed or unsigned?** Fill in the results for `A = 0x80000000`, `B = 0x00000001`.

| Expression | Result |
|---|---|
| `A >> 4` | |
| `A >>> 4` | |
| `$signed(A) >>> 4` | |
| `A < B` | |
| `$signed(A) < $signed(B)` | |

**2. The operand datapath.** Draw the block diagram of the operand selection and the
target computation in Execute. Use one `mux3`, two `mux2` and one `adder`. Label every
input, every select signal and every output with the signal names above. Then fill in
which inputs the multiplexers select:

| Instruction | `SrcAE` | `SrcBE` | `PCTargetE` | `PCSrcE` |
|---|---|---|---|---|
| `add` | | | – | 0 |
| `addi` | | | – | 0 |
| `lui` | | | – | 0 |
| `auipc` | | | – | 0 |
| `beq` (taken) | – | – | | |
| `jal` | – | – | | |
| `jalr` | | | | |

<details>
<summary><strong>Show the models</strong></summary>

| Expression | Result |
|---|---|
| `A >> 4` | `0x08000000` |
| `A >>> 4` | `0x08000000`: `A` is unsigned, zeros shift in |
| `$signed(A) >>> 4` | `0xF8000000` |
| `A < B` | 0: 2 147 483 648 is not below 1 |
| `$signed(A) < $signed(B)` | 1: −2 147 483 648 is below 1 |

```text
        FwdAE ──┤0╲                        WriteDataE ──┤0╲
          PCE ──┤1 │── SrcAE ──┐              ImmExtE ──┤1 │── SrcBE ──┐
            0 ──┤2╱            │                        └┬╱            │
                 └┬ ALUSrcAE   │                    ALUSrcBE           │
                               └────────► ALU ◄────────────────────────┘
                                           │ ALUResultE
                                           ▼
                                     {[31:1], 0} = JalrTargetE ──┤1╲
     PCE ──► (+) ◄── ImmExtE                                     │  │── PCTargetE
              └──────────── PCTargetBaseE ───────────────────────┤0╱
                                                                  └┬ JalrE
```

| Instruction | `SrcAE` | `SrcBE` | `PCTargetE` | `PCSrcE` |
|---|---|---|---|---|
| `add` | rs1 | rs2 | – | 0 |
| `addi` | rs1 | imm | – | 0 |
| `lui` | 0 | imm | – | 0 |
| `auipc` | PC | imm | – | 0 |
| `beq` (taken) | – | – | PC + imm | 1 |
| `jal` | – | – | PC + imm | 1 |
| `jalr` | rs1 | imm | (rs1 + imm) with bit 0 cleared | 1 |

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 03-execute
make
```

There are two module tests (`test_alu.py`, `test_branchcmp.py`) and one stage test
(`test_ieu.py`). The stage test uses your ALU and comparator. Until they pass, `ieu`
failures say little about `ieu` itself, so fix the module tests first.

### Step 1 — Logic operations and logical shifts

In `alu.sv`, add the case items for `ALU_AND`, `ALU_OR`, `ALU_XOR`, `ALU_SLL` and
`ALU_SRL`. The shift amount is the low five bits of `B`.

```sh
make COCOTB_TESTCASE=test_logic,test_shifts_logical
```

Expected: `alu  PASS  2/2`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 alu.sv -->
```systemverilog
      ALU_SLL:  Y = A << B[4:0];
      ALU_XOR:  Y = A ^ B;
      ALU_SRL:  Y = A >> B[4:0];
      ALU_OR:   Y = A | B;
      ALU_AND:  Y = A & B;
```

</details>

### Step 2 — Signed operations

Add `ALU_SLT`, `ALU_SLTU` and `ALU_SRA`. The comparisons give a 32-bit 0 or 1.

> **Hint.** A comparison is one bit wide. Extend it with zeros to 32 bits. For `SRA`, the
> result of `$signed(...) >>> ...` is signed, and `Y` is not: `$unsigned` makes the
> conversion visible.

```sh
make COCOTB_TESTCASE=test_set_less_than,test_shift_arithmetic
```

Expected: `alu  PASS  2/2`. A plain `make` now shows `alu  PASS  5/5`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 alu.sv -->
```systemverilog
      ALU_SLT:  Y = {31'b0, $signed(A) < $signed(B)};
      ALU_SLTU: Y = {31'b0, A < B};
      ...
      ALU_SRA:  Y = $unsigned($signed(A) >>> B[4:0]);
```

</details>

### Step 3 — The branch comparator

In `branchcmp.sv`, replace the constant with a `case` on `Funct3E`, one item per branch
of the table in the Background, and a default for the reserved encodings.

```sh
make COCOTB_TESTCASE=test_equal,test_signed,test_unsigned,test_reserved_never_taken
```

Expected: `branchcmp  PASS  4/4`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 branchcmp.sv -->
```systemverilog
  always_comb
    case (Funct3E)
      3'b000:  TakenE = (A == B);                    // beq
      3'b001:  TakenE = (A != B);                    // bne
      3'b100:  TakenE = ($signed(A) < $signed(B));   // blt
      3'b101:  TakenE = ($signed(A) >= $signed(B));  // bge
      3'b110:  TakenE = (A < B);                     // bltu
      3'b111:  TakenE = (A >= B);                    // bgeu
      default: TakenE = 1'b0;                        // reserved encodings
    endcase
```

</details>

### Step 4 — Operand selection

In `ieu.sv`, instantiate `srcamux` (a `mux3`) and `srcbmux` (a `mux2`) from your block
diagram, then delete the two default assignments. The input order of `srcamux` must
match the encoding of `SRCA_RF`, `SRCA_PC` and `SRCA_ZERO`.

> **Hint.** Look at how the given forwarding multiplexers `fwdamux` and `fwdbmux` are
> instantiated just above. The ports of the generic blocks are in
> [`hipv/rtl/generic/`](../hipv/rtl/generic/).

```sh
make COCOTB_TESTCASE=test_alu_ops,test_lui_auipc,test_forwarding,test_backpressure
```

Expected: `ieu  PASS  4/4`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 4 ieu.sv -->
```systemverilog
  mux3 #(32) srcamux(.D0(FwdAE), .D1(PCE), .D2(32'b0), .S(ALUSrcAE), .Y(SrcAE));
  mux2 #(32) srcbmux(.D0(WriteDataE), .D1(ImmExtE), .S(ALUSrcBE), .Y(SrcBE));
```

</details>

### Step 5 — Target and redirect

Instantiate `targetadd` (an `adder`) and `targetmux` (a `mux2`), drive `JalrTargetE`
and `PCSrcE`, and delete the defaults.

> **Hint.** `PCSrcE` is a product of three terms: the instruction is valid, it leaves
> Execute, and it changes the control flow. `test_redirect_waits_for_memory` holds
> `ReadyM` low with a taken branch in Execute.

```sh
make COCOTB_TESTCASE=test_branches,test_jal_jalr,test_redirect_waits_for_memory
```

Expected: `ieu  PASS  3/3`. A plain `make` now passes every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 5 ieu.sv -->
```systemverilog
  adder #(32) targetadd(.A(PCE), .B(ImmExtE), .Y(PCTargetBaseE));
  assign JalrTargetE = {ALUResultE[31:1], 1'b0};
  mux2 #(32) targetmux(.D0(PCTargetBaseE), .D1(JalrTargetE), .S(JalrE), .Y(PCTargetE));

  // redirect, qualified with the valid bit and gated to the retire cycle
  assign PCSrcE = ValidEReg & ReadyM & (JumpE | JalrE | (BranchE & TakenE));
```

</details>

---

## Checkpoints

- [ ] `make` passes every test of `alu`, `branchcmp` and `ieu`.
- [ ] Your block diagram and your instances agree, input by input.
- [ ] You can explain why `A >>> 4` on a `logic [31:0]` does not sign-extend.
- [ ] You can explain why the branch comparator gets `FwdAE` and `WriteDataE`, not
      `SrcAE` and `SrcBE`.
- [ ] You can explain what would go wrong if `PCSrcE` did not wait for `ReadyM`.

---

## Challenge

`jalr` uses the ALU for its target and `branchcmp` for nothing. A branch uses
`branchcmp` and the adder, and the ALU for nothing.

1. Could the branch use the ALU instead of `branchcmp`, for example by computing
   `A - B`? Which outputs would you need besides the result to decide all six
   conditions? (Look up the **zero**, **negative**, **carry** and **overflow** flags.)
2. Why would that version need a second adder for the target anyway?

There is no test for this Challenge. Discuss your answer with your neighbour.

---

## Solution

Try all the steps yourself first. These are the reference files from
[`hipv/rtl/core/ieu/`](../hipv/rtl/core/ieu/).

<details>
<summary><strong>Show the full solution: <code>alu.sv</code></strong></summary>

<!-- check: solution alu.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// alu
//
// Purpose: Arithmetic-logic unit for the HIPV core. Implements the
//          ten RV32I integer operations selected by ALUControl
//          (encoding in hipv_pkg). Shift amount is B[4:0].
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module alu (input  logic [31:0] A, B,
            input  logic [3:0]  ALUControl,
            output logic [31:0] Y);

  import hipv_pkg::*;

  always_comb
    case (ALUControl)
      ALU_ADD:  Y = A + B;
      ALU_SUB:  Y = A - B;
      ALU_SLL:  Y = A << B[4:0];
      ALU_SLT:  Y = {31'b0, $signed(A) < $signed(B)};
      ALU_SLTU: Y = {31'b0, A < B};
      ALU_XOR:  Y = A ^ B;
      ALU_SRL:  Y = A >> B[4:0];
      ALU_SRA:  Y = $unsigned($signed(A) >>> B[4:0]);
      ALU_OR:   Y = A | B;
      ALU_AND:  Y = A & B;
      default:  Y = 32'b0;
    endcase

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>branchcmp.sv</code></strong></summary>

<!-- check: solution branchcmp.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// branchcmp
//
// Purpose: Branch comparator. Evaluates the RV32I branch condition
//          selected by funct3 on the (forwarded) register operands,
//          independently of the ALU.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module branchcmp (input  logic [31:0] A, B,
                  input  logic [2:0]  Funct3E,
                  output logic        TakenE);

  always_comb
    case (Funct3E)
      3'b000:  TakenE = (A == B);                    // beq
      3'b001:  TakenE = (A != B);                    // bne
      3'b100:  TakenE = ($signed(A) < $signed(B));   // blt
      3'b101:  TakenE = ($signed(A) >= $signed(B));  // bge
      3'b110:  TakenE = (A < B);                     // bltu
      3'b111:  TakenE = (A >= B);                    // bgeu
      default: TakenE = 1'b0;                        // reserved encodings
    endcase

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>ieu.sv</code></strong></summary>

<!-- check: solution ieu.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// ieu
//
// Purpose: Integer Execution Unit for the HIPV core (E stage).
//          Holds the D/E pipeline register (elastic valid/ready),
//          selects ALU operands through the forwarding muxes
//          (ForwardAE/ForwardBE from the hazard unit) and the operand
//          source muxes (register/PC/zero, register/immediate), runs
//          the ALU and the branch comparator, and computes the
//          branch/jump target. PCSrcE/PCTargetE redirect the Fetch
//          stage and flush Decode; the branch itself continues to the
//          Memory stage. PCSrcE is gated with ReadyM so the redirect
//          fires exactly in the cycle the instruction leaves E; while
//          the Memory stage stalls (e.g. a load in flight) forwarded
//          operands may not be resolved yet and must not redirect.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module ieu (input  logic        clk, reset,
            // handshake with the Decode stage
            input  logic        ValidD,
            output logic        ReadyE,
            // inputs from Decode
            input  logic [31:0] RD1D, RD2D, ImmExtD, PCD, PCPlus4D,
            input  logic [4:0]  Rs1D, Rs2D, RdD,
            input  logic [2:0]  Funct3D,
            input  logic        RegWriteD, MemWriteD, BranchD, JumpD, JalrD,
            input  logic [1:0]  ResultSrcD, ALUSrcAD,
            input  logic        ALUSrcBD,
            input  logic [3:0]  ALUControlD,
            // forwarding (from the hazard unit and later stages)
            input  logic [1:0]  ForwardAE, ForwardBE,
            input  logic [31:0] ForwardDataM, ResultW,
            // redirect to Fetch/Decode
            output logic        PCSrcE,
            output logic [31:0] PCTargetE,
            // handshake with the Memory stage
            output logic        ValidE,
            input  logic        ReadyM,
            // stage outputs to Memory
            output logic [31:0] ALUResultE, WriteDataE, PCPlus4E,
            output logic [4:0]  RdE,
            output logic [4:0]  Rs1E, Rs2E,
            output logic [2:0]  Funct3E,
            output logic        RegWriteE, MemWriteE,
            output logic [1:0]  ResultSrcE);

  logic [31:0] RD1E, RD2E, ImmExtE, PCE;
  logic [31:0] FwdAE, SrcAE, SrcBE, PCTargetBaseE, JalrTargetE;
  logic        BranchE, JumpE, JalrE, TakenE;
  logic [1:0]  ALUSrcAE;
  logic        ALUSrcBE;
  logic [3:0]  ALUControlE;
  logic        EnDE, ValidEReg, HoldE;
  logic [31:0] RD1NextE, RD2NextE;

  // D/E handshake: accept when the stage is empty or being drained
  assign ReadyE = ~ValidEReg | ReadyM;
  assign EnDE   = ValidD & ReadyE;
  assign ValidE = ValidEReg;

  // D/E valid bit
  always_ff @(posedge clk)
    if (reset) ValidEReg <= 1'b0;
    else if (ReadyE) ValidEReg <= ValidD;

  // D/E pipeline registers
  // While an instruction waits in E, refresh its register operands with
  // the forwarded values: the producer can retire from W (and stop being
  // forwarded) before this instruction leaves E.
  assign HoldE = ValidEReg & ~ReadyM;
  mux2 #(32) rd1mux(.D0(FwdAE), .D1(RD1D), .S(EnDE), .Y(RD1NextE));
  mux2 #(32) rd2mux(.D0(WriteDataE), .D1(RD2D), .S(EnDE), .Y(RD2NextE));
  flopenr #(32) rd1reg(.clk(clk), .reset(reset), .en(EnDE | HoldE), .D(RD1NextE), .Q(RD1E));
  flopenr #(32) rd2reg(.clk(clk), .reset(reset), .en(EnDE | HoldE), .D(RD2NextE), .Q(RD2E));
  flopenr #(32) immreg(.clk(clk), .reset(reset), .en(EnDE), .D(ImmExtD), .Q(ImmExtE));
  flopenr #(32) pcreg(.clk(clk), .reset(reset), .en(EnDE), .D(PCD), .Q(PCE));
  flopenr #(32) pcplus4reg(.clk(clk), .reset(reset), .en(EnDE), .D(PCPlus4D), .Q(PCPlus4E));
  flopenr #(15) regsreg(.clk(clk), .reset(reset), .en(EnDE),
                        .D({Rs1D, Rs2D, RdD}), .Q({Rs1E, Rs2E, RdE}));
  flopenr #(3)  funct3reg(.clk(clk), .reset(reset), .en(EnDE), .D(Funct3D), .Q(Funct3E));
  flopenr #(14) ctrlreg(.clk(clk), .reset(reset), .en(EnDE),
                        .D({RegWriteD, MemWriteD, BranchD, JumpD, JalrD, ResultSrcD,
                            ALUSrcAD, ALUSrcBD, ALUControlD}),
                        .Q({RegWriteE, MemWriteE, BranchE, JumpE, JalrE, ResultSrcE,
                            ALUSrcAE, ALUSrcBE, ALUControlE}));

  // forwarding muxes: register operand / ResultW / ForwardDataM
  mux3 #(32) fwdamux(.D0(RD1E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardAE), .Y(FwdAE));
  mux3 #(32) fwdbmux(.D0(RD2E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardBE), .Y(WriteDataE));

  // ALU operand selection: A = rs1/PC/zero, B = rs2/immediate
  mux3 #(32) srcamux(.D0(FwdAE), .D1(PCE), .D2(32'b0), .S(ALUSrcAE), .Y(SrcAE));
  mux2 #(32) srcbmux(.D0(WriteDataE), .D1(ImmExtE), .S(ALUSrcBE), .Y(SrcBE));

  // ALU and branch comparator (comparator uses the forwarded operands)
  alu alu(.A(SrcAE), .B(SrcBE), .ALUControl(ALUControlE), .Y(ALUResultE));
  branchcmp bcmp(.A(FwdAE), .B(WriteDataE), .Funct3E(Funct3E), .TakenE(TakenE));

  // branch/jump target: PC + imm for branch/jal, ALU (rs1 + imm) for jalr
  adder #(32) targetadd(.A(PCE), .B(ImmExtE), .Y(PCTargetBaseE));
  assign JalrTargetE = {ALUResultE[31:1], 1'b0};
  mux2 #(32) targetmux(.D0(PCTargetBaseE), .D1(JalrTargetE), .S(JalrE), .Y(PCTargetE));

  // redirect, qualified with the valid bit and gated to the retire cycle
  assign PCSrcE = ValidEReg & ReadyM & (JumpE | JalrE | (BranchE & TakenE));

endmodule
```

</details>

---

## What's next

In [**Exercise 4 — Memory access and writeback**](../04-memory-writeback/README.md) you connect Execute to the data bus:
load and store bytes, and choose the value that is written back.
