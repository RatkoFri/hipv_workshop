# Exercise 0 — Getting started: a counter, two ways

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this first exercise you set up the tools, run your first test, and build the simplest
piece of hardware that has state: a **counter**. You build it twice. First
**structurally**, by connecting two ready-made blocks, then **behaviourally**, in one
`always_ff` block. Both descriptions give the same hardware.

The counter is not part of the processor, but it appears all over the SoC. The timer
counts clock cycles with it, and the PWM peripheral you build on day 3 is a counter with
a comparator.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core: IFU → IDU → IEU → LSU → WBU               │
 │        │ instructions          │ data                 │
 │  ┌─────┴───────────────────────┴──────────────────┐   │
 │  │                   obi_xbar                     │   │
 │  └──┬──────────┬──────────┬──────────┬──────────┬─┘   │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 │   (one dual-port RAM)              ▲                  │
 └────────────────────────────────────┼──────────────────┘
                                      └─ counter #(64), the module of this exercise
```

> Read [§2 *Registers and state machines*](../book/src/modelling/sequential.md) before
> you start. This exercise only needs the first part, on registers.

---

## What you'll practise

- Running a cocotb test with `make`, and reading what a failing test tells you.
- **Structural** description: instantiating modules with named port connections.
- **Behavioural** description of a register: `always_ff`, `<=`, synchronous reset, enable.
- Reading a timing diagram, in a table and in a waveform viewer.

---

## Background

A **register** stores a value and changes it only at the rising edge of the clock. The
generic register of HIPV is `flopenr` ("flip-flop with enable and reset", in
[`hipv/rtl/generic/flopenr.sv`](../hipv/rtl/generic/flopenr.sv)). At every rising edge of
`clk`:

- if `reset` is 1, `Q` becomes 0;
- otherwise, if `en` is 1, `Q` takes the value of `D`;
- otherwise, `Q` keeps its value.

The reset is **synchronous**: it acts at the clock edge, not the moment `reset` rises.
Every register in HIPV works like this.

A counter is a register whose input is its own output plus one. The `+ 1` is
**combinational** logic: its output follows its inputs at once, without a clock. HIPV
has a generic `adder` for it ([`hipv/rtl/generic/adder.sv`](../hipv/rtl/generic/adder.sv)).

Both blocks are **parameterised** by `WIDTH`. You set the width when you instantiate
them: `flopenr #(WIDTH) name(...)`. The tests build the counter with `WIDTH = 4`, so it
counts 0, 1, …, 15 and wraps to 0.

## Interface

`counter` and `counterbeh` have the same ports:

| Port | Direction | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock |
| `reset` | in | 1 | Synchronous reset, active high: `Count` becomes 0 |
| `en` | in | 1 | Enable: count up at the next rising edge |
| `Count` | out | `WIDTH` | The count |

| Parameter | Default | Meaning |
|---|---|---|
| `WIDTH` | 8 | Number of bits of `Count` |

---

## Model it first

Before you write any code, draw two models on paper.

**1. Block diagram.** The structural counter has two blocks. Name each block (which
generic module, which instance name), say what goes on the input marked `?` of the first
block, and what drives the `en` input of the second.

```text
                  ┌──────────┐            ┌──────────┐
     Count ──────>│ A        │    Next    │          │
                  │    ?     │───────────>│ D      Q │──┬──> Count
         ? ──────>│ B        │            │    ?     │  │
                  └──────────┘      ? ───>│ en       │  │
                                reset ───>│ reset    │  │
                                  clk ───>│ >        │  │
                                          └──────────┘  │
     Count <────────────────────────────────────────────┘
```

**2. Timing table.** Fill in `Count`. Each column is one clock cycle. The inputs of a
cycle take effect at the rising edge at the **end** of that cycle. Before the first edge,
`Count` is unknown (`x`).

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| `reset` | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| `en` | 0 | 1 | 1 | 0 | 1 | 1 | 1 | 1 |
| `Count` | x | | | | | | | |

<details>
<summary><strong>Show the models</strong></summary>

```text
                  ┌──────────┐            ┌──────────┐
     Count ──────>│ A        │    Next    │          │
                  │  adder   │───────────>│ D      Q │──┬──> Count
 WIDTH'(1) ──────>│ B  incr  │            │ flopenr  │  │
                  └──────────┘     en ───>│ en cntreg│  │
                                reset ───>│ reset    │  │
                                  clk ───>│ >        │  │
                                          └──────────┘  │
     Count <────────────────────────────────────────────┘
```

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| `reset` | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| `en` | 0 | 1 | 1 | 0 | 1 | 1 | 1 | 1 |
| `Count` | x | 0 | 1 | 2 | 2 | 3 | 0 | 1 |

In cycle 6, `reset` and `en` are both 1. Reset wins, so `Count` is 0 in cycle 7.

</details>

---

## Step-by-step

### Step 0 — Set up and run your first test

You need Verilator 5.036 or newer, Python 3.10 or newer, `make` and a waveform viewer
(GTKWave or Surfer). From the root of this repository, create a Python environment with
cocotb once:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r hipv/requirements.txt
```

Activate it (`source .venv/bin/activate`) in every new terminal. Then:

```sh
cd 00-getting-started
make SOLUTION=1
```

`SOLUTION=1` runs the tests on the reference modules. If your tools work, the summary at
the end shows three `PASS` lines. Now run the same tests on **your** files:

```sh
make
```

The starter files compile, but every output is a constant 0, so most tests fail:

```text
  counter        FAIL  1/5 tests pass
      x test_counts_when_enabled: Step 1: Count after 1 edge with en=1: expected 1, got 0
```

Each failure names the README step, the signal, the situation, the expected and the
actual value. Open `test_counter.py` and find `test_counts_when_enabled`: it sets `en`
to 1 and checks `Count` after every clock edge. You don't need to write tests in this
exercise, but you should be able to read one.

### Step 1 — The structural counter

Open `counter.sv`. Replace the two default assignments by two instances: an `adder` that
computes `Next = Count + 1`, and a `flopenr` that holds `Count`. Use your block diagram.

> **Hint.** Connect ports by name: `.Port(Signal)`. The constant 1 must be `WIDTH` bits
> wide, which you write as `WIDTH'(1)`.

```sh
make
```

Expected: `counter  PASS  5/5`. `counterbeh` and `countermod` still fail.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 counter.sv -->
```systemverilog
  adder   #(WIDTH) incr(.A(Count), .B(WIDTH'(1)), .Y(Next));
  flopenr #(WIDTH) cntreg(.clk(clk), .reset(reset), .en(en),
                          .D(Next), .Q(Count));
```

</details>

### Step 2 — The behavioural counter

Open `counterbeh.sv` and describe the same register in one `always_ff` block, without
instantiating anything. Look at `flopenr.sv`: your block has the same shape, with
`Count + 1` in place of `D`.

> **Hint.** State is written with `always_ff @(posedge clk)` and the non-blocking `<=`.
> The order of the `if` statements decides which input wins.

```sh
make
```

Expected: `counter` and `counterbeh` both `PASS 5/5`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 counterbeh.sv -->
```systemverilog
  always_ff @(posedge clk)
    if (reset)   Count <= '0;
    else if (en) Count <= Count + WIDTH'(1);
```

</details>

**Look at it.** Run the tests again with waveforms, and open the waveform of the
structural counter:

```sh
make WAVES=1
gtkwave dump_counter.vcd
```

Each top-level module writes its own file (`dump_counter.vcd`, `dump_counterbeh.vcd`, …).
Add `clk`, `reset`, `en` and `Count`. The tests run one after another in the same
waveform. Find the place where `Count` goes from 15 to 0, and the place in
`test_reset_is_synchronous` where `reset` rises while `Count` is 3. Check against your
timing table: when does `Count` become 0?

---

## Checkpoints

- [ ] `make` shows `PASS` for `counter` and `counterbeh`.
- [ ] Verilator prints no warnings for your two files.
- [ ] Your timing table matches the waveform.
- [ ] You can explain why `Count` is still 3 just after `reset` rises.
- [ ] You can explain why the structural and the behavioural counter are the same hardware.

---

## Challenge

Write `countermod.sv`: a counter that runs 0, 1, …, `MAX-1` and then starts again at 0.
The tests use `WIDTH = 4` and `MAX = 10`. The PWM peripheral of Exercise 7 needs exactly
this pattern, with the limit in a register instead of a parameter.

> **Hint.** Compare `Count` with `MAX - 1`. Cast the constant to `WIDTH` bits, or
> Verilator warns about the widths.

```sh
make COCOTB_TESTCASE=test_counts_to_max_minus_one,test_wraps_at_max,test_holds_when_disabled
```

Expected: `countermod  PASS  3/3` (the tests named `test_holds_when_disabled` also run on
the two other counters).

<details>
<summary><strong>Show the solution</strong></summary>

See `countermod.sv` in the Solution section below.

</details>

---

## Solution

Try all the steps yourself first.

<details>
<summary><strong>Show the full solution: <code>counter.sv</code></strong></summary>

<!-- check: solution counter.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// counter
//
// Purpose: Parameterized up-counter with synchronous reset and enable.
//          Count increments by one every cycle En is high and wraps
//          at 2^WIDTH. Built from flopenr and adder.
// Author:  Ratko Pilipovic
// Date:    24 November 2026
///////////////////////////////////////////////////////////////////////

module counter #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  logic [WIDTH-1:0] Next;

  adder   #(WIDTH) incr(.A(Count), .B(WIDTH'(1)), .Y(Next));
  flopenr #(WIDTH) cntreg(.clk(clk), .reset(reset), .en(en),
                          .D(Next), .Q(Count));

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>counterbeh.sv</code></strong></summary>

<!-- check: solution counterbeh.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// counterbeh
//
// Purpose: Parameterized up-counter with synchronous reset and enable,
//          written in behavioral style. Same ports and behavior as
//          counter, which is built structurally from flopenr and adder.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module counterbeh #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  always_ff @(posedge clk)
    if (reset)   Count <= '0;
    else if (en) Count <= Count + WIDTH'(1);

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>countermod.sv</code> (Challenge)</strong></summary>

<!-- check: solution countermod.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// countermod
//
// Purpose: Modulo-N up-counter with synchronous reset and enable.
//          Count runs 0, 1, ..., MAX-1 and then starts again at 0.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////

module countermod #(parameter WIDTH = 8, MAX = 10) (
  input  logic             clk, reset, en,
  output logic [WIDTH-1:0] Count);

  logic Last;

  assign Last = (Count == WIDTH'(MAX - 1));

  always_ff @(posedge clk)
    if (reset)     Count <= '0;
    else if (en)
      if (Last)    Count <= '0;
      else         Count <= Count + WIDTH'(1);

endmodule
```

</details>

---

## What's next

In [**Exercise 1 — Instruction fetch**](../01-fetch/README.md) you combine registers like these with a state
machine, and build the first stage of the processor.
