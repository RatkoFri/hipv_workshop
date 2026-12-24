# Exercise 5 — Hazards and forwarding

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

An instruction in Execute may need a register that an older instruction has computed
but not yet written back. In this exercise you write the **hazard unit** `hazard`, which
finds such dependencies and selects the newer value from the Memory or Writeback stage.
This is called **forwarding**. Then you run the whole core with your hazard unit and read
the waveforms of a program in which both forwarding paths are used.

```text
 hipv_core
 ┌───────────────────────────────────────────────────────┐
 │   IFU ──► IDU ──► IEU ──► LSU ──► WBU                 │
 │                    ▲  ▲    │       │                  │
 │       ForwardAE/BE │  └────┴───────┘ ForwardDataM,    │
 │                ┌───┴────┐            ResultW          │
 │                │ hazard │ ◄── Rs1E, Rs2E, RdM, RdW,   │
 │                └────────┘     RegWriteM, RegWriteW    │
 │                  ▲ this exercise                      │
 └───────────────────────────────────────────────────────┘
```

Part 1 (Steps 1–3, the hazard unit) takes about 30 minutes. Part 2 (Steps 4–5, the
waveforms) takes about 45 minutes.

> Read [§10 *Hazards and forwarding*](../book/src/processor/hazards.md) before you start.

---

## What you'll practise

- Writing **priority logic** as an `if` / `else if` chain, and choosing the priority.
- Qualifying a match with a **write enable** and an **exception** (`x0`).
- **Reading waveforms**: following one instruction through the pipeline by its PC.
- Connecting what you see in a waveform to the RTL that produced it.

---

## Background

The forwarding multiplexers in Execute (given in Exercise 3) have three inputs:

| `ForwardAE` / `ForwardBE` | Operand comes from | Used when |
|---|---|---|
| `FWD_RF` | the register file, read in Decode | no newer value exists |
| `FWD_WB` | `ResultW`, the instruction in Writeback | it writes the register |
| `FWD_MEM` | `ForwardDataM`, the instruction in Memory | it writes the register |

`ForwardDataM` is the ALU result, or the load data for a load. A newer value exists when
the instruction in M or W writes (`RegWriteM`, `RegWriteW`) the register that Execute
reads (`Rs1E`, `Rs2E`). Both `RegWrite` signals are already 0 for bubbles.

> **Not the classic pipeline.** Textbook five-stage pipelines (for example Harris &
> Harris) have a hazard unit with `StallF`, `StallD`, `FlushD` and `FlushE` outputs, and
> stall a load-use dependency for one cycle. HIPV has none of these. Its stages are
> **elastic**: each one passes an instruction on with valid/ready. A load keeps `ReadyM`
> low until its data has arrived. The dependent instruction waits in Execute by itself
> and then takes the load data from `ForwardDataM`. The hazard unit only forwards, so it
> is purely combinational.

## Interface

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `Rs1E`, `Rs2E` | in | 5 | Source registers of the instruction in Execute |
| `RdM`, `RegWriteM` | in | 5, 1 | Destination and write enable of the instruction in Memory |
| `RdW`, `RegWriteW` | in | 5, 1 | Destination and write enable of the instruction in Writeback |
| `ForwardAE` | out | 2 | Select for operand A (`rs1`) |
| `ForwardBE` | out | 2 | Select for operand B (`rs2`) |

---

## Model it first

Fill in `ForwardAE` for each situation. "M writes x5" means `RegWriteM = 1` and
`RdM = 5`.

| # | `Rs1E` | Instruction in M | Instruction in W | `ForwardAE` |
|---|---|---|---|---|
| 1 | x5 | writes x5 | writes x6 | |
| 2 | x5 | writes x6 | writes x5 | |
| 3 | x5 | writes x5 | writes x5 | |
| 4 | x5 | `sw` with `rd` field 5 (no write) | writes x7 | |
| 5 | x0 | writes x0 (`addi x0, x1, 5`) | writes x6 | |

Then write the rule for `ForwardAE` as a priority list: "if … then …, else if … then …,
else …".

<details>
<summary><strong>Show the model</strong></summary>

| # | `ForwardAE` | Why |
|---|---|---|
| 1 | `FWD_MEM` | only M has the value |
| 2 | `FWD_WB` | only W has the value |
| 3 | `FWD_MEM` | both write x5; M is the newer instruction, so its value is the current one |
| 4 | `FWD_RF` | a store writes no register, whatever its `rd` field holds |
| 5 | `FWD_RF` | x0 always reads 0, even after an instruction "wrote" it |

1. If M writes `Rs1E` and `Rs1E` is not x0, then `FWD_MEM`;
2. else if W writes `Rs1E` and `Rs1E` is not x0, then `FWD_WB`;
3. else `FWD_RF`.

`ForwardBE` is the same rule with `Rs2E`.

</details>

---

## Part 1 — The hazard unit

### Step 0 — Run the tests

```sh
cd 05-hazards
make
```

`test_hazard.py` tests the hazard unit on its own. `test_programs.py` runs RV32I
programs on the core, built from the reference modules in `hipv/rtl` and **your**
`hazard.sv`.

### Step 1 — Forward from Memory

In `hazard.sv`, replace the defaults. Select `FWD_MEM` when the instruction in M writes
the register that Execute reads, and `FWD_RF` otherwise. Write one `always_comb` per
operand.

```sh
make COCOTB_TESTCASE=test_no_dependency,test_forward_from_m,test_load_use
```

Expected: `hazard  PASS  2/2` and `hipv_core  PASS  1/1`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 hazard.sv -->
```systemverilog
  always_comb
    if (RegWriteM & (Rs1E == RdM)) ForwardAE = FWD_MEM;
    else ForwardAE = FWD_RF;

  always_comb
    if (RegWriteM & (Rs2E == RdM)) ForwardBE = FWD_MEM;
    else ForwardBE = FWD_RF;
```

</details>

### Step 2 — Forward from Writeback

Add the Writeback case with the right priority.

```sh
make COCOTB_TESTCASE=test_forward_from_w,test_m_has_priority,test_arith_forwarding,test_branch_loop,test_forward_while_stalled,test_waveform_program
```

Expected: `hazard  PASS  2/2` and `hipv_core  PASS  5/5`
(`test_forward_while_stalled` runs twice, with two memory speeds).

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 hazard.sv -->
```systemverilog
  always_comb
    if (RegWriteM & (Rs1E == RdM)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW)) ForwardAE = FWD_WB;
    else ForwardAE = FWD_RF;
```

`ForwardBE` is the same with `Rs2E`.

</details>

### Step 3 — Never forward x0

An instruction may name `x0` as its destination: `addi x0, x1, 5` is legal and does
nothing. It still has `RegWrite = 1`, and its result is 14, not 0. Make sure such a
result is never forwarded.

```sh
make COCOTB_TESTCASE=test_x0_never_forwarded,test_x0_write
```

Expected: `hazard  PASS  1/1` and `hipv_core  PASS  1/1`. A plain `make` now passes
every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 hazard.sv -->
```systemverilog
  always_comb
    if (RegWriteM & (Rs1E == RdM) & (Rs1E != 5'b0)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW) & (Rs1E != 5'b0)) ForwardAE = FWD_WB;
    else ForwardAE = FWD_RF;

  always_comb
    if (RegWriteM & (Rs2E == RdM) & (Rs2E != 5'b0)) ForwardBE = FWD_MEM;
    else if (RegWriteW & (Rs2E == RdW) & (Rs2E != 5'b0)) ForwardBE = FWD_WB;
    else ForwardBE = FWD_RF;
```

</details>

---

## Part 2 — Reading the waveforms

The program of `test_waveform_program` in `test_programs.py` runs with a **slow data
memory**: 3 cycles to grant a request, 4 more to answer it.

| PC | Instruction | Effect |
|---|---|---|
| `0x00`, `0x04` | `lui x1, 0` / `addi x1, x1, 0x5A5` | x1 = 0x5A5 |
| `0x08`, `0x0C` | `lui x10, 0` / `addi x10, x10, 0x100` | x10 = 0x100 |
| `0x10` | `lw x5, 0(x10)` | x5 = mem[0x100] = 5 |
| `0x14` | `addi x1, x0, 0x134` | x1 = 0x134 |
| `0x18` | `sw x5, 4(x10)` | mem[0x104] = 5 |
| `0x1C` | `add x3, x1, x0` | x3 = 0x134 |
| `0x20` | `sw x3, 8(x10)` | mem[0x108] = 0x134 |
| `0x24` | `jal x0, 0` | spin |

There is no test for Part 2. Write your answers down, then compare them with the hidden
answers.

### Step 4 — Follow the instructions

```sh
make WAVES=1 COCOTB_TESTCASE=test_waveform_program
gtkwave dump_hipv_core.vcd
```

Add these signals of `hipv_core`: `clk`, `ValidE`, `ieu.PCE`, `ReadyM`, `Rs1E`, `Rs2E`,
`ForwardAE`, `ForwardBE`, `RdM`, `RegWriteM`, `RdW`, `RegWriteW`, `ForwardDataM`,
`ResultW` and `ieu.RD1E`. Show the 32-bit signals in hex. `ieu.PCE` tells you which
instruction is in Execute while `ValidE` is 1. The clock rises every 10 ns, starting at
0 ns.

1. Before the load, at what times does a new instruction enter Execute? How many
   cycles apart are they, and which module decides this?
2. With instructions that far apart, `addi x1, x1, 0x5A5` (`0x04`) needs x1 from
   `lui x1, 0` right before it. Is `ForwardAE` used for it? Where does the value come from?
3. For how many cycles is `ReadyM` low while `lw` (`0x10`) is in Memory? What happens to
   `addi` (`0x14`) during that time, and to the instructions behind it?

<details>
<summary><strong>Show the answers</strong></summary>

1. At 60, 90, 120, 150 and 180 ns: one instruction every 3 cycles. The fetch FSM
   `ifuctrl` (Exercise 1) has one request in flight and goes through `REQUEST`,
   `WAIT_RESP` and `DONE` for each instruction.
2. No: `ForwardAE` is `FWD_RF` while `0x04` is in Execute. When `0x04` was in Decode, the
   `lui` was in Writeback, and the register file's write-first bypass (Exercise 2)
   gave the new value. As long as instructions are 3 cycles apart, forwarding is not needed.
3. `ReadyM` is low from 190 ns to 260 ns, 8 cycles, and goes high at 270 ns when the
   data has arrived. `addi` enters Execute at 210 ns and waits there until 270 ns. Fetch
   and Decode keep going, so `sw` (`0x18`) waits in Decode and `add` (`0x1C`) in Fetch.
   The instructions **bunch up**: from now on they are one cycle apart.

</details>

### Step 5 — Find the forwarding

4. Find the cycle in which `sw x5, 4(x10)` (`0x18`) is in Execute and the `lw` in
   Writeback. What are `ForwardAE` and `ForwardBE`, and why?
5. In the next cycle `add x3, x1, x0` (`0x1C`) is in Execute. What are `ForwardAE`,
   `ResultW` and `ieu.RD1E`? Why does `RD1E` hold 0x5A5?
6. One cycle later the `addi` has left Writeback and `ForwardAE` is back to `FWD_RF`, yet
   the `add` stores the right value 0x134. Look at `ieu.RD1E` and at the code around
   `HoldE` in [`hipv/rtl/core/ieu/ieu.sv`](../hipv/rtl/core/ieu/ieu.sv). What keeps the value?
7. When is `sw x3, 8(x10)` (`0x20`) in Execute, and which forwarding path gives it x3?
8. At 100 ns, `ForwardAE` is `FWD_MEM` (2), but `ValidE` is 0. Is this a bug in the
   hazard unit?

<details>
<summary><strong>Show the answers</strong></summary>

4. At 280 ns. `ForwardBE` is `FWD_WB` (1): `rs2 = x5` is written by the `lw` in Writeback,
   and `ResultW` is 5. `ForwardAE` is `FWD_RF`: x10 was written long ago.
5. At 290 ns: `ForwardAE` is `FWD_WB`, `ResultW` is 0x134 (the `addi` in Writeback), and
   `RD1E` is 0x5A5. When the `add` was decoded, the `addi` had not written x1 yet, so the
   register file returned the old x1. `ReadyM` is low: the slow `sw` holds Memory.
6. The operand refresh in `ieu`: while the stage holds an instruction
   (`HoldE = ValidEReg & ~ReadyM`), `RD1E` and `RD2E` are loaded with the forwarded values
   `FwdAE` and `WriteDataE`. At the edge at 300 ns, `RD1E` takes 0x134 and keeps it.
   Without the refresh, the `add` would use 0x5A5. `test_forward_while_stalled` checks this.
7. At 380 ns, after the slow `sw` has finished. `ForwardBE` is `FWD_MEM` (2): the `add` is in
   Memory, and `ForwardDataM` is 0x134.
8. No. Execute holds a bubble, and `Rs1E` is left over from the instruction before.
   Nothing uses an operand of a bubble, so the hazard unit does not need `ValidE`.

</details>

---

## Checkpoints

- [ ] `make` passes every test of `hazard` and `hipv_core`.
- [ ] Your priority list from "Model it first" and your `if` / `else if` chain agree.
- [ ] You can explain why M has priority over W.
- [ ] You can explain why HIPV needs no stall signal for a load-use dependency.
- [ ] You can find an instruction in a waveform by its PC and say where its operands
      come from.

---

## Challenge

Write your own program test in `test_programs.py`. Copy `test_x0_write` and replace the
program: load a value with `lw`, then branch on it with `beq` at once. Pick the values so
that the branch is taken only if the loaded value reaches the comparator.

1. Predict `ForwardAE` or `ForwardBE` while the `beq` is in Execute.
2. Run your test with your hazard unit and check your prediction in the waveform.
3. Replace your `hazard.sv` with the starter (`git stash`) and run the test again. It
   must fail; if it passes, your program does not depend on forwarding.

---

## Solution

Try all the steps yourself first. This is the reference file from
[`hipv/rtl/core/hazard/`](../hipv/rtl/core/hazard/).

<details>
<summary><strong>Show the full solution: <code>hazard.sv</code></strong></summary>

<!-- check: solution hazard.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// hazard
//
// Purpose: Hazard unit for the HIPV core. Pure forwarding logic:
//          selects the Execute operands from the M stage (newest),
//          the W stage, or the D/E register (no dependency). x0 is
//          never forwarded.
//          No stall outputs are needed: the elastic valid/ready
//          handshake covers the classic load-use case. A load holds
//          the Memory stage (ReadyM = 0) until its data is available,
//          the dependent instruction waits in Execute, and
//          ForwardDataM then supplies the load data.
//          RegWriteM/RegWriteW inputs must already be qualified with
//          the stage valid bits (the LSU and WBU outputs are).
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module hazard (input  logic [4:0] Rs1E, Rs2E,
               input  logic [4:0] RdM, RdW,
               input  logic       RegWriteM, RegWriteW,
               output logic [1:0] ForwardAE, ForwardBE);

  import hipv_pkg::*;

  always_comb
    if (RegWriteM & (Rs1E == RdM) & (Rs1E != 5'b0)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW) & (Rs1E != 5'b0)) ForwardAE = FWD_WB;
    else ForwardAE = FWD_RF;

  always_comb
    if (RegWriteM & (Rs2E == RdM) & (Rs2E != 5'b0)) ForwardBE = FWD_MEM;
    else if (RegWriteW & (Rs2E == RdW) & (Rs2E != 5'b0)) ForwardBE = FWD_WB;
    else ForwardBE = FWD_RF;

endmodule
```

</details>

---

## What's next

In [**Exercise 6 — The core**](../06-core/README.md) you connect your own modules from Exercises 1–5 into the
complete processor.
