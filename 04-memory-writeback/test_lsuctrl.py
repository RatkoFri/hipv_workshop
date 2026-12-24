# Tests for Exercise 4, Step 1: the LSU control FSM, tested through its ports only.
#
# The test plays the rest of the LSU (MemReqM), the data memory (ObiGntM,
# ObiRvalidM) and the Writeback stage (ReadyW). Inputs change just after the
# falling edge; outputs are checked 1 ns later, before the next rising edge.

import cocotb
from tbutil import check, next_cycle, read, settle, start_clock_and_reset


async def drive(dut, req=0, gnt=0, rvalid=0, ready=1):
    dut.MemReqM.value, dut.ObiGntM.value = req, gnt
    dut.ObiRvalidM.value, dut.ReadyW.value = rvalid, ready
    await settle()


def outputs(dut, where, req, capture, done):
    check(1, f"ObiReqM {where}", read(dut.ObiReqM), req)
    check(1, f"CaptureM {where}", read(dut.CaptureM), capture)
    check(1, f"DoneM {where}", read(dut.DoneM), done)


async def start(dut):
    await drive(dut)
    await start_clock_and_reset(dut)
    await drive(dut)


async def to_done(dut):
    """One transaction with an immediate grant, up to the DONE state."""
    await drive(dut, req=1, gnt=1)
    await next_cycle(dut)
    await drive(dut, req=1, rvalid=1)
    await next_cycle(dut)


@cocotb.test()
async def test_idle_without_request(dut):
    """Without a memory instruction the FSM stays idle and requests nothing."""
    await start(dut)
    for n in range(4):
        await drive(dut, gnt=n & 1, rvalid=(n >> 1) & 1)
        outputs(dut, f"with MemReqM=0, ObiGntM={n & 1}, ObiRvalidM={(n >> 1) & 1}",
                0, 0, 0)
        await next_cycle(dut)


@cocotb.test()
async def test_request_in_first_cycle(dut):
    """ObiReqM follows MemReqM in the same cycle (Mealy) and stays up until granted."""
    await start(dut)
    await drive(dut, req=1)
    outputs(dut, "in the first cycle of MemReqM=1 (no grant yet)", 1, 0, 0)
    for n in range(2):
        await next_cycle(dut)
        await drive(dut, req=1)
        outputs(dut, f"while waiting for the grant, cycle {n + 2}", 1, 0, 0)
    await drive(dut, req=1, gnt=1)
    outputs(dut, "in the cycle of ObiGntM=1", 1, 0, 0)


@cocotb.test()
async def test_wait_for_response(dut):
    """After the grant the FSM waits for rvalid and captures the data once."""
    await start(dut)
    await drive(dut, req=1, gnt=1)
    await next_cycle(dut)
    for n in range(3):
        await drive(dut, req=1)
        outputs(dut, f"after the grant, waiting for ObiRvalidM, cycle {n + 1} (a second "
                "request would be a second transaction)", 0, 0, 0)
        await next_cycle(dut)
    await drive(dut, req=1, rvalid=1)
    outputs(dut, "in the cycle of ObiRvalidM=1", 0, 1, 0)


@cocotb.test()
async def test_done_until_writeback_ready(dut):
    """DoneM stays high until Writeback takes the result, then the FSM is idle."""
    await start(dut)
    await to_done(dut)
    for n in range(3):
        await drive(dut, req=1, ready=0)
        outputs(dut, f"after the response, with ReadyW=0, cycle {n + 1}", 0, 0, 1)
        await next_cycle(dut)
    await drive(dut, req=1, ready=1)
    outputs(dut, "after the response, with ReadyW=1", 0, 0, 1)
    await next_cycle(dut)
    await drive(dut, req=0)
    outputs(dut, "one cycle after ReadyW=1, with MemReqM=0", 0, 0, 0)


@cocotb.test()
async def test_back_to_back(dut):
    """A second memory instruction starts right after the first one is done."""
    await start(dut)
    for k in ("first", "second"):
        await to_done(dut)
        await drive(dut, req=1, ready=1)
        outputs(dut, f"{k} transaction done", 0, 0, 1)
        await next_cycle(dut)
    await drive(dut, req=1)
    outputs(dut, "the cycle after the second transaction (a third one requests)", 1, 0, 0)


@cocotb.test()
async def test_reset(dut):
    """Reset returns the FSM to idle from any state."""
    await start(dut)
    await to_done(dut)
    dut.reset.value = 1
    await next_cycle(dut)
    dut.reset.value = 0
    await drive(dut, req=0)
    outputs(dut, "after reset from DONE, with MemReqM=0", 0, 0, 0)
