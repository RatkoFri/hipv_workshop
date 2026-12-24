# Test for the book example obiwriter (chapter 6).
#
# A small OBI slave model grants after a delay and answers one cycle later. The
# test checks that every Start writes the right word, that ObiReq drops after the
# grant, and that Start is ignored while a write is in progress.

import cocotb
from cocotb.triggers import FallingEdge
from tbutil import check, read, settle, start_clock_and_reset

STEP = "obiwriter"


async def slave(dut, writes, gnt_delay):
    """Grant ObiReq after gnt_delay cycles, answer (ObiRvalid) one cycle later."""
    dut.ObiGnt.value = 0
    dut.ObiRvalid.value = 0
    wait = gnt_delay
    respond = False
    while True:
        await FallingEdge(dut.clk)
        dut.ObiRvalid.value = int(respond)
        respond = False
        dut.ObiGnt.value = 0
        await settle()
        if dut.ObiReq.value:
            if wait == 0:
                dut.ObiGnt.value = 1
                writes.append((read(dut.ObiAddr), read(dut.ObiWdata), read(dut.ObiWe)))
                respond = True
                wait = gnt_delay
            else:
                wait -= 1


async def start(dut, gnt_delay=0):
    dut.Start.value = 0
    dut.Addr.value = 0
    dut.Data.value = 0
    writes = []
    await start_clock_and_reset(dut)
    cocotb.start_soon(slave(dut, writes, gnt_delay))
    return writes


async def write(dut, addr, data):
    dut.Start.value, dut.Addr.value, dut.Data.value = 1, addr, data
    await FallingEdge(dut.clk)
    dut.Start.value = 0
    for _ in range(20):
        await FallingEdge(dut.clk)
        if not dut.Busy.value:
            return
    raise AssertionError(f"{STEP}: Busy did not return to 0 after a write")


@cocotb.test()
async def test_one_write(dut):
    """One Start gives one write with the captured address and data."""
    writes = await start(dut)
    await write(dut, 0x2000_2000, 0xA5)
    check(STEP, "number of writes after one Start", len(writes), 1)
    check(STEP, "ObiAddr of the write", writes[0][0], 0x2000_2000, as_hex=True)
    check(STEP, "ObiWdata of the write", writes[0][1], 0xA5, as_hex=True)
    check(STEP, "ObiWe of the write", writes[0][2], 1)


@cocotb.test()
async def test_slow_grant(dut):
    """ObiReq stays high until the grant; still exactly one write each."""
    writes = await start(dut, gnt_delay=3)
    await write(dut, 0x100, 1)
    await write(dut, 0x104, 2)
    check(STEP, "number of writes after two Starts", len(writes), 2)
    check(STEP, "ObiAddr of the second write", writes[1][0], 0x104, as_hex=True)


@cocotb.test()
async def test_start_while_busy(dut):
    """Start while Busy is ignored, and Addr/Data changes do not leak into the write."""
    writes = await start(dut, gnt_delay=3)
    dut.Start.value, dut.Addr.value, dut.Data.value = 1, 0x200, 7
    await FallingEdge(dut.clk)
    dut.Start.value, dut.Addr.value, dut.Data.value = 1, 0x300, 9    # ignored
    await FallingEdge(dut.clk)
    dut.Start.value = 0
    for _ in range(20):
        await FallingEdge(dut.clk)
    check(STEP, "number of writes", len(writes), 1)
    check(STEP, "ObiAddr of the write", writes[0][0], 0x200, as_hex=True)
