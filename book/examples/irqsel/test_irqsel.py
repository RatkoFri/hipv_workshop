# Test for the book example irqsel (chapter 10).

import itertools

import cocotb
from tbutil import check, read, settle

STEP = "irqsel"


@cocotb.test()
async def test_all_inputs(dut):
    """Every input combination against a Python model."""
    for g, pend, en in itertools.product((0, 1), range(8), range(8)):
        dut.GlobalEn.value, dut.Pending.value, dut.Enable.value = g, pend, en
        await settle()
        active = pend & en if g else 0
        want = next((i + 1 for i in range(3) if (active >> i) & 1), 0)
        check(STEP, f"Sel with GlobalEn={g}, Pending={pend:03b}, Enable={en:03b}",
              read(dut.Sel), want)
