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
