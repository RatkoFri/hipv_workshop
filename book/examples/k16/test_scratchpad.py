# Test for the book example scratchpad (chapter 7).

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge
from tbutil import check, read, settle

STEP = "k16"


@cocotb.test()
async def test_memory(dut):
    """Writes happen at the clock edge; reads are combinational."""
    dut.We.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    for addr in range(16):
        dut.We.value, dut.WAddr.value, dut.WData.value = 1, addr, (addr * 17 + 3) & 0xFF
        await FallingEdge(dut.clk)
    dut.We.value = 0
    dut.WAddr.value, dut.WData.value = 5, 0xEE     # We = 0: no write
    await FallingEdge(dut.clk)
    for addr in range(16):
        dut.RAddr.value = addr
        await settle()
        check(STEP, f"RData at address {addr}", read(dut.RData), (addr * 17 + 3) & 0xFF)
