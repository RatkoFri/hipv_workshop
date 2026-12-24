# Hazards and forwarding

> **In this chapter you will learn**
>
> - what a hazard is, and the three kinds of hazards in a pipeline;
> - how far apart two dependent instructions must be before no hardware is needed;
> - how HIPV handles a load-use dependency without any stall signal;
> - how priority logic is written as an `if` / `else if` chain, and how to qualify
>   each condition.

## The problem

A program is a sequence: each instruction sees the results of all instructions before
it. A pipeline works on up to five instructions at once. A **hazard** is a situation in
which this overlap would give a different result than the sequence.

```text
add  x1, x2, x3      # producer: writes x1 in Writeback
sub  x4, x1, x3      # consumer: reads x1 in Decode, three cycles too early
```

When `sub` reads `x1` in Decode, `add` has just computed it in Execute, but it will only
write `x1` two stages later. Without help, `sub` uses the old value of `x1`.

## Theory

### Three kinds of hazards

- A **structural hazard**: two instructions need the same hardware in the same cycle.
- A **data hazard**: an instruction needs a result that has not been written yet. The
  case above is a **read after write** (RAW) hazard.
- A **control hazard**: the next instruction is not known yet, because a branch or jump
  in Execute has not been decided.

### Data hazards by distance

Whether a RAW hazard needs hardware depends on the **distance**: how many instructions
after the producer the consumer comes. In a five-stage pipeline where each stage takes
one cycle:

| Distance | Where the producer is when the consumer is in Execute | Remedy |
|---|---|---|
| 1 | Memory | **forward** its result from Memory |
| 2 | Writeback | **forward** its result from Writeback |
| 3 | writes the register file while the consumer reads it in Decode | a **write-first** register file |
| 4 or more | already written | none |

**Forwarding** takes a result from a later stage straight to the operand multiplexer in
Execute, instead of waiting for the register file. The unit that decides when to forward
is the **hazard unit**. It compares register numbers. It needs the source registers of
the instruction in Execute, and the destination registers of the instructions in Memory
and Writeback, together with whether they write a register at all.

### Priority logic

Sometimes several conditions are true at once, and one must win. This is **priority
logic**. In SystemVerilog it is an `if` / `else if` chain in an `always_comb` block: the
first true condition wins, and the final `else` is the default. Writing it this way
makes the priority visible in the order of the lines. A `case` statement has no order
of its own, so it does not show priority.

Each condition is usually a match **qualified** with extra terms. A match is real only
if its source is active, and some values never count.

### Load-use and control hazards

A load gets its data from memory, at the end of the Memory stage or later. In the
classic five-stage pipeline (for example in Harris & Harris), a load followed directly
by a use of its result is the **load-use hazard**. Forwarding cannot help, so a separate
hazard unit stalls Fetch and Decode for one cycle with signals such as `StallF`,
`StallD` and `FlushE`.

A taken branch is decided in Execute. By then Fetch and Decode may hold instructions
from the wrong path. They are **flushed**: turned into bubbles.

## The model

You write HIPV's hazard unit in Exercise 5, so here we model priority logic with
**`irqsel`**, which selects one of three interrupt sources. A source counts only if it
is pending and enabled, and nothing counts while interrupts are globally disabled. When
several sources are active, the lowest number wins.

| `GlobalEn` | Active sources | `Sel` |
|---|---|---|
| 0 | any | 0 (none) |
| 1 | 1 and 3 | 1 |
| 1 | 2 and 3 | 2 |
| 1 | 3 | 3 |
| 1 | none | 0 |

*Priority of `irqsel`: first qualify each source, then pick the highest priority.*

## From model to SystemVerilog

The excerpts come from
[`book/examples/irqsel`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/irqsel),
which has its own test.

**Qualification** comes first, as a named signal. Each source is active when it is
pending, enabled, and interrupts are on:

<!-- code: begin
fence ```systemverilog
inc ../../examples/irqsel/irqsel.sv:qualify
fence ```
-->
```systemverilog
  logic [3:1] Active;

  assign Active = Pending & Enable & {3{GlobalEn}};
```
<!-- code: end -->

**Priority** is the order of the chain. The highest priority is tested first; the final
`else` is the default, so `Sel` is assigned on every path and no latch appears:

<!-- code: begin
fence ```systemverilog
inc ../../examples/irqsel/irqsel.sv:priority
fence ```
-->
```systemverilog
  always_comb
    if (Active[1])      Sel = 2'd1;   // highest priority first
    else if (Active[2]) Sel = 2'd2;
    else if (Active[3]) Sel = 2'd3;
    else                Sel = 2'd0;   // default: none
```
<!-- code: end -->

## In HIPV

**No load-use stall.** HIPV's stages are elastic: each one passes an instruction on
with valid/ready. A load keeps `ReadyM` low until its data has arrived. The dependent
instruction simply waits in Execute, and when the data arrives, it takes it from
`ForwardDataM`. The hazard unit only forwards. It has no stall outputs and no state.

![A load followed by a dependent add](../figures/hazard_loaduse.svg)

*A load followed by a dependent `add`. The `add` waits in Execute while `ReadyM` is 0,
then takes the load data from Memory.*

**The operands are refreshed while an instruction waits.** Forwarding selects a value in
the cycle the producer is in Memory or Writeback. If the consumer waits in Execute
longer than that, the producer leaves the pipeline and is no longer forwarded. So while
Execute holds an instruction (`HoldE`), its operand registers are reloaded with the
forwarded values. From
[`rtl/core/ieu/ieu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/ieu/ieu.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/ieu/ieu.sv:72:76
fence ```
-->
```systemverilog
  assign HoldE = ValidEReg & ~ReadyM;
  mux2 #(32) rd1mux(.D0(FwdAE), .D1(RD1D), .S(EnDE), .Y(RD1NextE));
  mux2 #(32) rd2mux(.D0(WriteDataE), .D1(RD2D), .S(EnDE), .Y(RD2NextE));
  flopenr #(32) rd1reg(.clk(clk), .reset(reset), .en(EnDE | HoldE), .D(RD1NextE), .Q(RD1E));
  flopenr #(32) rd2reg(.clk(clk), .reset(reset), .en(EnDE | HoldE), .D(RD2NextE), .Q(RD2E));
```
<!-- code: end -->

![The refresh loop for operand A](../figures/holde.svg)

*The refresh loop for operand A. While `HoldE` is 1, `rd1reg` loads the forwarded value
`FwdAE` instead of a new operand from Decode.*

**Distance 3 is handled by the register file.** Its write-first read (Exercise 2) gives
Decode the value that Writeback writes in the same cycle.

**Flushes.** A redirect (`PCSrcE`) makes Fetch discard what it fetched and Decode clear
its valid bit. Execute and the stages after it hold older instructions, so they are not
touched.

**Forwarding is rarer than you think.** HIPV fetches one instruction every three cycles
(chapter 6). Instructions then reach Execute three cycles apart, and most dependencies
have distance 3 or more by the time they get there. Forwarding matters when instructions
**bunch up**: behind a slow load or store, the instructions behind it keep arriving and
then follow each other one cycle apart. Exercise 5 lets you watch this in a waveform.

**Structural hazards** do not occur: HIPV has separate instruction and data ports, two
read ports and one write port on the register file, and a separate adder for branch
targets.

## Common mistakes

| Symptom | Cause |
|---|---|
| A value from two instructions back is used instead of the one just before | Writeback is checked before Memory |
| An instruction after a store gets a wrong operand | The match does not check that the instruction writes a register: a store has bits in the `rd` field |
| `add x2, x0, x1` gives a wrong result after `addi x0, x1, 5` | `x0` is forwarded |
| Operand B is forwarded when only operand A matches | `ForwardBE` was copied from `ForwardAE` without changing `Rs1E` to `Rs2E` |
| A test passes alone but fails behind a slow load | The dependency only occurs when instructions bunch up |

## Now you try

Open [Exercise 5 — Hazards](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/05-hazards).
You write the hazard unit, run it in the core, and find both forwarding paths in a
waveform.
