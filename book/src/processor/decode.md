# Instruction decode

> **In this chapter you will learn**
>
> - what the Decode stage produces from 32 bits of instruction, and why most of it is
>   plain wiring;
> - how a table of control signals becomes a `case` statement, one row per opcode;
> - how scattered immediate bits become one sign-extended number;
> - how an array of registers becomes a memory with a write port and read ports.

## The problem

Fetch hands Decode a 32-bit word, for example `0x00128293`. Decode must turn it into
everything the later stages need:

- **which registers** to read and write: here `rs1 = x5` and `rd = x5`;
- **what to do**: here add, with the second operand taken from the immediate, and write
  the result back;
- **the immediate** as a 32-bit number: here `0x00000001`;
- **the values** of the source registers, read from the register file.

The word is `addi x5, x5, 1`. Nothing in Decode computes anything. Decode only selects
bits, looks things up in a table, and reads registers. This is why the whole stage is
combinational, apart from its pipeline register and the register file.

![The Decode stage](../figures/idu.svg)

*The Decode stage (IDU): the handshake and the F/D pipeline register on the left, then
the control decoder `idudec`, the immediate extension `extend` and the register file
`regfile`. The register file's write port is driven by the Writeback stage.*

## Theory

### Fields at fixed places

An instruction set fixes where each field sits in the instruction word. RISC-V keeps
`rs1`, `rs2` and `rd` in the **same bit positions** in every format that has them:

| Bits | 31:25 | 24:20 | 19:15 | 14:12 | 11:7 | 6:0 |
|---|---|---|---|---|---|---|
| R format | `funct7` | `rs2` | `rs1` | `funct3` | `rd` | `opcode` |

Hardware can therefore read the register file before it knows what the instruction is.
If `rs2` moved between formats, the register file would have to wait for the decoder.

### A decoder is a truth table

The **control decoder** maps the **opcode** to a **control word**: a group of signals that
steer the multiplexers and enables of the later stages. Write the mapping as a table
first: one row per opcode, one column per control signal. Where a signal does not
matter for an instruction, write `–`, a **don't-care**. A store, for example, writes no
register, so the multiplexer that chooses the value to write does not matter.

A table like this has no memory and no order. In SystemVerilog it becomes an
`always_comb` block with a `case` on the opcode. Every row must assign every signal, and
a `default` row catches every other opcode. A don't-care still needs a value in the
code, but you may pick the one that is cheapest or easiest to read.

### Immediates and sign extension

An immediate field with *n* bits is a two's complement number from −2ⁿ⁻¹ to 2ⁿ⁻¹ − 1.
To use it in a 32-bit adder, the hardware **sign-extends** it. It copies the field's top
bit, the **sign bit**, into all higher bits. In SystemVerilog this is a **replication**
inside a **concatenation**: `{{24{f[7]}}, f[7:0]}` extends an 8-bit field `f`.

If the immediate's bits are spread over several fields, the concatenation simply lists
the pieces in order, from the most significant down.

### A memory is an array of registers

A **register file** is a small memory: an array of registers, one write port and
several read ports. In SystemVerilog the array is declared with the word width before
the name and the number of entries after it. Writing happens at the clock edge, so it
goes in an `always_ff`. Reading with a signal as the index, `Mem[RAddr]`, becomes a
**multiplexer** with one input per entry. It is combinational and needs no clock.

## The model

You build HIPV's decoder in Exercise 2, so here we use **K16**, a made-up 16-bit
instruction set with four instructions and two immediate formats:

| Bits | 15:12 | 11:8 | 7:4 | 3:0 |
|---|---|---|---|---|
| R: `add rd, rs1, rs2` | `0000` | `rd` | `rs1` | `rs2` |
| I: `addi rd, imm8` / `ld rd, imm8` | `0001` / `0010` | `rd` | `imm[7:4]` | `imm[3:0]` |
| S: `st rs2, imm4(rs1)` | `0011` | `imm[3:0]` | `rs1` | `rs2` |

The decode table has five control signals: `RegWrite`, `ImmSel` (0 for I, 1 for S),
`SrcB` (0: register, 1: immediate), `MemWrite`, and `ResultSel` (0: ALU, 1: memory).

| Opcode | `RegWrite` | `ImmSel` | `SrcB` | `MemWrite` | `ResultSel` |
|---|---|---|---|---|---|
| `add` | 1 | – | 0 | 0 | 0 |
| `addi` | 1 | 0 | 1 | 0 | 0 |
| `ld` | 1 | 0 | 1 | 0 | 1 |
| `st` | 0 | 1 | 1 | 1 | – |
| other | 0 | – | – | 0 | – |

*Decode table of K16. `–` marks a don't-care.*

Note one weakness of K16: the sign bit is `Instr[7]` in the I format but `Instr[11]` in
the S format. The extension unit must know the format before it can extend.

## From model to SystemVerilog

The excerpts come from
[`book/examples/k16`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/k16),
which has its own tests.

**The decode table** becomes one `case` item per row. The control signals are packed into
one vector, `Controls`, so that each row is a single concatenation. A comment above the
`case` names the columns, so the code reads like the table. The don't-cares became 0.

<!-- code: begin
fence ```systemverilog
inc ../../examples/k16/k16dec.sv:table
fence ```
-->
```systemverilog
  assign {RegWrite, ImmSel, SrcB, MemWrite, ResultSel} = Controls;

  //                         RegWr ImmSel SrcB  MemWr Result
  always_comb
    case (Op)
      4'b0000: Controls = {1'b1, 1'b0, 1'b0, 1'b0, 1'b0};  // add
      4'b0001: Controls = {1'b1, 1'b0, 1'b1, 1'b0, 1'b0};  // addi
      4'b0010: Controls = {1'b1, 1'b0, 1'b1, 1'b0, 1'b1};  // ld
      4'b0011: Controls = {1'b0, 1'b1, 1'b1, 1'b1, 1'b0};  // st
      default: Controls = 5'b0;                            // nop
    endcase
```
<!-- code: end -->

**The immediate** becomes one concatenation per format. Count the bits: 8 + 8 and
12 + 4 both give 16.

<!-- code: begin
fence ```systemverilog
inc ../../examples/k16/k16imm.sv:extend
fence ```
-->
```systemverilog
  always_comb
    case (ImmSel)
      1'b0:    ImmExt = {{8{Instr[7]}}, Instr[7:0]};     // I: 8 bits
      default: ImmExt = {{12{Instr[11]}}, Instr[11:8]};  // S: 4 bits
    endcase
```
<!-- code: end -->

**The memory** is an array of 16 entries of 8 bits:

<!-- code: begin
fence ```systemverilog
inc ../../examples/k16/scratchpad.sv:array
fence ```
-->
```systemverilog
  logic [7:0] Mem[15:0];   // 16 entries of 8 bits
```
<!-- code: end -->

The write port is a register with an enable, and the read port is an indexed read:

<!-- code: begin
fence ```systemverilog
inc ../../examples/k16/scratchpad.sv:ports
fence ```
-->
```systemverilog
  always_ff @(posedge clk)
    if (We) Mem[WAddr] <= WData;

  assign RData = Mem[RAddr];
```
<!-- code: end -->

In HIPV, the instruction fields need no logic at all. They are wires, from
[`rtl/core/idu/idu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/idu/idu.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/idu/idu.sv:60:64
fence ```
-->
```systemverilog
  // instruction fields
  assign Rs1D    = InstrD[19:15];
  assign Rs2D    = InstrD[24:20];
  assign RdD     = InstrD[11:7];
  assign Funct3D = InstrD[14:12];
```
<!-- code: end -->

## In HIPV

HIPV's Decode follows the same pattern, at a larger scale.

- **Nine opcodes, five immediate formats.** RV32I has the I, S, B, U and J formats. The B
  and J immediates are offsets in units of two bytes, so their bit 0 is always 0 and is
  not stored in the instruction. The encodings of all control signals are constants in
  `hipv/config/hipv_pkg.sv`, shared with Execute.
- **The sign bit never moves.** Unlike K16, RISC-V puts the sign of every immediate in
  bit 31. Sign extension can start before the format is known.
- **Two decoders.** The main decoder works from the opcode alone. A second, small ALU
  decoder then picks the exact operation from `funct3` and bit 30 (`funct7[5]`). The ALU
  decoder is given in Exercise 2.
- **Register `x0`.** RISC-V's `x0` always reads 0. Writes to it are allowed and have no
  effect. The register file must make sure of both.
- **Same-cycle write and read.** Writeback writes the register file in the same cycle
  in which Decode may read the same register. HIPV's register file returns the new value
  in that case. Chapter 10 shows which hazard this removes.

Some things are simpler than in a full RISC-V core: unknown opcodes, including `ecall`,
`ebreak` and `fence`, decode as a nop instead of raising an exception.

## Common mistakes

| Symptom | Cause |
|---|---|
| A negative branch offset becomes a large positive one | The sign bit is not replicated, or the concatenation is 31 or 33 bits wide |
| Branches jump to the wrong place, only for some offsets | Two fields of the B or J immediate are in the wrong order |
| A store also changes a register | `RegWrite` is 1 in the store row |
| Verilator reports a `LATCH` | A row, or the `default`, does not assign every control signal |
| `x0` holds a value after `addi x0, x1, 5` | The write port does not check for address 0 |
| An `addi` with a negative immediate subtracts | `sub` is decoded from bit 30 alone; the I format uses that bit for the immediate |

## Now you try

Open [Exercise 2 — Instruction decode](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/02-decode).
You fill in the immediate formats and the decode table, and you build the register file.
