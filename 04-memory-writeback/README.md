# Exercise 4 — Memory access and writeback

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this exercise you connect the core to its data memory. The **Memory** stage (LSU) runs
one OBI bus transaction for each load and store. You write its control FSM `lsuctrl`,
from a written specification and with nothing else given. Then you write the store and
load **byte lanes** in `lsu`, and the result multiplexer of the **Writeback** stage
`wbu`.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core:  IFU → IDU → IEU → LSU → WBU              │
 │                                 ▲     ▲ this exercise │
 │                                 │ lsuctrl, lsu, wbu   │
 │  ┌─────────────────────────────────────────────────┐  │
 │  │                   obi_xbar                      │  │
 │  └──┬──────────┬──────────┬──────────┬──────────┬──┘  │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 └───────────────────────────────────────────────────────┘
```

About 50 minutes for Steps 1–4.

> Read [§9 *Memory access and writeback*](../book/src/processor/memory-writeback.md)
> before you start.

---

## What you'll practise

- Writing a complete **FSM from a specification**: state type, state register, next-state
  logic and outputs.
- Telling a **Mealy** output (depends on the inputs) from a **Moore** output (depends on
  the state only), and choosing between them.
- Steering data to **byte lanes** with shifts and byte enables.
- **Sign and zero extension** of narrow values.

---

## Background

**One transaction per instruction.** The data port is an OBI master, like the fetch port
in Exercise 1. The LSU puts the address on the bus and raises `ObiReqM`. The memory
accepts it with `ObiGntM`, and some cycles later it answers with `ObiRvalidM` and the
read data `ObiRdataM`. Stores get an answer too, without data. While a load or store
is in progress, the stage keeps `ReadyM` low, so the instruction behind it waits in
Execute.

The rest of `lsu` (given) tells the FSM that a memory instruction is in the stage
(`MemReqM`). It uses the FSM's outputs: `ObiReqM` goes to the bus, `CaptureM` loads
`ObiRdataM` into the register `ReadRawM`, and `DoneM` says that the result is ready
for Writeback.

**Byte lanes.** The bus is 32 bits wide and word-addressed: `ObiAddrM` always has
`[1:0] = 00`. A byte at address `0x42` is in **lane** 2 (bits 23:16) of the word at
`0x40`. For a store, the LSU moves the data to the lane and sets one **byte enable** bit
per lane that is written (`ObiBeM`). For a load, it reads the whole word, moves the
addressed lane down to bits 7:0, and extends it to 32 bits.

| `Funct3M` | Store | Load | Size |
|---|---|---|---|
| `000` | `sb` | `lb`: sign-extend | byte |
| `001` | `sh` | `lh`: sign-extend | half |
| `010` | `sw` | `lw` | word |
| `100` | | `lbu`: zero-extend | byte |
| `101` | | `lhu`: zero-extend | half |

`Funct3M[1:0]` is the size; `Funct3M[2]` is "unsigned". HIPV does not check
alignment: a halfword at offset 1 or 3 or a word at a non-zero offset is not supported.

**Writeback** writes one of three values to `rd`: the ALU result, the load data, or
PC + 4 (for `jal` and `jalr`), selected by `ResultSrcW`.

## Interface

| Module | Port | Dir | Width | Meaning |
|---|---|---|---|---|
| `lsuctrl` | `MemReqM` | in | 1 | A valid load or store is in M |
| | `ObiGntM` | in | 1 | The memory accepts the request |
| | `ObiRvalidM` | in | 1 | The memory's response is valid |
| | `ReadyW` | in | 1 | Writeback takes the result |
| | `ObiReqM` | out | 1 | Request to the memory |
| | `CaptureM` | out | 1 | Store `ObiRdataM` in `ReadRawM` |
| | `DoneM` | out | 1 | The access is finished: the result is valid |
| `lsu` (signals you drive) | `ObiWdataM` | out | 32 | Store data, in its byte lanes |
| | `ObiBeM` | out | 4 | Byte enables |
| | `ReadShiftM` | internal | 32 | `ReadRawM` with the addressed byte in lane 0 |
| | `ReadDataM` | out | 32 | Load result |
| `wbu` (signal you drive) | `ResultW` | out | 32 | The value written to `rd` |

Signals you use in `lsu`: `WriteDataM` (rs2 of a store), `ReadRawM`, `Funct3M`, and
`AddrLsbM` (`ALUResultM[1:0]`, the byte offset).

---

## Model it first

**1. The FSM.** Read the header of `lsuctrl.sv`: it is the whole specification. Draw the
state diagram with three states, `IDLE`, `WAIT_RESP` and `DONE`. Label every arc with its
condition. Then write down, for each output, the states (and inputs) in which it is 1.

| Output | 1 when |
|---|---|
| `ObiReqM` | |
| `CaptureM` | |
| `DoneM` | |

**2. Byte lanes.** Fill in the bus signals for `WriteDataM = 0x0000BEEF`:

| Instruction | Address | `ObiAddrM` | `ObiBeM` | `ObiWdataM` |
|---|---|---|---|---|
| `sw` | `0x40` | `0x40` | `1111` | `0x0000BEEF` |
| `sb` | `0x41` | | | |
| `sb` | `0x43` | | | |
| `sh` | `0x42` | | | |

And the load results for the word `0x8091A2B3` at `0x80`:

| Instruction | Address | `ReadShiftM` | `ReadDataM` |
|---|---|---|---|
| `lb` | `0x80` | | |
| `lbu` | `0x83` | | |
| `lh` | `0x82` | | |

<details>
<summary><strong>Show the models</strong></summary>

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> WAIT_RESP: MemReqM & ObiGntM
    WAIT_RESP --> DONE: ObiRvalidM
    DONE --> IDLE: ReadyW
```

Every state holds when its condition is false.

| Output | 1 when |
|---|---|
| `ObiReqM` | in `IDLE` **and** `MemReqM` (Mealy: the request goes out in the first cycle) |
| `CaptureM` | in `WAIT_RESP` **and** `ObiRvalidM` (Mealy: the data is only valid in that cycle) |
| `DoneM` | in `DONE` (Moore) |

| Instruction | Address | `ObiAddrM` | `ObiBeM` | `ObiWdataM` |
|---|---|---|---|---|
| `sw` | `0x40` | `0x40` | `1111` | `0x0000BEEF` |
| `sb` | `0x41` | `0x40` | `0010` | `0x00BEEF00` |
| `sb` | `0x43` | `0x40` | `1000` | `0xEF000000` |
| `sh` | `0x42` | `0x40` | `1100` | `0xBEEF0000` |

Only the lanes with an enable bit reach the memory, so the extra bits of `0x00BEEF00`
do no harm.

| Instruction | Address | `ReadShiftM` | `ReadDataM` |
|---|---|---|---|
| `lb` | `0x80` | `0x8091A2B3` | `0xFFFFFFB3` |
| `lbu` | `0x83` | `0x00000080` | `0x00000080` |
| `lh` | `0x82` | `0x00008091` | `0xFFFF8091` |

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 04-memory-writeback
make
```

`test_lsuctrl.py` tests the FSM through its ports only, so it does not matter how you
name your states. `test_lsu.py` tests the whole Memory stage with a model of the data
memory, and `test_wbu.py` the Writeback stage.

### Step 1 — The control FSM

In `lsuctrl.sv`, write the FSM from your state diagram: a state type, a state register,
next-state logic and the outputs. Delete the three constants.

> **Hint.** Exercise 1's `ifuctrl` has the same structure. Use a default assignment
> `NextState = State` and a `default` case item, so the next-state logic has no latch.

```sh
make COCOTB_TESTCASE=test_idle_without_request,test_request_in_first_cycle,test_wait_for_response,test_done_until_writeback_ready,test_back_to_back,test_reset
```

Expected: `lsuctrl  PASS  6/6`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 lsuctrl.sv -->
```systemverilog
  typedef enum logic [1:0] {IDLE, WAIT_RESP, DONE} statetype;

  statetype State, NextState;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= IDLE;
    else       State <= NextState;

  // next state logic
  always_comb begin
    NextState = State;  // default: hold
    case (State)
      IDLE:      if (MemReqM & ObiGntM) NextState = WAIT_RESP;
      WAIT_RESP: if (ObiRvalidM)        NextState = DONE;
      DONE:      if (ReadyW)            NextState = IDLE;
      default:   NextState = IDLE;
    endcase
  end

  // outputs
  assign ObiReqM  = (State == IDLE) & MemReqM;
  assign CaptureM = (State == WAIT_RESP) & ObiRvalidM;
  assign DoneM    = (State == DONE);
```

</details>

### Step 2 — Stores

In `lsu.sv`, drive `ObiWdataM` and `ObiBeM` from your byte-lane table.

> **Hint.** A shift by `{AddrLsbM, 3'b000}` is a shift by 8 × offset bits. The byte
> enables are a `case` on the size `Funct3M[1:0]`.

```sh
make COCOTB_TESTCASE=test_store_word,test_store_byte_half
```

Expected: `lsu  PASS  2/2`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 lsu.sv -->
```systemverilog
  assign ObiWdataM = WriteDataM << {AddrLsbM, 3'b000};

  always_comb
    case (Funct3M[1:0])
      2'b00:   ObiBeM = 4'b0001 << AddrLsbM;              // sb/lb
      2'b01:   ObiBeM = AddrLsbM[1] ? 4'b1100 : 4'b0011;  // sh/lh
      default: ObiBeM = 4'b1111;                          // sw/lw
    endcase
```

</details>

### Step 3 — Loads

Drive `ReadShiftM`, then `ReadDataM` with a `case` on `Funct3M`.

```sh
make COCOTB_TESTCASE=test_loads,test_memory_stall
```

Expected: `lsu  PASS  2/2`. A plain `make` now shows `lsuctrl` and `lsu` passing.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 lsu.sv -->
```systemverilog
  assign ReadShiftM = ReadRawM >> {AddrLsbM, 3'b000};

  always_comb
    case (Funct3M)
      3'b000:  ReadDataM = {{24{ReadShiftM[7]}}, ReadShiftM[7:0]};    // lb
      3'b001:  ReadDataM = {{16{ReadShiftM[15]}}, ReadShiftM[15:0]};  // lh
      3'b100:  ReadDataM = {24'b0, ReadShiftM[7:0]};                  // lbu
      3'b101:  ReadDataM = {16'b0, ReadShiftM[15:0]};                 // lhu
      default: ReadDataM = ReadShiftM;                                // lw
    endcase
```

</details>

### Step 4 — The writeback result

In `wbu.sv`, instantiate `resultmux`, a `mux3`, and delete the default. The input order
must match `RESULT_ALU`, `RESULT_MEM` and `RESULT_PC4`.

```sh
make COCOTB_TESTCASE=test_result_mux
```

Expected: `wbu  PASS  1/1`. A plain `make` now passes every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 4 wbu.sv -->
```systemverilog
  mux3 #(32) resultmux(.D0(ALUResultW), .D1(ReadDataW), .D2(PCPlus4W),
                       .S(ResultSrcW), .Y(ResultW));
```

</details>

---

## Checkpoints

- [ ] `make` passes every test of `lsuctrl`, `lsu` and `wbu`.
- [ ] Your state diagram and your next-state logic agree, arc by arc.
- [ ] You can explain why `ObiReqM` is a Mealy output, and what a Moore `ObiReqM` would
      cost (look at `test_request_in_first_cycle`).
- [ ] You can explain why `ObiReqM` must be low in `WAIT_RESP`, although `MemReqM` is
      still high.
- [ ] You can explain why `lb` and `lbu` read the same bus word but give different results.

---

## Challenge

HIPV ignores misaligned accesses: `lw` from `0x41` simply reads the word at `0x40`
shifted by one byte.

1. Write the condition `MisalignedM` that is 1 for a halfword access at an odd address
   and for a word access at a non-zero offset.
2. RISC-V lets a core trap on a misaligned access. Which signals would the LSU need to
   report one, and what must happen to the instruction instead of the bus transaction?

There is no test for this Challenge.

---

## Solution

Try all the steps yourself first. These are the reference files from
[`hipv/rtl/core/lsu/`](../hipv/rtl/core/lsu/) and
[`hipv/rtl/core/wbu/`](../hipv/rtl/core/wbu/).

<details>
<summary><strong>Show the full solution: <code>lsuctrl.sv</code></strong></summary>

<!-- check: solution lsuctrl.sv -->
```systemverilog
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

  typedef enum logic [1:0] {IDLE, WAIT_RESP, DONE} statetype;

  statetype State, NextState;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= IDLE;
    else       State <= NextState;

  // next state logic
  always_comb begin
    NextState = State;  // default: hold
    case (State)
      IDLE:      if (MemReqM & ObiGntM) NextState = WAIT_RESP;
      WAIT_RESP: if (ObiRvalidM)        NextState = DONE;
      DONE:      if (ReadyW)            NextState = IDLE;
      default:   NextState = IDLE;
    endcase
  end

  // outputs
  assign ObiReqM  = (State == IDLE) & MemReqM;
  assign CaptureM = (State == WAIT_RESP) & ObiRvalidM;
  assign DoneM    = (State == DONE);

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>lsu.sv</code></strong></summary>

<!-- check: solution lsu.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// lsu
//
// Purpose: Load/Store Unit for the HIPV core (M stage).
//          Holds the E/M pipeline register. Non-memory instructions
//          pass through in one cycle. Loads and stores run one OBI
//          transaction on the data port (req/gnt, rvalid/rdata with
//          we/be/wdata for stores); the stage presents ValidM only
//          when the transaction is complete, so ReadyM back-pressures
//          the Execute stage during the access.
//          Byte/halfword accesses are aligned with byte enables and
//          the read data is shifted and sign/zero extended by funct3.
//          ForwardDataM feeds the forwarding mux in Execute: the load
//          data for loads, the ALU result otherwise.
//          Misaligned accesses are not detected (no traps yet).
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module lsu (input  logic        clk, reset,
            // handshake with the Execute stage
            input  logic        ValidE,
            output logic        ReadyM,
            // inputs from Execute
            input  logic [31:0] ALUResultE, WriteDataE, PCPlus4E,
            input  logic [4:0]  RdE,
            input  logic [2:0]  Funct3E,
            input  logic        RegWriteE, MemWriteE,
            input  logic [1:0]  ResultSrcE,
            // handshake with the Writeback stage
            output logic        ValidM,
            input  logic        ReadyW,
            // stage outputs to Writeback
            output logic [31:0] ALUResultM, ReadDataM, PCPlus4M,
            output logic [4:0]  RdM,
            output logic        RegWriteM,
            output logic [1:0]  ResultSrcM,
            // forwarding to Execute
            output logic [31:0] ForwardDataM,
            // OBI master port to data memory
            output logic        ObiReqM,
            input  logic        ObiGntM,
            output logic [31:0] ObiAddrM,
            output logic        ObiWeM,
            output logic [3:0]  ObiBeM,
            output logic [31:0] ObiWdataM,
            input  logic        ObiRvalidM,
            input  logic [31:0] ObiRdataM);

  import hipv_pkg::*;

  logic        ValidMReg, EnEM, MemOpM, MemReqM, DoneM, CaptureM;
  logic        RegWriteMReg, MemWriteM;
  logic [2:0]  Funct3M;
  logic [31:0] WriteDataM, ReadRawM, ReadShiftM;
  logic [1:0]  AddrLsbM;

  // E/M handshake: a memory instruction holds the stage until done
  assign MemOpM = MemWriteM | (ResultSrcM == RESULT_MEM);
  assign ValidM = ValidMReg & (~MemOpM | DoneM);
  assign ReadyM = ~ValidMReg | ((~MemOpM | DoneM) & ReadyW);
  assign EnEM   = ValidE & ReadyM;

  // E/M valid bit
  always_ff @(posedge clk)
    if (reset) ValidMReg <= 1'b0;
    else if (ReadyM) ValidMReg <= ValidE;

  // E/M pipeline registers
  flopenr #(32) alureg(.clk(clk), .reset(reset), .en(EnEM), .D(ALUResultE), .Q(ALUResultM));
  flopenr #(32) wdreg(.clk(clk), .reset(reset), .en(EnEM), .D(WriteDataE), .Q(WriteDataM));
  flopenr #(32) pcplus4reg(.clk(clk), .reset(reset), .en(EnEM), .D(PCPlus4E), .Q(PCPlus4M));
  flopenr #(5)  rdreg(.clk(clk), .reset(reset), .en(EnEM), .D(RdE), .Q(RdM));
  flopenr #(3)  funct3reg(.clk(clk), .reset(reset), .en(EnEM), .D(Funct3E), .Q(Funct3M));
  flopenr #(4)  ctrlreg(.clk(clk), .reset(reset), .en(EnEM),
                        .D({RegWriteE, MemWriteE, ResultSrcE}),
                        .Q({RegWriteMReg, MemWriteM, ResultSrcM}));

  // OBI transaction control FSM: one outstanding request per instruction
  assign MemReqM = ValidMReg & MemOpM;
  lsuctrl ctrl(.clk(clk), .reset(reset), .MemReqM(MemReqM),
               .ObiGntM(ObiGntM), .ObiRvalidM(ObiRvalidM), .ReadyW(ReadyW),
               .ObiReqM(ObiReqM), .CaptureM(CaptureM), .DoneM(DoneM));

  // raw read data register
  flopenr #(32) rawreg(.clk(clk), .reset(reset), .en(CaptureM), .D(ObiRdataM), .Q(ReadRawM));

  // address phase: word-aligned address, byte enables from size and offset
  assign AddrLsbM = ALUResultM[1:0];
  assign ObiAddrM = {ALUResultM[31:2], 2'b00};
  assign ObiWeM   = MemWriteM;
  assign ObiWdataM = WriteDataM << {AddrLsbM, 3'b000};

  always_comb
    case (Funct3M[1:0])
      2'b00:   ObiBeM = 4'b0001 << AddrLsbM;              // sb/lb
      2'b01:   ObiBeM = AddrLsbM[1] ? 4'b1100 : 4'b0011;  // sh/lh
      default: ObiBeM = 4'b1111;                          // sw/lw
    endcase

  // read data alignment and sign/zero extension
  assign ReadShiftM = ReadRawM >> {AddrLsbM, 3'b000};

  always_comb
    case (Funct3M)
      3'b000:  ReadDataM = {{24{ReadShiftM[7]}}, ReadShiftM[7:0]};    // lb
      3'b001:  ReadDataM = {{16{ReadShiftM[15]}}, ReadShiftM[15:0]};  // lh
      3'b100:  ReadDataM = {24'b0, ReadShiftM[7:0]};                  // lbu
      3'b101:  ReadDataM = {16'b0, ReadShiftM[15:0]};                 // lhu
      default: ReadDataM = ReadShiftM;                                // lw
    endcase

  // forwarding data for the Execute stage: load data or ALU result
  assign ForwardDataM = (ResultSrcM == RESULT_MEM) ? ReadDataM : ALUResultM;

  // register write indication, qualified with the stage valid bit
  assign RegWriteM = RegWriteMReg & ValidMReg;

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>wbu.sv</code></strong></summary>

<!-- check: solution wbu.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// wbu
//
// Purpose: Writeback Unit for the HIPV core (W stage).
//          Holds the M/W pipeline register and selects the writeback
//          result (ALU result, load data or PC+4). RegWriteW is
//          qualified with the stage valid bit and drives the register
//          file write port in the Decode stage directly. Writeback
//          never stalls (ReadyW is constant 1).
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module wbu (input  logic        clk, reset,
            // handshake with the Memory stage
            input  logic        ValidM,
            output logic        ReadyW,
            // inputs from Memory
            input  logic [31:0] ALUResultM, ReadDataM, PCPlus4M,
            input  logic [4:0]  RdM,
            input  logic        RegWriteM,
            input  logic [1:0]  ResultSrcM,
            // writeback outputs (to the register file and hazard unit)
            output logic        ValidW,
            output logic        RegWriteW,
            output logic [4:0]  RdW,
            output logic [31:0] ResultW);

  logic [31:0] ALUResultW, ReadDataW, PCPlus4W;
  logic        RegWriteWReg;
  logic [1:0]  ResultSrcW;
  logic        EnMW;

  // writeback never stalls
  assign ReadyW = 1'b1;
  assign EnMW   = ValidM & ReadyW;

  // M/W valid bit
  always_ff @(posedge clk)
    if (reset) ValidW <= 1'b0;
    else ValidW <= EnMW;

  // M/W pipeline registers
  flopenr #(32) alureg(.clk(clk), .reset(reset), .en(EnMW), .D(ALUResultM), .Q(ALUResultW));
  flopenr #(32) rdatareg(.clk(clk), .reset(reset), .en(EnMW), .D(ReadDataM), .Q(ReadDataW));
  flopenr #(32) pcplus4reg(.clk(clk), .reset(reset), .en(EnMW), .D(PCPlus4M), .Q(PCPlus4W));
  flopenr #(8)  ctrlreg(.clk(clk), .reset(reset), .en(EnMW),
                        .D({RegWriteM, RdM, ResultSrcM}),
                        .Q({RegWriteWReg, RdW, ResultSrcW}));

  // result selection
  mux3 #(32) resultmux(.D0(ALUResultW), .D1(ReadDataW), .D2(PCPlus4W),
                       .S(ResultSrcW), .Y(ResultW));

  // register write, qualified with the stage valid bit
  assign RegWriteW = RegWriteWReg & ValidW;

endmodule
```

</details>

---

## What's next

In [**Exercise 5 — Hazards and forwarding**](../05-hazards/README.md) you write the forwarding unit that lets an instruction use
a result before it is written back.
