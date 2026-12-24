# Testing a module

> **In this chapter you will learn**
>
> - what a testbench does, and why the tests in this workshop are written in Python
>   with cocotb;
> - how to read a cocotb test: driving inputs, waiting for clock edges, checking outputs;
> - when to drive and when to check, so that the test and the design agree on time;
> - how to go from a failing test to the line of RTL that causes it, with a waveform.

## The problem

You have written a module. Does it work? Synthesis tells you only that it can be built.
To know that it does what the specification says, you must **simulate** it: give it
inputs, let time pass, and compare its outputs with the expected ones. The code that
does this is a **testbench**.

A good test also tells you **what** is wrong. Compare two failure messages:

```text
AssertionError
Step 3: SRA of 0x80000000 by 4: expected 0xF8000000, got 0x08000000
```

The second names the step of the exercise, the operation, the inputs, the expected
value and the actual one. In this case it even points to the cause: a zero came in
where the sign bit should have. Every test in this workshop gives messages of that
second kind.

## Theory

### cocotb: tests in Python

**cocotb** runs a Verilog simulator, here **Verilator**, and lets a Python program drive
and read the signals of the design. The design under test is called the **DUT**. Each
port is an attribute of the `dut` object: `dut.Button.value = 1` drives an input, and
`dut.Push.value` reads an output.

A test is an `async` Python function marked with `@cocotb.test()`. It runs alongside the
simulation, and it lets simulated time pass by **awaiting** a trigger:

| Trigger | Waits until |
|---|---|
| `RisingEdge(dut.clk)` | the next rising edge of the clock |
| `FallingEdge(dut.clk)` | the next falling edge |
| `Timer(1, unit="ns")` | 1 ns of simulated time has passed |

The clock itself is a Python coroutine, started once with
`cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())`.

### When to drive, when to check

A synchronous design samples its inputs at the rising edge. If the test changed an input
at the same edge, it would be unclear which value the design sees. The tests therefore
follow one rhythm:

![When a test drives and when it checks](../figures/tb-timing.svg)

*The test drives inputs at the falling edge, the design samples them at the next rising
edge, and the test checks outputs after they have settled. A combinational output can
be checked 1 ns after the input changed.*

### What to test

Test the **specification**, not your code. For each behaviour the specification names,
there is at least one test. Include the **corner cases** where designs typically break:
the largest and smallest values, zero, a value with the sign bit set, two events in the
same cycle, an event while the module is busy. Each test should fail for a wrong design
and pass for a right one. A test that passes before you have written anything tests
nothing.

### Waveforms

When a test fails and the message is not enough, look at the **waveform**: a recording
of every signal over time. With `WAVES=1` the simulator writes a VCD file, which GTKWave
or Surfer displays. Find the time of the failure, then follow the wrong value backwards
through the signals that compute it until you reach the first one that is wrong.

## The model

The model of a test is a **test plan**: one row per behaviour, with the inputs and the
expected outputs. For the blinds controller of chapter 2:

| Behaviour | Inputs | Expected |
|---|---|---|
| no press, no motor | `Button = 0` | `Push = 0`, `Pull = 0` |
| press while up | `Button = 1`, blinds up | `Push = 1` in the same cycle |
| press while down | `Button = 1`, blinds down | `Pull = 1` in the same cycle |
| presses alternate | presses in consecutive cycles | `Push`, `Pull`, `Push`, … |

The test walks through a sequence of button values that covers all four rows, and keeps
a Python **model** of the blinds (`up`) to know what to expect.

## From model to SystemVerilog

Here the model becomes Python, not SystemVerilog. The test is from
[`book/examples/blinds`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/blinds):

<!-- code: begin
fence ```python
inc ../../examples/blinds/test_blinds_fsm.py:9:23
fence ```
-->
```python
@cocotb.test()
async def test_presses(dut):
    """Each press alternates Push and Pull, in the cycle of the press."""
    dut.Button.value = 0
    await start_clock_and_reset(dut)
    up = True
    for cycle, button in enumerate([0, 1, 0, 0, 1, 1, 0, 1, 0]):
        dut.Button.value = button
        await settle()
        where = f"cycle {cycle}, blinds {'up' if up else 'down'}, Button={button}"
        check(STEP, f"Push in {where}", read(dut.Push), int(button and up))
        check(STEP, f"Pull in {where}", read(dut.Pull), int(button and not up))
        if button:
            up = not up
        await next_cycle(dut)
```
<!-- code: end -->

Read it line by line:

- `start_clock_and_reset` starts the clock, holds `reset` for two cycles and returns at
  a falling edge, ready to drive.
- In each cycle, the test drives `Button`, waits 1 ns for the Mealy outputs to settle,
  and checks them against the model.
- `next_cycle` waits for the next falling edge; the design has passed one rising edge
  and updated its state.

The helper `check` builds the failure message. It is shared by all exercises, from
[`common/tbutil.py`](https://github.com/RatkoFri/riscv-hipv-exercises/blob/main/common/tbutil.py):

<!-- code: begin
fence ```python
inc ../../../common/tbutil.py:40:45
fence ```
-->
```python
def check(step, what, actual, expected, as_hex=False):
    """Assert actual == expected with a message that points to the README step."""
    assert actual == expected, (
        f"{label(step)}: {what}: expected {fmt(expected, as_hex)}, "
        f"got {fmt(actual, as_hex)}"
    )
```
<!-- code: end -->

`read` converts a signal to an integer and stops with a clear message if the signal is
`X` or `Z`, which usually means that an output is not driven at all.

## In HIPV

- **The same commands everywhere.** In every exercise folder, `make` runs the tests on your
  files, `make COCOTB_TESTCASE=test_name` runs one test, `make WAVES=1` also writes
  `dump_<module>.vcd`, and `make SOLUTION=1` runs the same tests on the reference.
- **One test file per module, and one per stage.** A test of a whole pipeline stage also
  fails when one of its modules is wrong. The module tests (`test_alu`, `test_regfile`, …)
  tell you which module it is. Run them first.
- **Messages name the step.** Each message starts with the step of the README it belongs
  to, so a failure in a later step does not hide the step you are working on.
- **Reference tests.** HIPV's own testbenches are in `hipv/tb`. The exercises start from
  them and add tests where a stage test is too coarse.
- **The summary.** After all tests, a summary lists each module with `PASS` or `FAIL` and
  the first line of each failure.

## Common mistakes

| Symptom | Cause |
|---|---|
| The design seems to react one cycle early or late | The test drives inputs at the rising edge instead of the falling edge |
| `X or Z ... is it driven?` | An output port is not assigned, or the module is not connected |
| A test passes with an empty module | The test checks a value that the empty module happens to give (often 0) |
| A test passes alone but fails after another one | The previous test left state behind; reset does not clear memories |
| No waveform file | `WAVES=1` was not given, or the test did not run |

## Now you try

Open [Exercise 0 — Getting started](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/00-getting-started).
You run your first tests, read their messages, and open a waveform.
