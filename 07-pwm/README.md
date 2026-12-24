# Exercise 7 — A PWM peripheral

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

So far you rebuilt modules that HIPV already has. Now you design one that does not
exist yet: a **pulse-width modulation** (PWM) peripheral. It gives you a written
specification and nothing else of the function part. You turn the specification into a
model, the model into SystemVerilog, and you write tests for it yourself. In Exercise 8
you connect it to the bus, and in Exercise 9 it dims an LED on the board.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────────────┐
 │  hipv_core                                                    │
 │  ┌─────────────────────────────────────────────────────────┐  │
 │  │                         obi_xbar                        │  │
 │  └──┬─────────┬─────────┬─────────┬─────────┬─────────┬────┘  │
 │   IMEM      DMEM      UART      TIMER     GPIO      PWM ◀── this exercise
 └───────────────────────────────────────────────────────┬───────┘
                                                      PwmOut
```

About three blocks: the reading task and Steps 1–2 in the first, Steps 3–4 in the
second, the Challenge in the third.

> Read [§11 *The OBI bus and the address map*](../book/src/soc/obi.md) and
> [§12 *Memory-mapped peripherals*](../book/src/soc/peripherals.md) before you start.

---

## What you'll practise

- Turning a **written specification** into a block diagram and a timing diagram.
- Designing **memory-mapped registers**: a register that software writes, hardware uses.
- A **counter with a variable limit**, and what happens when the limit changes under it.
- Finding the **corner cases** of a specification and writing tests for them.

---

## Background

**PWM.** A PWM output is a square wave with a fixed period and an adjustable high time.
Averaged over a period, it is a voltage between 0 and 1: an LED driven by it looks
dimmer, a motor runs slower. The **duty cycle** is the high time divided by the period.

**The specification.** The peripheral has three 32-bit registers, at base address
`0x2000_3000` in a 4 KiB region.

| Offset | Register | Meaning |
|---|---|---|
| `0x00` | `CTRL` | bit 0 `EN` |
| `0x04` | `PERIOD` | period in clock cycles |
| `0x08` | `DUTY` | high time in clock cycles |

- While `EN = 1`, a counter `Count` runs `0, 1, … PERIOD-1` and starts again at 0.
- `PwmOut = EN & (Count < DUTY)`.
- `DUTY = 0` gives a constant 0. `DUTY >= PERIOD` gives a constant 1 while enabled.
- `PERIOD = 0` gives a constant 0.
- `EN = 0` clears the counter.
- Writing `PERIOD` below the current count must not make the counter run through 2^32.

**The bus side is given.** `pwm.sv` already holds the OBI slave part, copied from the
template in [`hipv/docs/ADDING_A_SLAVE.md`](../hipv/docs/ADDING_A_SLAVE.md): the three
registers `Ctrl`, `Period` and `Duty`, the write decode and the read multiplexer. You
write the function part: the counter and the comparator.

## Interface

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk`, `reset` | in | 1 | Clock; synchronous reset, active high |
| `ObiReq` | in | 1 | Request from the bus |
| `ObiGnt` | out | 1 | Request accepted (always 1) |
| `ObiAddr` | in | 32 | Byte address; bits 6:2 select the register |
| `ObiWe` | in | 1 | 1 = write, 0 = read |
| `ObiBe` | in | 4 | Byte enables (ignored: word registers) |
| `ObiWdata` | in | 32 | Write data |
| `ObiRvalid` | out | 1 | Response, one cycle after the request |
| `ObiRdata` | out | 32 | Read data |
| `PwmOut` | out | 1 | The PWM output |

Inside the module you use `Ctrl`, `Period` and `Duty`, the outputs of the three
register flip-flops.

---

## Before you start: read `gpio.sv`

`pwm.sv` follows the same pattern as the GPIO peripheral. Open
[`hipv/rtl/periph/gpio.sv`](../hipv/rtl/periph/gpio.sv) and trace two bus transfers
through it, one cycle at a time:

1. A write of `0x5A` to `GPO` (offset `0x00`). At which clock edge does `GpioOut` change?
   Which signal tells the master that the write is done, and when?
2. A read of `GPI` (offset `0x04`). The address is on the bus only in the first cycle,
   but the data is returned in the second. Which register remembers it?

<details>
<summary><strong>Show the answers</strong></summary>

1. The write is decoded in the **address phase**: `WrGpo = Accept & ObiWe & (ObiAddr[6:2]
   == GPO)`. `gporeg` loads the data at the same rising edge that accepts the request.
   At that edge `validreg` also loads `Accept`, so `ObiRvalid` is 1 in the next cycle:
   that is the write response. It carries no data, but it must come.
2. `addrreg` stores `ObiAddr[6:2]` in `AddrQ` at the accepting edge, and `wereg` stores
   `ObiWe` in `WeQ`. In the **response phase** the `case (AddrQ)` selects the data while
   `ObiRvalid & ~WeQ`.

</details>

---

## Model it first

**1. Block diagram.** Complete the diagram of the function part. Name the signal on
every arrow, and the width of each.

```text
   Ctrl ──[bit 0]──▶ EN ─────────────────────────────┐
                                                     │
   Period ──▶ ┌──────────┐                           ▼
              │ counter  │──▶ Count ──▶ ┌─────┐   ┌─────┐
   EN ──────▶ │  ?       │              │  ?  │──▶│  ?  │──▶ PwmOut
              └──────────┘   Duty ────▶ └─────┘   └─────┘
```

What decides, in the counter, whether `Count` goes to `Count + 1` or to 0?

**2. Timing diagram.** `PERIOD = 5`, `DUTY = 2`, and `EN` becomes 1 at the edge before
cycle 0. Fill in `Count` and `PwmOut`.

```text
 cycle    0   1   2   3   4   5   6   7   8   9  10  11
 EN       1   1   1   1   1   1   1   1   0   0   1   1
 Count    0
 PwmOut
```

**3. Corner cases.** What is `PwmOut` for these settings? Where your model gives a
different answer than the specification, the model is not finished.

| `EN` | `PERIOD` | `DUTY` | `PwmOut` |
|---|---|---|---|
| 0 | 10 | 3 | |
| 1 | 10 | 0 | |
| 1 | 10 | 10 | |
| 1 | 10 | 15 | |
| 1 | 0 | 3 | |
| 1 | 1 | 1 | |

**4. A shrinking period.** `PERIOD = 1000`, the count is at 300, and software writes
`PERIOD = 10`. A counter that wraps only when `Count == PERIOD-1` never sees that
value again. Which comparison fixes it?

<details>
<summary><strong>Show the models</strong></summary>

```text
   Ctrl ──[bit 0]──▶ EN ─────────────────────────────┐
                                                     │
   Period ──▶ ┌──────────┐                           ▼
              │ counter  │─Count(32)─▶┌─────┐     ┌─────┐
   EN ──────▶ │ 0…P-1    │            │  <  │────▶│ AND │──▶ PwmOut
              └──────────┘   Duty ───▶└─────┘     └─────┘
```

The counter clears when `EN = 0` and wraps to 0 at the end of a period. Otherwise it
counts up.

```text
 cycle    0   1   2   3   4   5   6   7   8   9  10  11
 EN       1   1   1   1   1   1   1   1   0   0   1   1
 Count    0   1   2   3   4   0   1   2   3   0   0   1
 PwmOut   1   1   0   0   0   1   1   0   0   0   1   1
```

`EN` becomes 0 at the edge before cycle 8. That same edge still counts, with the old
`EN`, so `Count` is 3 in cycle 8 and cleared only at the next edge. `PwmOut` is gated
with `EN`, so it is 0 from cycle 8 on, whatever `Count` is. `EN` becomes 1 again at the
edge before cycle 10: a new period starts with `Count = 0`.

| `EN` | `PERIOD` | `DUTY` | `PwmOut` |
|---|---|---|---|
| 0 | 10 | 3 | 0 |
| 1 | 10 | 0 | 0 (`Count < 0` is never true) |
| 1 | 10 | 10 | 1 (`Count` is at most 9) |
| 1 | 10 | 15 | 1 |
| 1 | 0 | 3 | 0: the specification says so; `Count < DUTY` alone would give 1 at first |
| 1 | 1 | 1 | 1 (`Count` stays 0) |

A shrinking period: wrap when `Count + 1 >= PERIOD`. That condition is true at the end
of a normal period, and also every time the count is already past the new end.

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 07-pwm
make
```

`test_pwm.py` is your test file. `test_registers` is given and passes: the bus side
works. `test_basic` and `test_corner_case` fail with "write test_basic" and
"write test_corner_case": they are yours to write.

Three commands matter in this exercise:

| Command | Runs | On |
|---|---|---|
| `make` | your tests | your `pwm.sv` |
| `make SOLUTION=1` | your tests | the reference `pwm.sv` |
| `make CHECK=1` | the full test, `solutions/07-pwm/test_pwm_check.py` | your `pwm.sv` |

A good test fails on the starter (`make`) and passes on the reference
(`make SOLUTION=1`).

### Step 1 — Write a test for the basic waveform

In `test_pwm.py`, write `test_basic`: configure `PERIOD = 10` and `DUTY = 3`, sample
`PwmOut` for three periods, and compare with what your timing diagram predicts. The
helpers `configure`, `sample` and `wave` are at the top of the file.

> **Hint.** `obi_write` returns one cycle after the write took effect. So after
> `configure`, the first sample of `sample(dut, n)` is the cycle in which `Count = 1`,
> not 0. If your test fails on the reference, print the samples and compare them with
> your diagram.

```sh
make SOLUTION=1 COCOTB_TESTCASE=test_basic
make COCOTB_TESTCASE=test_basic
```

Expected: `PASS` on the reference, `FAIL` on the starter.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 test_pwm.py -->
```python
@cocotb.test()
async def test_basic(dut):
    await start(dut)
    await configure(dut, 10, 3)
    got = await sample(dut, 30)
    expected = (([1] * 3 + [0] * 7) * 4)[1:31]
    assert got == expected, f"PERIOD=10, DUTY=3: expected {wave(expected)}, got {wave(got)}"
```

</details>

### Step 2 — The counter and the comparator

In `pwm.sv`, write the function part from your block diagram: `EN` from `Ctrl`, the
counter in an `always_ff`, and the output. Delete the constant. Ignore the corner cases
of Step 4 for now.

> **Hint.** One `always_ff` with an `if … else if … else` chain: clear, wrap, count.
> Put the clear first, so that `reset` and `EN = 0` win over everything else.

```sh
make
make CHECK=1 COCOTB_TESTCASE=test_disabled_after_reset,test_basic_waveform,test_enable_restarts,test_duty_zero_and_full
```

Expected: your `test_basic` passes, and `pwm  PASS  4/4` from the full test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 pwm.sv -->
```systemverilog
  logic        En;
  logic [31:0] Count;

  assign En = Ctrl[0];

  always_ff @(posedge clk)
    if (reset | ~En)              Count <= '0;
    else if (Count == Period - 1) Count <= '0;
    else                          Count <= Count + 32'd1;

  assign PwmOut = En & (Count < Duty);
```

This is the obvious version. It handles `DUTY = 0` and `DUTY >= PERIOD` without extra
logic, but not the last two rules of the specification.

</details>

### Step 3 — Write a test for a corner case

Pick a corner case of the specification that your Step 2 code may get wrong, and write
`test_corner_case` for it. Your model 3 and 4 above are the list to choose from.

```sh
make SOLUTION=1 COCOTB_TESTCASE=test_corner_case
make COCOTB_TESTCASE=test_corner_case
```

Expected: `PASS` on the reference. On your Step 2 code it should `FAIL`. If it passes,
either your code already handles the case, or the test does not test it.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 test_pwm.py -->
```python
@cocotb.test()
async def test_corner_case(dut):
    await start(dut)
    await configure(dut, 1000, 3)
    await sample(dut, 300)                    # Count is now far above 10
    await obi_write(dut, PERIOD, 10)
    got = await sample(dut, 20)
    assert 1 in got, ("PERIOD changed from 1000 to 10 at Count = 300: expected a new "
                      f"period within 20 cycles, got {wave(got)}")
```

The obvious counter of Step 2 fails it: after the write, `Count` counts on from 300 and
the output stays 0 for about 2^32 cycles.

</details>

### Step 4 — The corner cases

Make `pwm.sv` meet the whole specification: `PERIOD = 0` gives a constant 0, and a
smaller `PERIOD` wraps the counter at the next edge. Then run everything.

> **Hint.** Compute `Count + 1` once, as a signal, and use it both for the wrap
> condition and for the next count.

```sh
make
make CHECK=1
```

Expected: your tests pass, and `pwm  PASS  7/7` from the full test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 4 pwm.sv -->
```systemverilog
  logic        En, Wrap;
  logic [31:0] Count, CountPlus1;

  assign En         = Ctrl[0];
  assign CountPlus1 = Count + 32'd1;
  assign Wrap       = (CountPlus1 >= Period);  // end of period, or PERIOD shrank

  always_ff @(posedge clk)
    if (reset | ~En) Count <= '0;
    else if (Wrap)   Count <= '0;
    else             Count <= CountPlus1;

  assign PwmOut = En & (Period != 32'b0) & (Count < Duty);
```

With `PERIOD = 0`, `Wrap` is always 1 and `Count` stays 0. `Count < DUTY` would then
be 1, so the output needs the extra term `Period != 0`.

</details>

<details>
<summary><strong>Show the full test (<code>make CHECK=1</code>)</strong></summary>

<!-- check: solution test_pwm_check.py -->
```python
# Full test of the PWM peripheral (Exercise 7), for checking your design.
#
# Run it with `make CHECK=1` in 07-pwm. It drives the OBI port with obi_write and
# obi_read from hipv/tb/common/obi_master.py and samples PwmOut once per cycle.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from obi_master import obi_check_protocol, obi_read, obi_write

CTRL, PERIOD, DUTY = 0x0, 0x4, 0x8


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for sig in (dut.ObiReq, dut.ObiAddr, dut.ObiWe, dut.ObiBe, dut.ObiWdata):
        sig.value = 0
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def configure(dut, period, duty, enable=1):
    await obi_write(dut, PERIOD, period)
    await obi_write(dut, DUTY, duty)
    await obi_write(dut, CTRL, enable)


async def sample(dut, n):
    """PwmOut in each of the next n cycles, read 1 ns after the falling edge."""
    out = []
    for _ in range(n):
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        out.append(int(dut.PwmOut.value))
    return out


def wave(samples):
    return "".join(str(s) for s in samples)


def expect_periodic(step, what, samples, period, duty):
    """samples must repeat duty ones and period-duty zeros, in some phase."""
    pattern = [1] * duty + [0] * (period - duty)
    for phase in range(period):
        ref = [pattern[(phase + i) % period] for i in range(len(samples))]
        if samples == ref:
            return
    raise AssertionError(f"{step}: {what}: PwmOut should repeat {duty} high and "
                         f"{period - duty} low cycles, got {wave(samples)}")


def expect_constant(step, what, samples, value):
    if any(s != value for s in samples):
        raise AssertionError(f"{step}: {what}: PwmOut should stay {value}, "
                             f"got {wave(samples)}")


@cocotb.test()
async def test_registers(dut):
    """CTRL, PERIOD and DUTY read back what was written (given part)."""
    await start(dut)
    for addr, name in ((CTRL, "CTRL"), (PERIOD, "PERIOD"), (DUTY, "DUTY")):
        got = await obi_read(dut, addr)
        assert got == 0, f"Given: {name} after reset: expected 0, got {got:#x}"
    for addr, value, name in ((PERIOD, 0x1234, "PERIOD"), (DUTY, 0x56, "DUTY"),
                              (CTRL, 0x1, "CTRL")):
        await obi_write(dut, addr, value)
        got = await obi_read(dut, addr)
        assert got == value, f"Given: {name} read-back: expected {value:#x}, got {got:#x}"
    await obi_check_protocol(dut, DUTY)


@cocotb.test()
async def test_disabled_after_reset(dut):
    """After reset, and with EN = 0, the output is 0 whatever PERIOD and DUTY are."""
    await start(dut)
    expect_constant("Step 2", "after reset", await sample(dut, 20), 0)
    await configure(dut, 10, 3, enable=0)
    expect_constant("Step 2", "PERIOD=10, DUTY=3, EN=0", await sample(dut, 30), 0)


@cocotb.test()
async def test_basic_waveform(dut):
    """PERIOD=10, DUTY=3 gives 3 cycles high and 7 low, repeated."""
    await start(dut)
    await configure(dut, 10, 3)
    expect_periodic("Step 2", "PERIOD=10, DUTY=3", await sample(dut, 40), 10, 3)
    await configure(dut, 7, 5)
    await sample(dut, 10)
    expect_periodic("Step 2", "PERIOD=7, DUTY=5", await sample(dut, 28), 7, 5)


@cocotb.test()
async def test_enable_restarts(dut):
    """EN = 1 starts a period: the output is high in the first DUTY cycles."""
    await start(dut)
    await configure(dut, 10, 3)
    await sample(dut, 14)
    await obi_write(dut, CTRL, 0)
    expect_constant("Step 2", "after EN=0", await sample(dut, 12), 0)
    await obi_write(dut, CTRL, 1)
    # obi_write returns one cycle after the write took effect: the first sample is
    # the cycle with Count = 1. Then come Count = 2 ... 9, 0.
    got = await sample(dut, 10)
    if got != [1, 1] + [0] * 7 + [1]:
        raise AssertionError("Step 2: first period after EN=1 with PERIOD=10, DUTY=3, "
                             f"from Count = 1: expected 1100000001, got {wave(got)} "
                             "(is Count cleared while EN=0?)")


@cocotb.test()
async def test_duty_zero_and_full(dut):
    """DUTY = 0 gives constant 0; DUTY >= PERIOD gives constant 1."""
    await start(dut)
    await configure(dut, 8, 0)
    expect_constant("Step 2", "PERIOD=8, DUTY=0", await sample(dut, 24), 0)
    await configure(dut, 8, 8)
    await sample(dut, 2)
    expect_constant("Step 2", "PERIOD=8, DUTY=8", await sample(dut, 24), 1)
    await configure(dut, 8, 100)
    await sample(dut, 2)
    expect_constant("Step 2", "PERIOD=8, DUTY=100", await sample(dut, 24), 1)


@cocotb.test()
async def test_period_zero(dut):
    """PERIOD = 0 gives constant 0, even with DUTY > 0."""
    await start(dut)
    await configure(dut, 0, 5)
    expect_constant("Step 4", "PERIOD=0, DUTY=5", await sample(dut, 24), 0)
    await configure(dut, 1, 1)
    await sample(dut, 2)
    expect_constant("Step 4", "PERIOD=1, DUTY=1", await sample(dut, 12), 1)


@cocotb.test()
async def test_period_shrinks(dut):
    """Writing PERIOD below the current count must not run the counter to 2^32."""
    await start(dut)
    await configure(dut, 1000, 3)
    await sample(dut, 300)                    # the count is now far above 10
    await obi_write(dut, PERIOD, 10)
    await sample(dut, 12)
    expect_periodic("Step 4", "PERIOD changed from 1000 to 10 while the count was "
                    "about 300", await sample(dut, 40), 10, 3)
```

</details>

---

## Checkpoints

- [ ] `make` passes your three tests, and `make SOLUTION=1` passes them too.
- [ ] `make CHECK=1` passes 7/7.
- [ ] Your `test_corner_case` fails on the obvious counter of Step 2.
- [ ] You can explain why `Count == PERIOD-1` is not a safe wrap condition.
- [ ] You can explain why the write to a register happens in the address phase, but the
      read data comes in the response phase.

---

## Challenge

Software often wants to change `DUTY` while the PWM runs. With this design, a new
value takes effect in the middle of a period, and one period can be cut short or
stretched: a **glitch**. Add a shadow register: software writes `DUTY` as before, but
the comparator uses a copy that is loaded only when `Count` wraps. Draw the timing
diagram first. Then write a test that shows the glitch on the reference and passes on
your version.

There is no test for this in the full test, so `make CHECK=1` still has to pass.

---

## Solution

<details>
<summary><strong>Show the full <code>pwm.sv</code></strong></summary>

<!-- check: solution pwm.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// pwm
//
// Purpose: Pulse-width modulation peripheral, OBI slave.
//          Register map (byte offsets within the region):
//            0x00 CTRL    bit 0 EN
//            0x04 PERIOD  period in clock cycles
//            0x08 DUTY    high time in clock cycles
//          While EN is 1, Count runs 0 ... PERIOD-1 and starts again.
//          PwmOut = EN & (Count < DUTY): DUTY = 0 gives constant 0,
//          DUTY >= PERIOD constant 1, PERIOD = 0 constant 0. EN = 0
//          clears Count. Writing PERIOD below the current Count wraps
//          Count to 0 at the next edge.
//          Word-only registers: ObiBe is ignored. Every access takes one
//          cycle: Gnt is always high, Rvalid follows one cycle later.
// Author:  Ratko Pilipovic
// Date:    24 December 2026
///////////////////////////////////////////////////////////////////////
// ObiAddr, ObiBe and CTRL are only partly used: registers sit at word offsets
// below 0x80, are written as whole words, and CTRL has a single bit.
/* verilator lint_off UNUSEDSIGNAL */
module pwm (input  logic        clk, reset,
            // OBI slave port
            input  logic        ObiReq,
            output logic        ObiGnt,
            input  logic [31:0] ObiAddr,
            input  logic        ObiWe,
            input  logic [3:0]  ObiBe,
            input  logic [31:0] ObiWdata,
            output logic        ObiRvalid,
            output logic [31:0] ObiRdata,
            // function side
            output logic        PwmOut);

  // register word indices (ObiAddr[6:2])
  localparam logic [4:0] CTRL = 5'd0, PERIOD = 5'd1, DUTY = 5'd2;

  logic        Accept, WeQ;
  logic [4:0]  AddrQ;
  logic        WrCtrl, WrPeriod, WrDuty;
  logic [31:0] Ctrl, Period, Duty;
  /* verilator lint_on UNUSEDSIGNAL */

  // ---------------------------------------------------------------
  // OBI slave interface
  // ---------------------------------------------------------------
  // Every access completes in one cycle, so a new request can always
  // be accepted. Gnt does not depend on Req.
  assign ObiGnt = 1'b1;
  assign Accept = ObiReq & ObiGnt;

  // the response follows the accepted request one cycle later
  flopenr #(1) validreg(.clk(clk), .reset(reset), .en(1'b1),   .D(Accept),       .Q(ObiRvalid));
  flopenr #(1) wereg   (.clk(clk), .reset(reset), .en(Accept), .D(ObiWe),        .Q(WeQ));
  flopenr #(5) addrreg (.clk(clk), .reset(reset), .en(Accept), .D(ObiAddr[6:2]), .Q(AddrQ));

  // ---------------------------------------------------------------
  // write: decoded in the address phase
  // ---------------------------------------------------------------
  assign WrCtrl   = Accept & ObiWe & (ObiAddr[6:2] == CTRL);
  assign WrPeriod = Accept & ObiWe & (ObiAddr[6:2] == PERIOD);
  assign WrDuty   = Accept & ObiWe & (ObiAddr[6:2] == DUTY);

  flopenr #(32) ctrlreg  (.clk(clk), .reset(reset), .en(WrCtrl),   .D(ObiWdata), .Q(Ctrl));
  flopenr #(32) periodreg(.clk(clk), .reset(reset), .en(WrPeriod), .D(ObiWdata), .Q(Period));
  flopenr #(32) dutyreg  (.clk(clk), .reset(reset), .en(WrDuty),   .D(ObiWdata), .Q(Duty));

  // ---------------------------------------------------------------
  // read: selected in the response phase
  // ---------------------------------------------------------------
  always_comb begin
    ObiRdata = '0;
    if (ObiRvalid & ~WeQ)
      case (AddrQ)
        CTRL:    ObiRdata = Ctrl;
        PERIOD:  ObiRdata = Period;
        DUTY:    ObiRdata = Duty;
        default: ObiRdata = '0;
      endcase
  end

  // ---------------------------------------------------------------
  // function: counter and comparator
  // ---------------------------------------------------------------
  logic        En, Wrap;
  logic [31:0] Count, CountPlus1;

  assign En         = Ctrl[0];
  assign CountPlus1 = Count + 32'd1;
  assign Wrap       = (CountPlus1 >= Period);  // end of period, or PERIOD shrank

  always_ff @(posedge clk)
    if (reset | ~En) Count <= '0;
    else if (Wrap)   Count <= '0;
    else             Count <= CountPlus1;

  assign PwmOut = En & (Period != 32'b0) & (Count < Duty);

endmodule
```

</details>

<details>
<summary><strong>Show the full <code>test_pwm.py</code></strong></summary>

<!-- check: solution test_pwm.py -->
```python
# Your tests for the PWM peripheral (Exercise 7): reference version.
#
# test_registers is given. test_basic (Step 1) and test_corner_case (Step 3) show one
# way to write the participant's tests; the corner case chosen here is DUTY = 0. The helpers below drive the OBI port with obi_write and
# obi_read from hipv/tb/common/obi_master.py and sample PwmOut once per cycle.
#
# A good test fails on the starter and passes on the reference:
#   make                  your tests on your pwm.sv
#   make SOLUTION=1       your tests on the reference pwm.sv
#   make CHECK=1          the full test (solutions/07-pwm/test_pwm_check.py) on your pwm.sv

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from obi_master import obi_read, obi_write

CTRL, PERIOD, DUTY = 0x0, 0x4, 0x8


async def start(dut):
    """Start the clock and reset the peripheral; returns at a falling edge."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for sig in (dut.ObiReq, dut.ObiAddr, dut.ObiWe, dut.ObiBe, dut.ObiWdata):
        sig.value = 0
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def configure(dut, period, duty, enable=1):
    """Write PERIOD, DUTY and then CTRL, as a driver would."""
    await obi_write(dut, PERIOD, period)
    await obi_write(dut, DUTY, duty)
    await obi_write(dut, CTRL, enable)


async def sample(dut, n):
    """PwmOut in each of the next n cycles, as a list of 0 and 1."""
    out = []
    for _ in range(n):
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        out.append(int(dut.PwmOut.value))
    return out


def wave(samples):
    """A list of samples as a string, for messages: [1, 1, 0] -> '110'."""
    return "".join(str(s) for s in samples)


@cocotb.test()
async def test_registers(dut):
    """CTRL, PERIOD and DUTY read back what was written (given)."""
    await start(dut)
    for addr, value, name in ((PERIOD, 0x1234, "PERIOD"), (DUTY, 0x56, "DUTY"),
                              (CTRL, 0x1, "CTRL")):
        await obi_write(dut, addr, value)
        got = await obi_read(dut, addr)
        assert got == value, f"{name} read-back: expected {value:#x}, got {got:#x}"


@cocotb.test()
async def test_basic(dut):
    """Step 1: PERIOD=10, DUTY=3 gives 3 cycles high and 7 low, repeated."""
    await start(dut)
    await configure(dut, 10, 3)
    got = await sample(dut, 30)
    # EN = 1 starts the period with Count = 0. obi_write returns one cycle after the
    # write took effect, so the first sample is the cycle with Count = 1.
    expected = (([1] * 3 + [0] * 7) * 4)[1:31]
    assert got == expected, f"PERIOD=10, DUTY=3: expected {wave(expected)}, got {wave(got)}"


@cocotb.test()
async def test_corner_case(dut):
    """Step 3: one corner case of the specification, your choice.

    Chosen here: PERIOD is written below the current count. The counter must start a
    new period soon, not run on through 2^32 with the output stuck at 0.
    """
    await start(dut)
    await configure(dut, 1000, 3)
    await sample(dut, 300)                    # Count is now far above 10
    await obi_write(dut, PERIOD, 10)
    got = await sample(dut, 20)
    assert 1 in got, ("PERIOD changed from 1000 to 10 at Count = 300: expected a new "
                      f"period within 20 cycles, got {wave(got)}")
```

</details>

---

## What's next

In [**Exercise 8 — SoC integration**](../08-soc-integration/README.md) you give the PWM its address in the SoC and connect
it to the crossbar.
