# Registers and state machines

> **In this chapter you will learn**
>
> - how a register is written in SystemVerilog, with a synchronous reset and an enable;
> - why registers use `<=` and combinational logic uses `=`;
> - how to split a sequential circuit into a state register and next-state logic;
> - how a state diagram becomes a finite state machine in three blocks of code.

## The problem

Combinational logic forgets. To count, to remember where the blinds are, or to keep an
instruction while the next stage is busy, a circuit needs **state**: values that stay
until something changes them. In synchronous design, state lives in **registers** that
change only at the rising edge of the clock.

Take a window-blinds controller from the course notes. One push button drives a motor:
if the blinds are up, a press pushes them down; if they are down, a press pulls them up.
The controller has one input, `Button`, and two outputs, `Push` and `Pull`. Its outputs
depend on the button, but also on where the blinds are, and that is something it must
remember.

## Theory

### The register

A **register** samples its input `D` at the rising clock edge and holds it on `Q` until
the next edge. HIPV adds two controls to every register:

- a **synchronous reset**: when `reset` is 1 at the clock edge, `Q` becomes 0;
- an **enable**: when `en` is 0, `Q` keeps its value.

![A register with reset and enable](../figures/flopenr.svg)

*`flopenr`, the register of HIPV. `Q` changes only at rising edges: to 0 while `reset` is
1, to `D` while `en` is 1, and not at all otherwise.*

In SystemVerilog a register is an `always_ff @(posedge clk)` block with **nonblocking**
assignments `<=`. All registers sample their inputs at the same edge, and `<=` models
exactly that: every right-hand side is read first, then every register is updated.
The order of the lines therefore does not matter. Combinational logic uses the
**blocking** assignment `=` in `always_comb`. Mixing them up is a classic source of
simulation results that the hardware does not reproduce, so the exercises reject `=` in
`always_ff` (Verilator `BLKSEQ`).

### Current state and next state

Every sequential circuit can be drawn in the same way: a register holds the **current
state**, and combinational logic computes the **next state** from the current state and
the inputs. At each clock edge the register takes the next state. A circuit that
"adds one" is a register whose next state is its current state plus one. A circuit that
"waits for a button" is a register whose next state depends on the button.

Keep the two parts apart in the code: the register in an `always_ff` that does nothing
but load `NextState`, and the next-state logic in an `always_comb`. The register then
stays trivial, and the interesting logic is combinational, where it is easy to read and
easy to check for latches.

### Finite state machines

A **finite state machine** (FSM) is this structure with a small set of named states. Its
outputs come from **output logic**. In a **Moore** machine they depend on the state
only; in a **Mealy** machine they also depend on the inputs, so they react in the same
cycle.

Design an FSM in three steps, and write each down before coding:

1. **The states.** What must the machine remember?
2. **The transitions.** For every state and every input, which state comes next? Every
   state needs a way out for every input, even if it is "stay here".
3. **The outputs.** Which output is 1, in which state, under which input?

## The model

The blinds controller must remember one thing, where the blinds are, so it has two
states, `UP` and `DOWN`.

![State diagram of the blinds controller](../figures/blinds-state.svg)

*The blinds controller, a Mealy machine. Each arrow carries a condition and, after the
slash, the outputs that are 1 on that arrow.*

The same model as a **state table**, one row per state and input:

| State | `Button` | Next state | `Push` | `Pull` |
|---|---|---|---|---|
| `UP` | 0 | `UP` | 0 | 0 |
| `UP` | 1 | `DOWN` | 1 | 0 |
| `DOWN` | 0 | `DOWN` | 0 | 0 |
| `DOWN` | 1 | `UP` | 0 | 1 |

## From model to SystemVerilog

The excerpts come from
[`book/examples/blinds`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/blinds),
which has its own test.

**The states** become an enumerated type, so the waveform shows names instead of bits.
The **state register** is an `always_ff` with a synchronous reset to the start state:

<!-- code: begin
fence ```systemverilog
inc ../../examples/blinds/blinds_fsm.sv:state
fence ```
-->
```systemverilog
  typedef enum logic {UP, DOWN} statetype;

  statetype State, NextState;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= UP;
    else       State <= NextState;
```
<!-- code: end -->

**The arrows** become the next-state logic. It starts with the default "stay", which
covers every self-loop and prevents a latch. Then there is one `case` item per state and
one `if` per arrow that leaves it:

<!-- code: begin
fence ```systemverilog
inc ../../examples/blinds/blinds_fsm.sv:next
fence ```
-->
```systemverilog
  // next-state logic
  always_comb begin
    NextState = State;                     // default: stay
    case (State)
      UP:      if (Button) NextState = DOWN;
      DOWN:    if (Button) NextState = UP;
      default: NextState = UP;
    endcase
  end
```
<!-- code: end -->

**The outputs** are Mealy, so each one combines the state with the input:

<!-- code: begin
fence ```systemverilog
inc ../../examples/blinds/blinds_fsm.sv:outputs
fence ```
-->
```systemverilog
  // output logic (Mealy: depends on the state and the input)
  assign Push = (State == UP) & Button;
  assign Pull = (State == DOWN) & Button;
```
<!-- code: end -->

![The blinds controller in simulation](../figures/blinds_mealy.svg)

*`Button` is high for one cycle. `Push` and `Pull` respond in the same cycle; `State`
changes at the next edge.*

In HIPV, the register is the generic block `flopenr`, from
[`rtl/generic/flopenr.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/generic/flopenr.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/generic/flopenr.sv:9:18
fence ```
-->
```systemverilog
module flopenr #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  input  logic [WIDTH-1:0] D,
  output logic [WIDTH-1:0] Q);

  always_ff @(posedge clk)
    if (reset) Q <= '0;
    else if (en) Q <= D;

endmodule
```
<!-- code: end -->

## In HIPV

- **One register primitive.** Every pipeline register, valid bit and peripheral register
  is a `flopenr` or an `always_ff` of the same form. The width comes from the parameter
  `WIDTH`: `flopenr #(32) pcreg(...)`.
- **Synchronous reset everywhere.** All registers reset at a clock edge, never
  asynchronously. A register without a reset shows `X` in simulation until it is
  written; in HIPV only memory arrays have no reset.
- **FSMs follow one layout.** `ifuctrl` (chapter 6) and `lsuctrl` (chapter 9) use the same
  three blocks as the blinds controller: an enumerated state type, a state register, and
  next-state logic with a default.
- **Enables, not gated clocks.** A register that must hold its value gets an enable. The
  clock goes to every register unchanged.

## Common mistakes

| Symptom | Cause |
|---|---|
| `State` is `X` in the waveform | The state register has no reset, or reset is never asserted |
| Verilator: `BLKSEQ` | `=` inside `always_ff`; use `<=` |
| Verilator: `LATCH` in the next-state logic | A path does not assign `NextState`; put the default first |
| An output reacts one cycle late | It was written as Moore but must be Mealy |
| A register changes although its enable is 0 | The enable is applied to the wrong register, or the `else` is missing |
| The FSM gets stuck after an illegal state | The `case` has no `default` item that leads back to a known state |

## Now you try

Open [Exercise 0 — Getting started](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/00-getting-started).
You build a counter, first from a register and an adder, then in behavioural style.
