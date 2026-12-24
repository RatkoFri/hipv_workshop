# Tests for Exercise 0: the counter, built two ways.
#
# The same tests run on two top-level modules (see the Makefile):
#   counter     the structural version, README Step 1
#   counterbeh  the behavioral version, README Step 2
# Both are built with WIDTH=4, so Count wraps after 15.

import cocotb
from tbutil import check, edges, next_cycle, read, settle, start_clock_and_reset

WIDTH = 4
STEP = {"counter": 1, "counterbeh": 2}


def step(dut):
    return STEP.get(dut._name, "?")


async def start(dut):
    dut.en.value = 0
    await start_clock_and_reset(dut)


async def count_up(dut, cycles):
    """Keep en high for a number of clock edges."""
    dut.en.value = 1
    for _ in range(cycles):
        await next_cycle(dut)


@cocotb.test()
async def test_reset_value(dut):
    """Count is 0 after reset."""
    await start(dut)
    check(step(dut), "Count after reset", read(dut.Count), 0)


@cocotb.test()
async def test_counts_when_enabled(dut):
    """Count goes up by one on every clock edge while en is high."""
    await start(dut)
    dut.en.value = 1
    for expect in range(1, 6):
        await next_cycle(dut)
        check(step(dut), f"Count after {edges(expect)} with en=1", read(dut.Count), expect)


@cocotb.test()
async def test_holds_when_disabled(dut):
    """Count keeps its value while en is low."""
    await start(dut)
    await count_up(dut, 3)
    check(step(dut), "Count after 3 edges with en=1", read(dut.Count), 3)
    dut.en.value = 0
    for n in range(1, 5):
        await next_cycle(dut)
        check(step(dut), f"Count {edges(n)} after en went to 0", read(dut.Count), 3)


@cocotb.test()
async def test_wraps(dut):
    """Count wraps from 2^WIDTH - 1 back to 0."""
    await start(dut)
    await count_up(dut, 2**WIDTH - 1)
    check(step(dut), f"Count after {edges(2**WIDTH - 1)}", read(dut.Count), 2**WIDTH - 1)
    await next_cycle(dut)
    check(step(dut), f"Count after {edges(2**WIDTH)} (wrap)", read(dut.Count), 0)


@cocotb.test()
async def test_reset_is_synchronous(dut):
    """Reset clears Count on the clock edge, not before, and wins over en."""
    await start(dut)
    await count_up(dut, 3)
    check(step(dut), "Count after 3 edges with en=1", read(dut.Count), 3)
    dut.reset.value = 1          # en stays 1
    await settle()
    check(step(dut), "Count just after reset=1, before the clock edge (synchronous reset)",
          read(dut.Count), 3)
    await next_cycle(dut)
    check(step(dut), "Count after an edge with reset=1 and en=1", read(dut.Count), 0)
    dut.reset.value = 0
