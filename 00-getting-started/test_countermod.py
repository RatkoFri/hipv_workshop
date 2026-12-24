# Tests for the Exercise 0 Challenge: a modulo-10 counter (WIDTH=4, MAX=10).

import cocotb
from tbutil import check, edges, next_cycle, read, start_clock_and_reset

MAX = 10
STEP = "Challenge"


async def start(dut):
    dut.en.value = 0
    await start_clock_and_reset(dut)
    dut.en.value = 1


@cocotb.test()
async def test_counts_to_max_minus_one(dut):
    """Count runs 1, 2, ..., MAX-1."""
    await start(dut)
    for expect in range(1, MAX):
        await next_cycle(dut)
        check(STEP, f"Count after {edges(expect)}", read(dut.Count), expect)


@cocotb.test()
async def test_wraps_at_max(dut):
    """After MAX-1 the next value is 0, then counting goes on."""
    await start(dut)
    for _ in range(MAX - 1):
        await next_cycle(dut)
    await next_cycle(dut)
    check(STEP, f"Count after {edges(MAX)} (MAX-1 -> 0)", read(dut.Count), 0)
    await next_cycle(dut)
    check(STEP, f"Count after {edges(MAX + 1)}", read(dut.Count), 1)


@cocotb.test()
async def test_holds_when_disabled(dut):
    """en=0 holds the count, also at MAX-1."""
    await start(dut)
    for _ in range(MAX - 1):
        await next_cycle(dut)
    dut.en.value = 0
    for _ in range(3):
        await next_cycle(dut)
        check(STEP, "Count with en=0 at MAX-1", read(dut.Count), MAX - 1)
