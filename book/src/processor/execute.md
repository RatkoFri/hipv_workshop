# Execute

> **In this chapter you will learn**
>
> - what the Execute stage computes for each kind of instruction;
> - why the same 32 bits can be two different numbers, and how SystemVerilog decides
>   which one it sees;
> - how to build a datapath from generic blocks with named port connections;
> - why a control output that leaves a stage must be qualified with valid and ready.

## The problem

Execute is where an instruction does its work. Everything before it prepares the
operands, everything after it stores results. In HIPV every operation in Execute takes
one cycle, and the stage computes four kinds of things:

| Instruction | Execute computes |
|---|---|
| `add x3, x1, x2`, `andi`, `slt`, … | an arithmetic or logic result on the **ALU** |
| `lw x5, 8(x10)`, `sw` | the address `x10 + 8`, also on the ALU |
| `lui`, `auipc` | `0 + imm` or `PC + imm`, also on the ALU |
| `beq`, `jal`, `jalr` | whether to jump, and where to |

Take `slt x3, x1, x2` with `x1 = 0xFFFFFFFB` and `x2 = 3`. The result is 1, because
`slt` reads both registers as signed numbers, and −5 < 3. `sltu` on the same registers
gives 0, because 4 294 967 291 is not below 3. The bits are the same; the operation
decides what they mean. Getting this right in SystemVerilog is the main trap of this
stage.

## Theory

### One bit pattern, two numbers

A `logic [31:0]` is a bit vector. SystemVerilog treats it as an **unsigned** number. To
compare or shift it as a **signed** (two's complement) number, convert it with
`$signed(...)`. This changes the type, not the bits.

| Expression on `logic [7:0] A = 8'hFB, B = 8'h03` | Result | Why |
|---|---|---|
| `A < B` | 0 | 251 < 3 is false: both unsigned |
| `$signed(A) < $signed(B)` | 1 | −5 < 3 |
| `$signed(A) < B` | 0 | one operand unsigned makes the whole comparison unsigned |
| `A >> 1` | `8'h7D` | logical shift: a zero comes in |
| `A >>> 1` | `8'h7D` | `A` is unsigned, so `>>>` also shifts in a zero |

*Signedness in SystemVerilog. An operation is signed only when all its operands are
signed.*

The last row surprises most people. `>>>` is called the arithmetic shift, but it only
copies the sign bit when its left operand is signed. Addition and subtraction give the
same bits either way, which is why one adder serves both `add` and `sub` for signed and
unsigned numbers.

### An ALU is a multiplexer of operations

An **ALU** computes several operations on the same two operands and selects one result
with a control code. Written in SystemVerilog, it is an `always_comb` block with a `case`
on the control code: one item per operation, and a `default` for unused codes, so that
no latch appears. The synthesis tool builds each operation and a multiplexer behind
them, so all results exist in every cycle and one of them is selected.

### Structural datapaths

Not everything needs to be written as behaviour. A path of the form "pick one of two
values, then add" is clearer as a small structure of **instances**: a multiplexer, a
multiplexer and an adder, connected by named signals. HIPV's generic blocks in
`hipv/rtl/generic` (`mux2`, `mux3`, `adder`, `flopenr`) are parameterised by `WIDTH`.
The `#(32)` in an instance sets it.

### Events leave a stage only once

Some outputs of a stage are **events**: they must happen once per instruction, not once
per cycle. A redirect is such an event. In a pipeline with valid/ready handshakes, an
instruction can sit in a stage for several cycles while the next stage is busy. The
event must therefore fire in exactly one of those cycles, and only for a real
instruction: when the stage is **valid** and the next stage is **ready**.

![The handshake of the Execute stage](../figures/ieu-handshake.svg)

*The handshake of Execute (given in Exercise 3). `ValidEReg` marks a real instruction
in the stage; it can leave when `ReadyM` is 1. `EnDE` loads the D/E registers.*

## The model

You build HIPV's ALU, comparator and target logic in Exercise 3, so here we use two small
units.

**`minmax8`** returns the minimum or the maximum of two 8-bit numbers, read as signed
or unsigned. Its model is a table with one comparison per reading:

| `Op` | Result | Uses |
|---|---|---|
| `00` | signed min | `LessS = A < B` as signed numbers |
| `01` | signed max | `LessS` |
| `10` | unsigned min | `LessU = A < B` as unsigned numbers |
| `11` | unsigned max | `LessU` |

**`addrgen`** computes an address `(UsePC ? PC : Base) + (UseOff ? Off : Index)`, and a
one-cycle event `Fire` when a valid request is accepted and hits. Its model is a block
diagram: two `mux2` feeding one `adder`, and an AND gate for `Fire`.

## From model to SystemVerilog

The excerpts come from
[`book/examples/minmax`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/minmax),
which has its own tests.

**The comparisons** are written once each, as named signals. The signed one converts
both operands:

<!-- code: begin
fence ```systemverilog
inc ../../examples/minmax/minmax8.sv:compare
fence ```
-->
```systemverilog
  logic LessS, LessU;

  assign LessS = $signed(A) < $signed(B);  // both operands signed
  assign LessU = A < B;                    // logic [7:0] is unsigned
```
<!-- code: end -->

**The selection** is a `case` on the operation, with a `default`:

<!-- code: begin
fence ```systemverilog
inc ../../examples/minmax/minmax8.sv:select
fence ```
-->
```systemverilog
  always_comb
    case (Op)
      2'b00:   Y = LessS ? A : B;   // signed min
      2'b01:   Y = LessS ? B : A;   // signed max
      2'b10:   Y = LessU ? A : B;   // unsigned min
      default: Y = LessU ? B : A;   // unsigned max
    endcase
```
<!-- code: end -->

**The block diagram** becomes three instances. Each instance has a name (`srcamux`), the
width as a parameter, and named port connections, so the order of the ports does not
matter and a missing connection is easy to spot:

<!-- code: begin
fence ```systemverilog
inc ../../examples/minmax/addrgen.sv:datapath
fence ```
-->
```systemverilog
  mux2  #(16) srcamux(.D0(Base), .D1(PC), .S(UsePC), .Y(SrcA));
  mux2  #(16) srcbmux(.D0(Index), .D1(Off), .S(UseOff), .Y(SrcB));
  adder #(16) addradd(.A(SrcA), .B(SrcB), .Y(Addr));
```
<!-- code: end -->

**The event** is qualified with valid and ready:

<!-- code: begin
fence ```systemverilog
inc ../../examples/minmax/addrgen.sv:fire
fence ```
-->
```systemverilog
  assign Fire = Valid & Ready & Hit;
```
<!-- code: end -->

In HIPV, the forwarding multiplexers in front of the operand selection are given in
Exercise 3. They are the same pattern, with a `mux3`. From
[`rtl/core/ieu/ieu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/ieu/ieu.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/ieu/ieu.sv:90:91
fence ```
-->
```systemverilog
  mux3 #(32) fwdamux(.D0(RD1E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardAE), .Y(FwdAE));
  mux3 #(32) fwdbmux(.D0(RD2E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardBE), .Y(WriteDataE));
```
<!-- code: end -->

## In HIPV

- **Ten ALU operations.** `ALU_ADD` to `ALU_AND`, with a 4-bit code from Decode. Shifts
  use only the low five bits of the second operand, because a 32-bit value can only be
  shifted by 0 to 31.
- **Three sources for operand A.** Besides `rs1`, the first ALU operand can be the PC,
  for `auipc`, or zero, for `lui`. This way both instructions reuse the ALU's adder.
- **A separate branch comparator.** Branches are decided by `branchcmp`, and their target
  `PC + imm` is computed by its own adder. The ALU stays free; `jalr` uses it to compute
  `rs1 + imm`. A `jalr` target always has bit 0 cleared, as the RISC-V specification
  requires.
- **A redirect on leaving.** `PCSrcE` must fire for a valid jump or taken branch, in the
  cycle it leaves Execute. While Memory stalls, a forwarded operand may not be final yet,
  so the decision waits.
- **Operands are refreshed while waiting.** While an instruction waits in Execute, its
  operand registers are reloaded with the forwarded values. Chapter 10 explains why.

## Common mistakes

| Symptom | Cause |
|---|---|
| `sra` of a negative number gives a positive result | `>>>` on an unsigned operand: the sign bit is not copied |
| `slt` and `sltu` give the same result | `$signed` is missing, or only one operand is converted |
| `sll` by 33 gives 0 instead of a shift by 1 | The shift amount uses all of `B`, not `B[4:0]` |
| `lui` gives `rs1 + imm` | The inputs of the operand-A multiplexer are in the wrong order |
| A jump redirects Fetch twice | `PCSrcE` is not gated with `ReadyM` |
| A bubble after a jump redirects again | `PCSrcE` is not qualified with the valid bit |

## Now you try

Open [Exercise 3 — Execute](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/03-execute).
You write the ALU and the branch comparator, and connect the operand and target logic of
`ieu`.
