# Combinational logic

> **In this chapter you will learn**
>
> - what combinational logic is, and the two ways to write it in SystemVerilog;
> - how a truth table becomes an `always_comb` block with a `case` statement;
> - why every output needs a value on every path, and what happens otherwise;
> - how vectors, constants and concatenation work, and where widths go wrong.

## The problem

Most of a processor has no memory at all. A decoder turns an opcode into control
signals, an ALU turns two operands into a result, and a multiplexer picks one of its
inputs. Their outputs depend only on their present inputs. Change an input, and after
a short delay the outputs follow. This is **combinational logic**.

A small example is a display driver. A seven-segment display shows a hex digit by
lighting some of its seven segments, `a` to `g`. The digit `4'h3` lights `a`, `b`, `c`,
`d` and `g`. The driver is a fixed table from 16 digits to 16 segment patterns, plus a
`Blank` input that turns everything off. It has no clock and no state.

## Theory

### Two ways to write it

SystemVerilog has two ways to describe combinational logic:

- **`assign`**, a **continuous assignment**: `assign Dot = ~Blank & (Digit > 4'd9);`
  It is always active, like a wire with a gate in front of it. The order of `assign`
  statements in a file does not matter.
- **`always_comb`**, a procedural block that may use `if` and `case`. The tools evaluate
  it whenever an input changes. Inside it, assign with `=`, the **blocking** assignment.

Use `assign` for one equation, and `always_comb` when a table or a decision is clearer.
Both describe the same kind of hardware.

A signal of type `logic` may have **one driver**: one `assign` or one `always` block.
Two drivers model two outputs shorted together. The simulator shows `X`, and Verilator
stops with a `MULTIDRIVEN` error.

### Vectors, constants and concatenation

A vector is declared with its most significant bit first: `logic [31:0] Instr`.
`Instr[6:0]` selects the low seven bits. Constants carry a size, a base and a value:
`4'b1010`, `8'hA`, `8'd10`. Always give the size; a bare `10` is a 32-bit signed number
and can widen an expression without warning. `'0` sets all bits of a signal to zero,
whatever its width.

**Concatenation** `{a, b}` places vectors side by side; **replication** `{4{a}}` repeats
one. The width of the result is the sum of the parts. Concatenation also works on the
left of an assignment, where it splits a vector into named signals.

| Operator family | Operators | Result width |
|---|---|---|
| Arithmetic | `+ - *` | the operands' |
| Bitwise | `& \| ^ ~` | the operands' |
| Reduction | `&a \|a ^a` | 1 bit |
| Logical | `&& \|\| !` | 1 bit |
| Relational | `== != < >=` | 1 bit |
| Shift | `<< >> >>>` | the left operand's |
| Conditional | `s ? a : b` | the branches' |
| Concatenation | `{a, b}`, `{n{a}}` | the sum of the parts |

*SystemVerilog operators used in HIPV. `&` works bit by bit; `&&` treats its operands as
true or false.*

Comparisons and shifts can be **signed** or **unsigned**; chapter 8 explains how
SystemVerilog decides.

### Latches: the price of a missing value

Inside `always_comb`, every output must get a value on **every** path through the block.
Look at this block:

```systemverilog
always_comb
  if (En) Q = D;      // and when En is 0?
```

When `En` is 0, `Q` gets no new value, so it must keep the old one. The tool can only
build that with a storage element, a **latch**, which is transparent while `En` is 1.
A latch is not a register. It has no clock edge, it is hard to time, and in HIPV it is
always a mistake.

![The behaviour of a latch](../figures/latch.svg)

*A latch: while `en` is 1, `q` follows `d`; while `en` is 0, `q` holds. In an
`always_comb` block this happens by accident, when a path assigns nothing.*

The cure is a **default first**: assign every output at the top of the block, then let
`if` and `case` overwrite it. Every path now assigns every output. Verilator reports a
`LATCH` warning, and the exercises turn it into an error.

## The model

The model of a combinational block is a **truth table**. For the display driver, one row
per digit:

| `Digit` | 0 | 1 | 2 | 3 | … | `E` | `F` |
|---|---|---|---|---|---|---|---|
| `Seg` {g…a} | `0111111` | `0000110` | `1011011` | `1001111` | … | `1111001` | `1110001` |
| `Dot` | 0 | 0 | 0 | 0 | … | 1 | 1 |

*Truth table of `sevenseg`, without `Blank`. With `Blank = 1` all outputs are 0.*

A table with one input that selects a row maps directly onto a `case` statement. A
single equation, such as `Dot`, maps onto an `assign`.

## From model to SystemVerilog

The excerpts come from
[`book/examples/sevenseg`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/sevenseg),
which has its own test.

**The table** becomes a `case` with one item per row. The default at the top of the block
covers `Blank`, and the `default` item covers any value the table forgot. Here no value
is missing, but the habit costs nothing.

<!-- code: begin
fence ```systemverilog
inc ../../examples/sevenseg/sevenseg.sv:table
fence ```
-->
```systemverilog
  always_comb begin
    Seg = 7'b0000000;                // default: all off
    if (!Blank)
      case (Digit)
        4'h0: Seg = 7'b0111111;
        4'h1: Seg = 7'b0000110;
        4'h2: Seg = 7'b1011011;
        4'h3: Seg = 7'b1001111;
        4'h4: Seg = 7'b1100110;
        4'h5: Seg = 7'b1101101;
        4'h6: Seg = 7'b1111101;
        4'h7: Seg = 7'b0000111;
        4'h8: Seg = 7'b1111111;
        4'h9: Seg = 7'b1101111;
        4'hA: Seg = 7'b1110111;
        4'hB: Seg = 7'b1111100;
        4'hC: Seg = 7'b0111001;
        4'hD: Seg = 7'b1011110;
        4'hE: Seg = 7'b1111001;
        4'hF: Seg = 7'b1110001;
        default: Seg = 7'b0000000;
      endcase
  end
```
<!-- code: end -->

**The equation** becomes one `assign`:

<!-- code: begin
fence ```systemverilog
inc ../../examples/sevenseg/sevenseg.sv:dot
fence ```
-->
```systemverilog
  assign Dot = ~Blank & (Digit > 4'd9);
```
<!-- code: end -->

In HIPV, the simplest combinational blocks are the generic ones every stage is built
from. The two-input multiplexer, from
[`rtl/generic/mux2.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/generic/mux2.sv),
is one conditional expression with a width parameter:

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/generic/mux2.sv:9:16
fence ```
-->
```systemverilog
module mux2 #(parameter WIDTH = 8) (
  input  logic [WIDTH-1:0] D0, D1,
  input  logic             S,
  output logic [WIDTH-1:0] Y);

  assign Y = S ? D1 : D0;

endmodule
```
<!-- code: end -->

## In HIPV

- **Decoders** are written as tables: the control decoder (chapter 7) packs all its
  outputs into one control word, one `case` item per opcode.
- **The ALU** is a `case` on the operation code (chapter 8).
- **Datapaths** are built from `mux2`, `mux3` and `adder` instances rather than written
  as expressions, so that the code reads like the block diagram (chapter 3).
- **Lint is strict.** The exercises run Verilator with `LATCH`, `MULTIDRIVEN` and `BLKSEQ`
  as errors. A latch or a second driver is reported at compile time, before any test runs.

## Common mistakes

| Symptom | Cause |
|---|---|
| Verilator: `LATCH` | A path through `always_comb` does not assign an output; add a default first |
| Verilator: `MULTIDRIVEN`, or `X` in simulation | Two `assign` or `always` blocks drive the same signal |
| A result is one bit too wide or too narrow | A constant without a size, or a concatenation that does not add up |
| `if (a & b)` behaves differently from `if (a && b)` | `&` is bitwise on vectors; `&&` treats each side as true or false |
| A `case` row never matches | The constant has a different width than the `case` expression |

## Now you try

Combinational logic appears first in
[Exercise 0 — Getting started](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/00-getting-started),
and as tables in
[Exercise 2 — Instruction decode](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/02-decode).
