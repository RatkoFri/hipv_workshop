"""Small helpers shared by the exercise testbenches.

Every check names the README step, the signal, the inputs, the expected and the
actual value, so a failed test tells you where to look:

    Step 3: ValidF in DONE with PCSrcE=1: expected 0, got 1
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def fmt(value, as_hex=False):
    """Small integers in decimal, large ones (addresses, instructions) in hex."""
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, int):
        return f"0x{value:08X}" if as_hex or value > 255 else str(value)
    return str(value)


def label(step):
    """'Step 3' for a numbered step, the text itself otherwise ('Challenge')."""
    return f"Step {step}" if isinstance(step, int) else str(step)


def edges(n):
    return f"{n} edge" if n == 1 else f"{n} edges"


def read(signal):
    """Integer value of a signal; raises a readable error on X or Z."""
    val = signal.value
    if not val.is_resolvable:
        raise AssertionError(f"{signal._name} is X or Z ({val}): is it driven?")
    return int(val)


def check(step, what, actual, expected, as_hex=False):
    """Assert actual == expected with a message that points to the README step."""
    assert actual == expected, (
        f"{label(step)}: {what}: expected {fmt(expected, as_hex)}, "
        f"got {fmt(actual, as_hex)}"
    )


async def start_clock_and_reset(dut, cycles=2, period_ns=10):
    """Start the clock, hold reset for a few cycles and release it.

    Returns at a falling edge, so the test can drive inputs that the design samples
    on the next rising edge.
    """
    cocotb.start_soon(Clock(dut.clk, period_ns, unit="ns").start())
    dut.reset.value = 1
    for _ in range(cycles):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.reset.value = 0


async def settle():
    """Wait a little after changing inputs, so combinational outputs follow."""
    await Timer(1, unit="ns")


async def next_cycle(dut):
    """Advance by one clock edge; return at the following falling edge."""
    await FallingEdge(dut.clk)
