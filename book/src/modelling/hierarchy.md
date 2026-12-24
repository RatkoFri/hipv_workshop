# Hierarchy and valid/ready

> **In this chapter you will learn**
>
> - how a design is built from modules, instances and parameters, and when to write it
>   structurally instead of behaviourally;
> - how two blocks pass data with a valid/ready handshake, and the four rules that keep
>   it safe;
> - how a stall travels backwards through a chain of stages;
> - the three lines that every pipeline stage of HIPV shares.

## The problem

HIPV is too big for one module. The core alone has five pipeline stages, a hazard unit,
a register file and a few dozen multiplexers and registers. Each piece is written and
tested on its own, and then the pieces are connected. Two questions follow:

1. **How do you put modules together** so that the result is readable and every
   connection is visible?
2. **How do two pieces agree when data moves**, if either of them can be busy? Fetch
   waits for memory, so it does not always have an instruction to send. Memory waits for
   memory too, so it cannot always take one.

The answer to the first question is **hierarchy**; the answer to the second is the
**valid/ready handshake**. Every stage from Exercise 1 on uses both.

## Theory

### Modules, instances and parameters

A **module** is a design unit with ports. An **instance** is one use of a module inside
another, with a name of its own: `flopenr #(32) pcreg(...)` is an instance called `pcreg`
of the module `flopenr`. A **parameter** such as `WIDTH` makes one module usable at
several sizes; `#(32)` sets it for one instance.

Connect ports **by name**, `.D(PCNextF)`, never by position. Named connections do not
depend on the order of the ports, and a port that is left out is easy to spot in review.

A module written only as instances and the signals between them is **structural**. A
module written as `always_comb`, `always_ff` and `assign` statements is **behavioural**.
Use structure where the block diagram is the clearest description, as in a datapath or a
top level. Use behaviour where a table or a few equations are clearer, as in a decoder
or an FSM. HIPV mixes the two: each stage is behavioural inside, and `hipv_core` is purely
structural.

### The valid/ready handshake

Between two blocks that may each be busy, HIPV uses a **valid/ready handshake**. The
**sender** drives `valid` and the data; the **receiver** drives `ready`.

| Signal | Driven by | Meaning |
|---|---|---|
| `valid` | sender | the data output carries a real item |
| `ready` | receiver | I can take an item at the next clock edge |
| data | sender | the item, meaningful only while `valid` is 1 |

![The four combinations of valid and ready](../figures/handshake_cases.svg)

*The four combinations of `valid` and `ready`. An item moves at each rising edge where
both are 1.*

| `valid` | `ready` | What happens |
|---|---|---|
| 0 | 0 | idle |
| 0 | 1 | **bubble**: room, but nothing to send |
| 1 | 0 | **stall**: the sender holds its item |
| 1 | 1 | **transfer** at the clock edge |

Four rules keep the handshake safe:

1. Once `valid` is 1, it stays 1, with the data steady, until the transfer happens.
2. `valid` must not depend on `ready`. Otherwise the two signals could form a
   combinational loop between the blocks.
3. The data means something only while `valid` is 1.
4. One transfer moves exactly one item at one clock edge.

### A chain of stages

When stages are chained, `valid` travels **forward** and is registered in every stage,
together with the data it labels. `ready` travels **backward**, combinationally. A stage
is ready when it is empty, or when its own item leaves in the same cycle. A stall at the
end of the chain therefore travels backward only until it meets a bubble: an empty stage
absorbs it.

![A stall travels backward through the pipeline](../figures/valid-ready-stall.svg)

*A load waits for memory, so Memory drops `ready`. Execute, Decode and Fetch hold their
instructions in the same cycle. Writeback receives a bubble.*

## The model

The model of one elastic stage is a register for the data, a register for the valid
bit, and two equations:

| Signal | Equation | Meaning |
|---|---|---|
| `ReadyOut` | `~ValidReg \| ReadyIn` | I am empty, or my item leaves now |
| `En` | `ValidIn & ReadyOut` | an item enters: load the data register |
| `ValidReg` (next) | `ValidIn`, when `ReadyOut` | the valid bit moves with the data |

The model of `pipe3`, three stages in a row, is a block diagram: three boxes, and between
each pair the three signals `Valid`, `Ready` and `Data`. Each signal between two
instances needs a name; here the names say which stages they connect, as in `Valid01`.

## From model to SystemVerilog

The excerpts come from
[`book/examples/pipe3`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/pipe3),
whose test runs 1000 cycles with random `valid` and `ready` and checks that no item is
lost, doubled or changed.

**One stage** follows the equations line by line. The valid bit is a register updated
whenever the stage is ready, so a bubble also moves in. The data register is a `flopenr`
with the enable `En`:

<!-- code: begin
fence ```systemverilog
inc ../../examples/pipe3/pipestage.sv:skeleton
fence ```
-->
```systemverilog
  assign ReadyOut = ~ValidReg | ReadyIn;   // empty, or my item leaves now
  assign En       = ValidIn & ReadyOut;    // a transfer into this stage

  always_ff @(posedge clk)                 // the valid bit travels with the data
    if (reset)         ValidReg <= 1'b0;
    else if (ReadyOut) ValidReg <= ValidIn;

  flopenr #(WIDTH) datareg(.clk(clk), .reset(reset), .en(En), .D(DataIn), .Q(DataOut));

  assign ValidOut = ValidReg;
```
<!-- code: end -->

**The block diagram** becomes signal declarations, one per arrow between two boxes:

<!-- code: begin
fence ```systemverilog
inc ../../examples/pipe3/pipe3.sv:wires
fence ```
-->
```systemverilog
  // between stage 0 and 1, and between stage 1 and 2
  logic             Valid01, Ready01, Valid12, Ready12;
  logic [WIDTH-1:0] Data01, Data12;
```
<!-- code: end -->

and one instance per box, each with the same parameter and named connections:

<!-- code: begin
fence ```systemverilog
inc ../../examples/pipe3/pipe3.sv:instances
fence ```
-->
```systemverilog
  pipestage #(WIDTH) s0(.clk(clk), .reset(reset),
                        .ValidIn(ValidIn), .ReadyOut(ReadyOut), .DataIn(DataIn),
                        .ValidOut(Valid01), .ReadyIn(Ready01), .DataOut(Data01));
  pipestage #(WIDTH) s1(.clk(clk), .reset(reset),
                        .ValidIn(Valid01), .ReadyOut(Ready01), .DataIn(Data01),
                        .ValidOut(Valid12), .ReadyIn(Ready12), .DataOut(Data12));
  pipestage #(WIDTH) s2(.clk(clk), .reset(reset),
                        .ValidIn(Valid12), .ReadyOut(Ready12), .DataIn(Data12),
                        .ValidOut(ValidOut), .ReadyIn(ReadyIn), .DataOut(DataOut));
```
<!-- code: end -->

Read each instance as a sentence: stage `s1` takes its input from `Valid01` and `Data01`,
answers on `Ready01`, and sends to stage `s2` on `Valid12` and `Data12`.

In HIPV, every stage from Decode on has the same three lines. This is Decode, from
[`rtl/core/idu/idu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/idu/idu.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/idu/idu.sv:45:53
fence ```
-->
```systemverilog
  assign ReadyD = ~ValidDReg | ReadyE;
  assign EnFD   = ValidF & ReadyD;
  assign ValidD = ValidDReg & ~PCSrcE;

  // F/D valid bit; a flush clears it through ValidF (gated by PCSrcE in
  // ifuctrl), since PCSrcE implies ReadyE and therefore ReadyD
  always_ff @(posedge clk)
    if (reset) ValidDReg <= 1'b0;
    else if (ReadyD) ValidDReg <= ValidF;
```
<!-- code: end -->

## In HIPV

The skeleton is the same in every stage. Each stage adds what its job needs:

- **Fetch** is the first stage, so it has no input handshake. Its valid output comes from
  its FSM (chapter 6).
- **Decode** hides its instruction when a jump is taken: `ValidD` is `ValidDReg & ~PCSrcE`.
- **Execute** fires the redirect only in the cycle its instruction leaves (chapter 8).
- **Memory** is valid and ready only when a load or store has finished its bus
  transaction, so a slow memory stalls the stages behind it (chapter 9).
- **Writeback** is the last stage and never stalls: `ReadyW` is 1.

No central controller knows the state of the whole pipeline. This is a deliberate choice:
the same mechanism works for any memory latency, and each stage can be designed and
tested on its own, as you do in Exercises 1–5. The price is the long combinational
`ready` chain from Writeback back to Fetch, which limits the clock frequency of a larger
design.

`hipv_core` is the structural top level. It declares the signals between the stages,
grouped by stage boundary (F/D, D/E, E/M, M/W), and instantiates `ifu`, `idu`, `ieu`,
`lsu`, `wbu` and `hazard`. In Exercise 6 you connect its backward paths.

## Common mistakes

| Symptom | Cause |
|---|---|
| Items appear twice at the output | The valid bit is not cleared when the item leaves |
| An item changes while it waits | The data register loads although the stage is full and not draining |
| Simulation hangs or Verilator reports `UNOPTFLAT` | `valid` depends on `ready`: a combinational loop |
| Two instances are connected the wrong way round | Ports connected by position instead of by name |
| An output is always 0 although the module works alone | A port of the instance is not connected |

## Now you try

The handshake appears first in
[Exercise 1 — Instruction fetch](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/01-fetch),
and the hierarchy in
[Exercise 6 — The core](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/06-core).
