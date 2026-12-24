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
