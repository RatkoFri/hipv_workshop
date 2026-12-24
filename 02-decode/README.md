# Exercise 2 — Instruction decode

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this exercise you build the three blocks inside the **Decode** stage (IDU): the
**immediate extension** `extend`, the **control decoder** `idudec`, and the
**register file** `regfile`. Decode turns the 32 bits of an instruction into
everything the later stages need: control signals, a 32-bit immediate, and the values
of the two source registers. The stage around them, `idu` with its pipeline registers
and handshake, is given.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core:  IFU → IDU → IEU → LSU → WBU              │
 │                     ▲ this exercise                   │
 │                     │ idu: extend, idudec, regfile    │
 │  ┌─────────────────────────────────────────────────┐  │
 │  │                   obi_xbar                      │  │
 │  └──┬──────────┬──────────┬──────────┬──────────┬──┘  │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 └───────────────────────────────────────────────────────┘
```

About 45 minutes for Steps 1–4. The Challenge is optional.

> Read [§7 *Instruction decode*](../book/src/processor/decode.md) before you start.

---

## What you'll practise

- Turning a **bit-field specification** into concatenation and replication.
- Writing a **decode table** as a `case` statement, one row per opcode, and spotting
  don't-care entries.
- Describing a **memory array**: a synchronous write port and combinational read ports.
- Giving one input priority over another (`x0`, and write-first bypass).

---

## Background

**Immediates.** RISC-V puts the immediate of an instruction in different places in
each format. The table is from the RISC-V specification. `imm[11]` means bit 11 of the
immediate; `inst[31]` means bit 31 of the instruction.

| Format | Used by | Instruction bits → immediate bits |
|---|---|---|
| I | `addi`, loads, `jalr` | `inst[31:20]` → `imm[11:0]` |
| S | stores | `inst[31:25]` → `imm[11:5]`, `inst[11:7]` → `imm[4:0]` |
| B | branches | `inst[31]` → `imm[12]`, `inst[7]` → `imm[11]`, `inst[30:25]` → `imm[10:5]`, `inst[11:8]` → `imm[4:1]`; `imm[0]` = 0 |
| U | `lui`, `auipc` | `inst[31:12]` → `imm[31:12]`; `imm[11:0]` = 0 |
| J | `jal` | `inst[31]` → `imm[20]`, `inst[19:12]` → `imm[19:12]`, `inst[20]` → `imm[11]`, `inst[30:21]` → `imm[10:1]`; `imm[0]` = 0 |

Every immediate except U is **sign-extended** to 32 bits: the top bits are copies of the
immediate's sign bit, which is always `inst[31]`.

**Control signals.** The decoder produces one control word per opcode. The encodings
(`IMM_S`, `SRCA_PC`, `RESULT_PC4`, …) are named constants in
[`hipv/config/hipv_pkg.sv`](../hipv/config/hipv_pkg.sv). What each signal does:

| Signal | Meaning |
|---|---|
| `RegWriteD` | The instruction writes register `rd` |
| `ImmSrcD` | Immediate format for `extend` |
| `ALUSrcAD` | ALU operand A: `SRCA_RF` (rs1), `SRCA_PC` (the PC) or `SRCA_ZERO` (0) |
| `ALUSrcBD` | ALU operand B: 0 = rs2, 1 = the immediate |
| `MemWriteD` | The instruction writes memory (a store) |
| `ResultSrcD` | What is written to `rd`: `RESULT_ALU`, `RESULT_MEM` (load data) or `RESULT_PC4` |
| `BranchD`, `JumpD`, `JalrD` | Conditional branch, `jal`, `jalr` |
| `ALUOpD` | `2'b10`: the ALU decoder looks at `funct3` and `funct7`; `2'b00`: add |

**Register file.** 32 registers of 32 bits. Register `x0` always reads 0, and writes to
it are ignored.

## Interface

| Module | Port | Dir | Width | Meaning |
|---|---|---|---|---|
| `extend` | `InstrD` | in | `[31:7]` | Instruction bits 31 to 7 |
| | `ImmSrcD` | in | 3 | Immediate format (`IMM_I`, `IMM_S`, `IMM_B`, `IMM_J`, `IMM_U`) |
| | `ImmExtD` | out | 32 | The 32-bit immediate |
| `idudec` | `OpD` | in | 7 | Opcode, `InstrD[6:0]` |
| | `Funct3D` | in | 3 | `InstrD[14:12]` |
| | `Funct7b5D` | in | 1 | `InstrD[30]` |
| | control signals | out | | See the table above |
| `regfile` | `clk` | in | 1 | Clock |
| | `A1`, `A2` | in | 5 | Read addresses |
| | `RD1`, `RD2` | out | 32 | Read data |
| | `A3`, `WD3`, `WE3` | in | 5, 32, 1 | Write address, data, enable |

---

## Model it first

**1. Immediates.** For each format, write the immediate as a list of fields from the
most significant bit down, the way you will write a concatenation. I is done for you.

| Format | `ImmExtD`, from bit 31 down to bit 0 |
|---|---|
| I | 20 × `inst[31]`, `inst[31:20]` |
| S | |
| B | |
| J | |
| U | |

**2. Decode table.** Fill in the control word of each opcode. Write `–` where the value
does not matter for that instruction. Two rows are given.

| Opcode | Example | `RegWrite` | `ImmSrc` | `ALUSrcA` | `ALUSrcB` | `MemWrite` | `ResultSrc` | `Branch` | `Jump` | `Jalr` | `ALUOp` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `OP_RTYPE` | `add` | 1 | – | `RF` | 0 | 0 | `ALU` | 0 | 0 | 0 | `10` |
| `OP_LOAD` | `lw` | 1 | `I` | `RF` | 1 | 0 | `MEM` | 0 | 0 | 0 | `00` |
| `OP_IALU` | `addi` | | | | | | | | | | |
| `OP_STORE` | `sw` | | | | | | | | | | |
| `OP_BRANCH` | `beq` | | | | | | | | | | |
| `OP_JAL` | `jal` | | | | | | | | | | |
| `OP_JALR` | `jalr` | | | | | | | | | | |
| `OP_LUI` | `lui` | | | | | | | | | | |
| `OP_AUIPC` | `auipc` | | | | | | | | | | |

<details>
<summary><strong>Show the models</strong></summary>

| Format | `ImmExtD`, from bit 31 down to bit 0 |
|---|---|
| I | 20 × `inst[31]`, `inst[31:20]` |
| S | 20 × `inst[31]`, `inst[31:25]`, `inst[11:7]` |
| B | 20 × `inst[31]`, `inst[7]`, `inst[30:25]`, `inst[11:8]`, `0` |
| J | 12 × `inst[31]`, `inst[19:12]`, `inst[20]`, `inst[30:21]`, `0` |
| U | `inst[31:12]`, 12 × `0` |

The B immediate has 13 bits (`imm[12:0]`), so it needs 19 copies of the sign bit; it
gets 20 because `inst[31]` is `imm[12]` itself. The same holds for J with 12 copies.

| Opcode | Example | `RegWrite` | `ImmSrc` | `ALUSrcA` | `ALUSrcB` | `MemWrite` | `ResultSrc` | `Branch` | `Jump` | `Jalr` | `ALUOp` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `OP_RTYPE` | `add` | 1 | – | `RF` | 0 | 0 | `ALU` | 0 | 0 | 0 | `10` |
| `OP_LOAD` | `lw` | 1 | `I` | `RF` | 1 | 0 | `MEM` | 0 | 0 | 0 | `00` |
| `OP_IALU` | `addi` | 1 | `I` | `RF` | 1 | 0 | `ALU` | 0 | 0 | 0 | `10` |
| `OP_STORE` | `sw` | 0 | `S` | `RF` | 1 | 1 | – | 0 | 0 | 0 | `00` |
| `OP_BRANCH` | `beq` | 0 | `B` | – | – | 0 | – | 1 | 0 | 0 | – |
| `OP_JAL` | `jal` | 1 | `J` | – | – | 0 | `PC4` | 0 | 1 | 0 | – |
| `OP_JALR` | `jalr` | 1 | `I` | `RF` | 1 | 0 | `PC4` | 0 | 0 | 1 | `00` |
| `OP_LUI` | `lui` | 1 | `U` | `ZERO` | 1 | 0 | `ALU` | 0 | 0 | 0 | `00` |
| `OP_AUIPC` | `auipc` | 1 | `U` | `PC` | 1 | 0 | `ALU` | 0 | 0 | 0 | `00` |

A branch compares rs1 and rs2 in a separate comparator and computes its target in a
separate adder, so the ALU operands do not matter. `jal` uses the same target adder.
`jalr` computes its target `rs1 + imm` on the ALU. In the code every `–` must still be
some value; HIPV uses `SRCA_RF`, 0, `RESULT_ALU`, and `ALUOp = 01` for branches.

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 02-decode
make
```

There is one test file per module (`test_extend.py`, `test_idudec.py`,
`test_regfile.py`) and one for the whole stage (`test_idu.py`). When a stage test
fails, look at the module tests first: they tell you which module is wrong.

### Step 1 — Immediate extension

In `extend.sv`, add the case items for `IMM_S`, `IMM_B`, `IMM_J` and `IMM_U`, from your
first table.

> **Hint.** `{a, b, c}` concatenates; `{20{x}}` repeats `x` twenty times. The result
> must be exactly 32 bits: count them.

```sh
make COCOTB_TESTCASE=test_s_format,test_b_format,test_j_format,test_u_format
```

Expected: `extend  PASS  4/4`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 extend.sv -->
```systemverilog
      IMM_S:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:25], InstrD[11:7]};
      IMM_B:   ImmExtD = {{20{InstrD[31]}}, InstrD[7], InstrD[30:25], InstrD[11:8], 1'b0};
      IMM_J:   ImmExtD = {{12{InstrD[31]}}, InstrD[19:12], InstrD[20], InstrD[30:21], 1'b0};
      IMM_U:   ImmExtD = {InstrD[31:12], 12'b0};
```

</details>

### Step 2 — The decode table

In `idudec.sv`, add one row per missing opcode, from your decode table. The column
comment above the `case` shows the order of the fields. Where your table has `–`, put
any legal value.

```sh
make COCOTB_TESTCASE=test_ialu_row,test_store_row,test_branch_row,test_jal_jalr_rows,test_lui_auipc_rows
```

Expected: `idudec  PASS  5/5`. The tests check only the signals that matter for each
instruction.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 idudec.sv -->
```systemverilog
      OP_IALU:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b10};
      OP_STORE:  ControlsD = {1'b0, IMM_S, SRCA_RF,   1'b1, 1'b1, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_BRANCH: ControlsD = {1'b0, IMM_B, SRCA_RF,   1'b0, 1'b0, RESULT_ALU, 1'b1, 1'b0, 1'b0, 2'b01};
      OP_JAL:    ControlsD = {1'b1, IMM_J, SRCA_RF,   1'b0, 1'b0, RESULT_PC4, 1'b0, 1'b1, 1'b0, 2'b00};
      OP_JALR:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_PC4, 1'b0, 1'b0, 1'b1, 2'b00};
      OP_LUI:    ControlsD = {1'b1, IMM_U, SRCA_ZERO, 1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_AUIPC:  ControlsD = {1'b1, IMM_U, SRCA_PC,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
```

</details>

### Step 3 — The register file

In `regfile.sv`, declare the storage, write the write port and the two read ports. Leave
out the bypass for now.

> **Hint.** An array of 32 words of 32 bits is `logic [31:0] RF[31:0];`: the width
> before the name, the number of entries after it. Indexing with a signal, `RF[A1]`,
> becomes a multiplexer.

```sh
make COCOTB_TESTCASE=test_write_then_read,test_no_write_without_we,test_x0_is_zero
```

Expected: `regfile  PASS  3/3`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 regfile.sv -->
```systemverilog
  logic [31:0] RF[31:0];

  // synchronous write port (writes to x0 are ignored)
  always_ff @(posedge clk)
    if (WE3 & (A3 != 5'b0)) RF[A3] <= WD3;

  // combinational read ports
  assign RD1 = (A1 == 5'b0) ? 32'b0 : RF[A1];
  assign RD2 = (A2 == 5'b0) ? 32'b0 : RF[A2];
```

</details>

### Step 4 — Write-first bypass

Writeback writes a register at the rising edge, but Decode reads it combinationally
during the same cycle. Make a read of the register being written return the new value
`WD3` at once. `x0` must still read 0.

```sh
make COCOTB_TESTCASE=test_write_first_bypass,test_regfile_bypass
```

Expected: `regfile  PASS  1/1` and `idu  PASS  1/1`. A plain `make` now shows
`idudec  7/8` and `idu  8/9`: the failing tests belong to the Challenge.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 4 regfile.sv -->
```systemverilog
  assign RD1 = (A1 == 5'b0) ? 32'b0 : (WE3 & (A1 == A3)) ? WD3 : RF[A1];
  assign RD2 = (A2 == 5'b0) ? 32'b0 : (WE3 & (A2 == A3)) ? WD3 : RF[A2];
```

The order of the conditions is the priority: `x0` first, then the bypass, then the
stored value.

</details>

---

## Checkpoints

- [ ] `make` shows `PASS` for `extend`, `regfile`, and all but one test of `idudec` and `idu`.
- [ ] Your decode table and your `case` rows agree, field by field.
- [ ] You can explain why the sign bit of every immediate is `inst[31]`, whatever the format.
- [ ] You can explain why a store has no meaningful `ResultSrc`.
- [ ] You can explain what goes wrong without the bypass when an instruction reads a
      register three instructions after it was written.

---

## Challenge

The ALU decoder (given) uses `RtypeSubD` to choose between `ALU_ADD` and `ALU_SUB` when
`funct3 = 000`. `sub` is the R-type instruction with `funct7[5] = 1`, so it is tempting
to write `RtypeSubD = Funct7b5D`.

**Model it first.** Encode `addi x1, x0, -1` by hand. What is bit 30 of the instruction?
Which opcode bit tells R-type (`0110011`) from I-type ALU (`0010011`)?

<details>
<summary><strong>Show the model</strong></summary>

`addi x1, x0, -1` is `0xFFF00093`: the immediate `-1` is `0xFFF` in bits 31:20, so bit 30
is 1. With `RtypeSubD = Funct7b5D`, this `addi` would subtract. `sub` exists only as
R-type; there is no `subi`. The two opcodes differ in bit 5, so `sub` is `Funct7b5D`
**and** `OpD[5]`. (For `srai` the same bit 30 is meant: there it is part of the
encoding, and the ALU decoder uses `Funct7b5D` alone.)

</details>

```sh
make COCOTB_TESTCASE=test_sub_only_in_rtype,test_rtype_decode
```

Expected: `idudec  PASS  1/1` and `idu  PASS  1/1`. A plain `make` passes every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step C idudec.sv -->
```systemverilog
  assign RtypeSubD = Funct7b5D & OpD[5];
```

</details>

---

## Solution

Try all the steps yourself first. These are the reference files from
[`hipv/rtl/core/idu/`](../hipv/rtl/core/idu/) and
[`hipv/rtl/core/regfile/`](../hipv/rtl/core/regfile/).

<details>
<summary><strong>Show the full solution: <code>extend.sv</code></strong></summary>

<!-- check: solution extend.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// extend
//
// Purpose: Immediate extension unit. Assembles and sign-extends the
//          immediate from the instruction word for the five RV32I
//          formats (I, S, B, U, J), selected by ImmSrcD.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module extend (input  logic [31:7] InstrD,
               input  logic [2:0]  ImmSrcD,
               output logic [31:0] ImmExtD);

  import hipv_pkg::*;

  always_comb
    case (ImmSrcD)
      IMM_I:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:20]};
      IMM_S:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:25], InstrD[11:7]};
      IMM_B:   ImmExtD = {{20{InstrD[31]}}, InstrD[7], InstrD[30:25], InstrD[11:8], 1'b0};
      IMM_J:   ImmExtD = {{12{InstrD[31]}}, InstrD[19:12], InstrD[20], InstrD[30:21], 1'b0};
      IMM_U:   ImmExtD = {InstrD[31:12], 12'b0};
      default: ImmExtD = 32'b0;
    endcase

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>idudec.sv</code></strong></summary>

<!-- check: solution idudec.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// idudec
//
// Purpose: Control decoder for the Decode stage. The main decoder
//          maps the opcode to a control word; the ALU decoder refines
//          ALUControlD from funct3/funct7 for R-type and I-type ALU
//          instructions. jalr computes its target on the ALU
//          (rs1 + imm); branch and jal targets use the dedicated
//          PC + imm adder in Execute.
//          Unimplemented opcodes (fence, system, ...) decode to an
//          all-zero control word and pass through as a nop.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module idudec (input  logic [6:0] OpD,
               input  logic [2:0] Funct3D,
               input  logic       Funct7b5D,
               output logic       RegWriteD,
               output logic [2:0] ImmSrcD,
               output logic [1:0] ALUSrcAD,
               output logic       ALUSrcBD,
               output logic       MemWriteD,
               output logic [1:0] ResultSrcD,
               output logic       BranchD, JumpD, JalrD,
               output logic [3:0] ALUControlD);

  import hipv_pkg::*;

  logic [14:0] ControlsD;
  logic [1:0]  ALUOpD;
  logic        RtypeSubD;

  assign {RegWriteD, ImmSrcD, ALUSrcAD, ALUSrcBD, MemWriteD, ResultSrcD,
          BranchD, JumpD, JalrD, ALUOpD} = ControlsD;

  // main decoder
  //                        RegWrite ImmSrc SrcA       SrcB  MemWrite ResultSrc   Branch Jump  Jalr  ALUOp
  always_comb
    case (OpD)
      OP_RTYPE:  ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b0, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b10};
      OP_IALU:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b10};
      OP_LOAD:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_MEM, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_STORE:  ControlsD = {1'b0, IMM_S, SRCA_RF,   1'b1, 1'b1, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_BRANCH: ControlsD = {1'b0, IMM_B, SRCA_RF,   1'b0, 1'b0, RESULT_ALU, 1'b1, 1'b0, 1'b0, 2'b01};
      OP_JAL:    ControlsD = {1'b1, IMM_J, SRCA_RF,   1'b0, 1'b0, RESULT_PC4, 1'b0, 1'b1, 1'b0, 2'b00};
      OP_JALR:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_PC4, 1'b0, 1'b0, 1'b1, 2'b00};
      OP_LUI:    ControlsD = {1'b1, IMM_U, SRCA_ZERO, 1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_AUIPC:  ControlsD = {1'b1, IMM_U, SRCA_PC,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      default:   ControlsD = 15'b0;  // unimplemented opcode: nop
    endcase

  // sub only exists as an R-type encoding (addi has no subi)
  assign RtypeSubD = Funct7b5D & OpD[5];

  // ALU decoder
  always_comb
    if (ALUOpD == 2'b10)
      case (Funct3D)
        3'b000:  ALUControlD = RtypeSubD ? ALU_SUB : ALU_ADD;
        3'b001:  ALUControlD = ALU_SLL;
        3'b010:  ALUControlD = ALU_SLT;
        3'b011:  ALUControlD = ALU_SLTU;
        3'b100:  ALUControlD = ALU_XOR;
        3'b101:  ALUControlD = Funct7b5D ? ALU_SRA : ALU_SRL;
        3'b110:  ALUControlD = ALU_OR;
        default: ALUControlD = ALU_AND;
      endcase
    else ALUControlD = ALU_ADD;  // address / target computation

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>regfile.sv</code></strong></summary>

<!-- check: solution regfile.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// regfile
//
// Purpose: 32 x 32-bit register file. Two combinational read ports
//          (A1/RD1, A2/RD2), one synchronous write port (A3/WD3/WE3)
//          driven by the Writeback stage. x0 always reads as zero.
//          Read ports bypass a same-cycle write (write-first), so an
//          instruction in Decode sees the value being written back in
//          the same cycle without an extra forwarding path.
//          The register array is not reset; software must write a
//          register before reading it.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module regfile (input  logic        clk,
                input  logic        WE3,
                input  logic [4:0]  A1, A2, A3,
                input  logic [31:0] WD3,
                output logic [31:0] RD1, RD2);

  logic [31:0] RF[31:0];

  // synchronous write port (writes to x0 are ignored)
  always_ff @(posedge clk)
    if (WE3 & (A3 != 5'b0)) RF[A3] <= WD3;

  // combinational read ports with write-first bypass
  assign RD1 = (A1 == 5'b0) ? 32'b0 : (WE3 & (A1 == A3)) ? WD3 : RF[A1];
  assign RD2 = (A2 == 5'b0) ? 32'b0 : (WE3 & (A2 == A3)) ? WD3 : RF[A2];

endmodule
```

</details>

---

## What's next

In [**Exercise 3 — Execute**](../03-execute/README.md) you build the ALU and the branch comparator, and select the
operands that your decoder asked for.
