# Tests for Exercise 1: the whole fetch stage ifu (ifuctrl + datapath).
#
# Based on hipv/tb/unit/ifu/test_ifu.py; the checks are the same, the messages
# name the README step. The testbench acts as the OBI instruction-memory slave
# (req/gnt, rvalid/rdata) with configurable grant and response latency, and as
# the Decode stage on the valid/ready handshake.
#
# These tests need a working ifuctrl: run test_ifuctrl first (Steps 1-3).

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge
from tbutil import check

# ifuctrl state encoding (statetype: REQUEST, WAIT_RESP, DONE)
WAIT_RESP = 1
STEP = "Step 4"


def imem_word(addr):
    """Deterministic fake instruction for a given byte address."""
    return (addr * 2654435761 + 0x13) & 0xFFFFFFFF


async def obi_imem(dut, gnt_delay=0, rvalid_delay=1):
    """OBI slave model: one outstanding transaction, fixed latencies."""
    dut.ObiGntF.value = 0
    dut.ObiRvalidF.value = 0
    resp = None          # [cycles_until_rvalid, data]
    gnt_wait = gnt_delay
    while True:
        await FallingEdge(dut.clk)
        # response channel
        if resp is not None and resp[0] == 0:
            dut.ObiRvalidF.value = 1
            dut.ObiRdataF.value = resp[1]
            resp = None
        else:
            dut.ObiRvalidF.value = 0
            if resp is not None:
                resp[0] -= 1
        # address channel: grant a request when no response is pending
        if resp is None and dut.ObiReqF.value and not dut.ObiGntF.value:
            if gnt_wait == 0:
                dut.ObiGntF.value = 1
                resp = [rvalid_delay - 1, imem_word(int(dut.ObiAddrF.value))]
                gnt_wait = gnt_delay
            else:
                gnt_wait -= 1
        else:
            dut.ObiGntF.value = 0


async def start(dut, gnt_delay=0, rvalid_delay=1):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    cocotb.start_soon(obi_imem(dut, gnt_delay, rvalid_delay))
    dut.ReadyD.value = 1
    dut.PCSrcE.value = 0
    dut.PCTargetE.value = 0
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0


async def wait_valid(dut, after, max_cycles=50):
    """Wait for ValidF and return (PCF, InstrF)."""
    for _ in range(max_cycles):
        await FallingEdge(dut.clk)
        if dut.ValidF.value:
            return int(dut.PCF.value), int(dut.InstrF.value)
    raise AssertionError(
        f"{STEP}: no instruction offered (ValidF=0 for {max_cycles} cycles) {after}; "
        "do the ifuctrl tests pass, and does ObiAddrF follow PCF?")


def check_instr(pc, instr, step=STEP):
    check(step, f"InstrF fetched from PCF=0x{pc:08X}", instr, imem_word(pc), as_hex=True)


@cocotb.test()
async def test_first_fetch(dut):
    """First instruction after reset comes from address 0."""
    await start(dut)
    pc, instr = await wait_valid(dut, "after reset")
    check(STEP, "PCF of the first instruction after reset", pc, 0, as_hex=True)
    check_instr(pc, instr)


@cocotb.test()
async def test_sequential_fetch(dut):
    """With ReadyD high, instructions arrive from 0, 4, 8, ..."""
    await start(dut)
    for expected_pc in range(0, 6 * 4, 4):
        pc, instr = await wait_valid(dut, f"while waiting for PCF=0x{expected_pc:08X}")
        check(STEP, "PCF of the next instruction (sequential fetch, ReadyD=1)",
              pc, expected_pc, as_hex=True)
        check_instr(pc, instr)


@cocotb.test()
async def test_backpressure(dut):
    """ValidF and the instruction hold steady while ReadyD is low."""
    await start(dut)
    dut.ReadyD.value = 0
    pc, instr = await wait_valid(dut, "after reset, with ReadyD=0")
    for n in range(1, 5):
        await FallingEdge(dut.clk)
        check(STEP, f"ValidF {n} cycles into backpressure (ReadyD=0)", int(dut.ValidF.value), 1)
        check(STEP, f"PCF {n} cycles into backpressure (ReadyD=0)", int(dut.PCF.value), pc,
              as_hex=True)
        check(STEP, f"InstrF {n} cycles into backpressure (ReadyD=0)", int(dut.InstrF.value),
              instr, as_hex=True)
    dut.ReadyD.value = 1
    pc2, instr2 = await wait_valid(dut, "after ReadyD went back to 1")
    check(STEP, "PCF of the instruction after backpressure", pc2, pc + 4, as_hex=True)
    check_instr(pc2, instr2)


@cocotb.test()
async def test_redirect(dut):
    """A redirect from Execute fetches from PCTargetE next."""
    await start(dut)
    target = 0x0000_1F00
    await wait_valid(dut, "after reset")
    # pulse PCSrcE for one cycle while the stage output is valid
    dut.PCSrcE.value = 1
    dut.PCTargetE.value = target
    await FallingEdge(dut.clk)
    dut.PCSrcE.value = 0
    pc, instr = await wait_valid(dut, f"after a redirect to 0x{target:08X}")
    check(STEP, "PCF of the first instruction after a redirect (PCTargetE)", pc, target,
          as_hex=True)
    check_instr(pc, instr)
    pc2, _ = await wait_valid(dut, "after the first instruction at the target")
    check(STEP, "PCF of the second instruction after a redirect", pc2, target + 4, as_hex=True)


@cocotb.test()
async def test_redirect_midfetch(dut):
    """A redirect in WAIT_RESP discards the outstanding response."""
    await start(dut, rvalid_delay=4)
    target = 0x0000_2A00
    # the fetch of address 0 has been granted; wait until ifuctrl is
    # waiting for its response, which has not arrived yet
    for _ in range(20):
        await FallingEdge(dut.clk)
        if int(dut.ctrl.State.value) == WAIT_RESP and not dut.ObiRvalidF.value:
            break
    else:
        raise AssertionError("Step 1 first: ifuctrl never reached WAIT_RESP")
    # redirect during WAIT_RESP, sampled on the next rising edge
    dut.PCSrcE.value = 1
    dut.PCTargetE.value = target
    await FallingEdge(dut.clk)
    dut.PCSrcE.value = 0
    check("Challenge", "State after a redirect in WAIT_RESP before the response",
          int(dut.ctrl.State.value), WAIT_RESP)
    check("Challenge", "DiscardF after a redirect in WAIT_RESP (response marked stale)",
          int(dut.ctrl.DiscardF.value), 1)
    pc, instr = await wait_valid(dut, f"after a redirect to 0x{target:08X} in WAIT_RESP")
    check("Challenge", "PCF of the first instruction after the redirect", pc, target,
          as_hex=True)
    check("Challenge", "InstrF at the target (the stale response must be dropped)",
          instr, imem_word(target), as_hex=True)


@cocotb.test()
async def test_slow_memory(dut):
    """Sequential fetch still correct with slow grant and response."""
    await start(dut, gnt_delay=2, rvalid_delay=3)
    for expected_pc in range(0, 4 * 4, 4):
        pc, instr = await wait_valid(dut, f"with a slow memory, waiting for "
                                          f"PCF=0x{expected_pc:08X}")
        check(STEP, "PCF with a slow memory (gnt after 2, rvalid after 3 cycles)",
              pc, expected_pc, as_hex=True)
        check_instr(pc, instr)
