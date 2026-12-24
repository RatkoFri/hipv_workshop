# Test for the book example blinds_fsm (chapter 2).

import cocotb
from tbutil import check, next_cycle, read, settle, start_clock_and_reset

STEP = "blinds"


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
