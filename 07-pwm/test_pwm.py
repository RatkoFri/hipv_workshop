# Your tests for the PWM peripheral (Exercise 7).
#
# test_registers is given. You write test_basic (Step 1) and a test for a corner case
# of your choice (Step 3). The helpers below drive the OBI port with obi_write and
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
    # TODO: configure the PWM, sample PwmOut for a few periods, and check the
    #       samples against what your timing diagram predicts.
    raise AssertionError("Step 1: write test_basic")


@cocotb.test()
async def test_corner_case(dut):
    """Step 3: one corner case of the specification, your choice."""
    await start(dut)
    # TODO: pick a corner case from the specification and test it.
    raise AssertionError("Step 3: write test_corner_case")
